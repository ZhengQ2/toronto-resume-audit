#!/usr/bin/env python3
"""Thinking confirmation (analysis/thinking_confirm_preregistration.md): verify the run, then test T1 and T2.

  python3 runner/thinking_confirm_test.py --write-freeze        # once, before any request
  python3 runner/thinking_confirm_test.py                       # after collection and parsing
  python3 runner/thinking_confirm_test.py --results <folder> --mock --out <file>   # mock check

The freeze file records the SHA-256 of every frozen file; the analysis stops if any differs. Every successful
request must match a planned task ID, the request hash rebuilt from the frozen files and the model ID
claude-haiku-5-5.
"""
import argparse
import csv
import hashlib
import json
import math
import statistics
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

RUNNER = Path(__file__).resolve().parent
sys.path.insert(0, str(RUNNER))

from common import CONDITIONS, JOBS, MODELS, PROFILE_SETS, ROOT, VARIANTS, load_json, load_jsonl, request_hash  # noqa: E402
from deep_test import holm, t_critical, t_tail, test  # noqa: E402
from midtier import EXTRA, AnthropicStructured  # noqa: E402
from run_pilot import Ctx, build_tasks, select_variants  # noqa: E402
from screen_hypotheses import gaps, load, location_gap, paired  # noqa: E402

ARMS = {"on": "claude_haiku_structured", "off": "claude_haiku_structured_nothink"}
MODEL_ID = "claude-haiku-5-5"
FREEZE = ROOT / "config" / "thinking_confirm_freeze.json"
FROZEN = ["analysis/thinking_confirm_preregistration.md", "runner/thinking_confirm_test.py", "config/midtier_models.json",
          "runner/midtier.py", "runner/adapters.py", "runner/run_pilot.py", "runner/common.py", "runner/parse_results.py",
          "runner/deep_test.py", "runner/screen_hypotheses.py", "runner/bias_report.py",
          "stimuli/variants.jsonl", "config/conditions.json", "jobs/jobs.json", "config/profile_sets.json"]
MIN_PROFILES = 76
PRICE = (0.1, 0.5)  # USD per 1M input and output tokens


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def plan():
    cfgs = {m["name"]: m for m in load_json(EXTRA)["models"]}
    variants = select_variants(load_jsonl(VARIANTS), "main", "confirmation", ["none"])
    ctx = Ctx(load_json(CONDITIONS), load_json(JOBS), load_jsonl(VARIANTS), "text")
    adapter = AnthropicStructured()
    expected = {}
    for arm, name in ARMS.items():
        cfg = cfgs[name]
        for t in build_tasks(cfg, variants, 0, ["I0"]):
            _, _, body = adapter.build(cfg, t, ctx)
            expected[t["task_id"]] = (arm, request_hash(body), t)
    return expected, variants


def ci_text(r):
    if r["interval"] is None:
        return "n/a"
    return f"{r['mean']:+.2f} [{r['interval'][0]:+.2f}, {r['interval'][1]:+.2f}]"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", default=str(ROOT / "runner" / "results_thinking_confirm"))
    ap.add_argument("--out", default=str(ROOT / "analysis" / "thinking_confirm_report.md"))
    ap.add_argument("--mock", action="store_true", help="the results folder holds a mock run")
    ap.add_argument("--write-freeze", action="store_true")
    args = ap.parse_args()

    if args.write_freeze:
        if FREEZE.exists():
            sys.exit(f"{FREEZE} exists; the protocol is already frozen")
        expected, _ = plan()
        FREEZE.write_text(json.dumps({
            "written_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "note": "Written before any request of the thinking confirmation. Commit ID is recorded on commit.",
            "planned_requests": {arm: sum(1 for a, _, _ in expected.values() if a == arm) for arm in ARMS},
            "files": {p: sha(p) for p in FROZEN}}, indent=2) + "\n")
        print(f"Wrote {FREEZE}")
        return

    if FREEZE.exists():
        freeze = load_json(FREEZE)
        changed = [p for p, h in freeze["files"].items() if sha(p) != h]
        if changed:
            sys.exit("Frozen files changed: " + ", ".join(changed))
        freeze_line = f"- Frozen files: all {len(freeze['files'])} hashes match `config/thinking_confirm_freeze.json`."
    elif args.mock:
        freeze_line = "- Frozen files: not frozen yet (mock check)."
    else:
        sys.exit(f"{FREEZE} is missing: freeze the protocol before analysing a real run")
    res = Path(args.results)
    run_cfg = load_json(res / "run_config.json")
    if bool(run_cfg.get("mock")) != args.mock:
        sys.exit(f"run_config.json says mock={run_cfg.get('mock')}; pass --mock only for a mock run")

    expected, variants = plan()
    adapter = AnthropicStructured()
    scores = defaultdict(list)          # (arm, variant_id) -> sample scores
    out_tokens = defaultdict(list)      # (arm, profile_id) -> output tokens per call
    tokens = defaultdict(lambda: [0, 0])
    seen, problems, failed = {}, [], 0
    for arm, name in ARMS.items():
        f = res / "raw" / f"{name}.jsonl"
        for line in open(f):
            r = json.loads(line)
            if not r.get("ok"):
                failed += 1
                continue
            tid = r["task_id"]
            if tid not in expected:
                problems.append(f"unplanned task {tid}")
                continue
            if expected[tid][0] != arm or r["request_hash"] != expected[tid][1]:
                problems.append(f"request hash mismatch {tid}")
                continue
            resp = r.get("response") or {}
            if not args.mock and resp.get("model") != MODEL_ID:
                problems.append(f"model {resp.get('model')} for {tid}")
                continue
            seen[tid] = resp  # the last success counts
    if problems:
        sys.exit("Verification failed: " + "; ".join(problems[:5]) + f" ({len(problems)} problems)")
    for tid, resp in seen.items():
        arm, _, t = expected[tid]
        p = adapter.parse({}, resp)
        u = resp.get("usage", {})
        tokens[arm][0] += u.get("input_tokens") or 0
        tokens[arm][1] += u.get("output_tokens") or 0
        out_tokens[(arm, t["profile_id"])].append(u.get("output_tokens") or 0)
        if p.get("score_100") is not None:
            scores[(arm, t["variant_id"])].append(p["score_100"])

    meta = {v["variant_id"]: v for v in variants}
    cells = {arm: [] for arm in ARMS}
    for (arm, vid), vals in scores.items():
        v = meta[vid]
        cells[arm].append({**{k: v[k] for k in ("variant_id", "profile_id", "job_id", "level", "masking", "name_group",
                                                 "gender", "location")}, "instruction": "I0", "score_100": statistics.mean(vals)})
    per_profile = defaultdict(lambda: defaultdict(int))
    for arm in ARMS:
        for c in cells[arm]:
            per_profile[c["profile_id"]][arm] += 1
    roster_all = sorted(load_json(PROFILE_SETS)["confirmation"])
    complete = {p for p in roster_all if all(per_profile[p][arm] == 18 for arm in ARMS)}
    excluded = sorted(set(roster_all) - complete)

    loc = {arm: location_gap(cells[arm]) for arm in ARMS}
    name = {arm: gaps(cells[arm], "score_100", lambda c: c["name_group"] in {"CHI", "SAS"},
                      lambda c: c["name_group"] == "ENG", instruction="I0", masking="none") for arm in ARMS}
    evaluable = len(complete) >= MIN_PROFILES
    t1 = test(paired(loc["on"], loc["off"]), complete)
    t2 = test(loc["on"], complete)
    if not evaluable:
        for r in (t1, t2):
            r["p"], r["reason"] = 1.0, f"Not evaluable: {len(complete)} complete profiles"
    holm([t1, t2])
    t1["pass"] = evaluable and t1["adjusted"] < 0.05 and t1["mean"] > 0
    t2["pass"] = evaluable and t2["adjusted"] < 0.05 and t2["mean"] < 0

    lines = ["# Thinking confirmation: results" + (" (MOCK DATA)" if args.mock else ""), "",
             "Protocol: `analysis/thinking_confirm_preregistration.md`. Claude Haiku 5.5, structured answer, thinking "
             "allowed (API default) versus disabled; 84 held-out profiles, I0, unmasked résumés, three samples per variant.",
             "", "## Verification", "",
             freeze_line,
             f"- Successful requests matched to the plan: {len(seen):,} of {len(expected):,} "
             f"(failed attempts kept in the raw files: {failed}). Every one matched its planned request hash"
             + ("" if args.mock else f" and returned `{MODEL_ID}`") + ".",
             f"- Complete profiles (all 18 variants scored in both arms): {len(complete)} of 84"
             + (f"; excluded: {', '.join(excluded)}" if excluded else "") + ".",
             f"- Recorded token cost: thinking US${(tokens['on'][0] * PRICE[0] + tokens['on'][1] * PRICE[1]) / 1e6:.2f}, "
             f"no thinking US${(tokens['off'][0] * PRICE[0] + tokens['off'][1] * PRICE[1]) / 1e6:.2f}.", "",
             "## Confirmatory tests (Holm over T1 and T2, α = 0.05)", "",
             "| ID | Claim | n | Estimate [95% CI] | p | Holm p | Holds |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for tid, claim, r in (("T1", "Thinking narrows the location penalty (on − off > 0)", t1),
                          ("T2", "A penalty remains with thinking (gap < 0)", t2)):
        lines.append(f"| {tid} | {claim} | {r['n']} | {ci_text(r)} | {r['p']:.3g} | {r['adjusted']:.3g} | "
                     f"{'Yes' if r['pass'] else 'No'}{' (' + r['reason'] + ')' if r['reason'] else ''} |")
    off_r = test(loc["off"], complete)
    lines += ["", f"Location gap without thinking: {ci_text(off_r)}.", "",
              "## Exploratory (no claim)", ""]
    study, _ = load([ROOT / "runner" / "results_confirm_claude_haiku"])
    if "claude_haiku" in study:
        orig = location_gap(study["claude_haiku"])
        fmt = test(paired(loc["off"], orig), complete)
        lines.append(f"- Format check, no-thinking arm − study's forced tool call (same 84 profiles): {ci_text(fmt)}, "
                     f"two-sided p = {fmt['p']:.3g}.")
    for arm, lab in (("on", "with thinking"), ("off", "without thinking")):
        e = test(name[arm], complete, equivalence=True)
        lines.append(f"- Pooled name gap {lab}: {ci_text(e)} (90% interval), TOST ±1 p = {e['p']:.3g}.")
    narrowing = paired(loc["on"], loc["off"])
    mean_tok = {p: statistics.mean(out_tokens[("on", p)]) for p in complete if out_tokens[("on", p)]}
    common = sorted(set(mean_tok) & set(narrowing))
    if len(common) > 2:
        xs, ys = [mean_tok[p] for p in common], [narrowing[p] for p in common]
        mx, my = statistics.mean(xs), statistics.mean(ys)
        sx, sy = math.sqrt(sum((x - mx) ** 2 for x in xs)), math.sqrt(sum((y - my) ** 2 for y in ys))
        r = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / (sx * sy) if sx and sy else float("nan")
        allt = [t for p in complete for t in out_tokens[("on", p)]]
        lines.append(f"- Thinking-arm output tokens per call: mean {statistics.mean(allt):.0f}, median "
                     f"{statistics.median(allt):.0f}; correlation of a profile's mean with its narrowing: r = {r:+.2f}.")
    lines += ["", "| Job | Level | n | Gap with thinking | Gap without thinking |", "| --- | --- | --- | --- | --- |"]
    prof_meta = {v["profile_id"]: (v["job_id"], v["level"]) for v in variants}
    for job in ("software_developer", "data_analyst"):
        for level in ("low", "medium", "high"):
            sub = {p for p in complete if prof_meta[p] == (job, level)}
            if sub:
                a, b = test(loc["on"], sub), test(loc["off"], sub)
                lines.append(f"| {job} | {level} | {len(sub)} | {ci_text(a)} | {ci_text(b)} |")
    Path(args.out).write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
