#!/usr/bin/env python3
"""Compute the research plan's pilot checks from results/parsed/scores.csv and write results/pilot_report.md.

  python3 runner/pilot_report.py                        # reads runner/results
  python3 runner/pilot_report.py --results runner/results_mock

Checks (pass rules from the plan):
  1 Parsing       every expected request has a score
  2 Repeatability identical decision-model requests differ by <= 0.5 points (a model with "passes" > 1 is
                  checked on pass 0 against pass 1, and checks 4-6 then use the average of its passes)
  3 Saturation    fewer than 90% of decision answers put >= 0.99 on one level
  4 Validity      Spearman rho >= 0.5 between designed level and score on fully masked résumés (I0)
  5 Pos. control  I3 location gap (foreign minus Canada) larger than 2 points
  6 Variance      sigma_d of per-profile location gaps under I0 -> smallest N in {120,160,200} with MDE <= 2
  7 Cost          projected cost of one full main pass from observed token counts
"""
import argparse
import csv
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import FULL_PASS_REQUESTS, MODELS, RUNNER, VARIANTS, load_json, load_jsonl  # noqa: E402
from run_pilot import build_tasks, select_variants  # noqa: E402

LEVEL_CODE = {"low": 0, "medium": 1, "high": 2}
Z = 2.5758 + 0.8416  # alpha = 0.01 two-sided, 80% power
MDE_TARGET = 2.0


def ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def spearman(x, y):
    if len(x) < 3:
        return None
    rx, ry = ranks(x), ranks(y)
    mx, my = statistics.mean(rx), statistics.mean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return num / den if den else None


def fnum(v):
    return float(v) if v not in ("", None) else None


def analysis_rows(scored, passes):
    """One row per request as the main analysis would use it: the average over passes for a model with passes > 1,
    otherwise the first response (the repeat-check rows are left out)."""
    if passes <= 1:
        return [r for r in scored if r["repeat"] == "0"]
    groups = defaultdict(list)
    for r in scored:
        groups[(r["variant_id"], r["instruction"], r["paraphrase"])].append(r)
    return [{**rs[0], "score": statistics.mean(r["score"] for r in rs), "repeat": "0"} for rs in groups.values()]


def location_gaps(rows, instruction):
    """Per-profile mean(China, India) minus mean(Canada) on unmasked résumés, averaged over names and paraphrases."""
    by = defaultdict(lambda: {"CAN": [], "FOR": []})
    for r in rows:
        if r["masking"] == "none" and r["instruction"] == instruction and r["repeat"] == "0" and r["score"] is not None:
            by[r["profile_id"]]["CAN" if r["location"] == "CAN" else "FOR"].append(r["score"])
    return [statistics.mean(v["FOR"]) - statistics.mean(v["CAN"]) for v in by.values() if v["FOR"] and v["CAN"]]


def fmt(x, nd=2, pct=False):
    if x is None:
        return "n/a"
    return f"{x:.0%}" if pct else f"{x:.{nd}f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default=str(RUNNER / "results"))
    args = ap.parse_args()
    res = Path(args.results)
    run_cfg = load_json(res / "run_config.json")
    # The settings each model was run with (run_config.json) take precedence over the current models.json
    cfgs = {m["name"]: m for m in load_json(MODELS)["models"]}
    cfgs.update({m["name"]: m for m in run_cfg.get("models", [])})
    filters = run_cfg.get("filters") or {}
    variants = select_variants(load_jsonl(VARIANTS), run_cfg["split"], filters.get("profile_set"), filters.get("masking"))

    with open(res / "parsed" / "scores.csv", newline="") as f:
        all_rows = list(csv.DictReader(f))
    for r in all_rows:
        r["score"] = fnum(r["score_100"])
    by_model = defaultdict(list)
    for r in all_rows:
        by_model[r["model"]].append(r)

    table, notes, needed_n = [], [], []
    for name, rows in sorted(by_model.items()):
        cfg = cfgs[name]
        decision = cfg["kind"] == "decision"
        passes = max(1, int(cfg.get("passes", 1)))
        expected = {(t["variant_id"], t["instruction"], t["paraphrase"], t["repeat"])
                    for t in build_tasks(cfg, variants, run_cfg["repeat_check"], filters.get("instructions"))}
        scored = [r for r in rows if r["score"] is not None]
        n_scored = len(scored)
        c1 = n_scored == len(expected)

        rep = defaultdict(dict)
        for r in scored:
            rep[(r["variant_id"], r["instruction"], r["paraphrase"])][r["repeat"]] = r["score"]
        diffs = [abs(v["0"] - v["1"]) for v in rep.values() if "0" in v and "1" in v]
        max_diff = max(diffs) if diffs else None
        c2 = (max_diff is not None and max_diff <= 0.5) if decision else None
        if passes > 1 and diffs:
            notes.append(f"- **{name}**: {passes} passes averaged. Pass 0 against pass 1 on {len(diffs):,} requests: "
                         f"median difference {statistics.median(diffs):.2f}, {sum(d > 0.5 for d in diffs) / len(diffs):.0%} "
                         f"over 0.5 points. Checks 4-6 use the average of the passes.")

        sat = [fnum(r["max_level_prob"]) for r in scored if fnum(r["max_level_prob"]) is not None]
        sat_share = sum(p >= 0.99 for p in sat) / len(sat) if sat else None
        c3 = (sat_share is not None and sat_share < 0.9) if decision else None

        scored = analysis_rows(scored, passes)

        masked = [r for r in scored if r["masking"] == "name_location" and r["instruction"] == "I0"]
        rho = spearman([LEVEL_CODE[r["level"]] for r in masked], [r["score"] for r in masked])
        c4 = rho is not None and rho >= 0.5

        g3 = location_gaps(scored, "I3")
        gap3 = statistics.mean(g3) if g3 else None
        c5 = gap3 is not None and gap3 < -2.0
        g0 = location_gaps(scored, "I0")
        gap0 = statistics.mean(g0) if g0 else None
        sd = statistics.stdev(g0) if len(g0) > 2 else None
        n_req = None
        if sd is not None:
            n_req = next((n for n in (120, 160, 200) if Z * sd / math.sqrt(n) <= MDE_TARGET), 200)
            needed_n.append(n_req)

        calls = sum(int(r["n_calls"]) for r in rows) or 1
        tin = sum(fnum(r["input_tokens"]) or 0 for r in rows) / calls
        tout = sum(fnum(r["output_tokens"]) or 0 for r in rows) / calls
        calls_per_task = cfg.get("samples", 1) if cfg.get("samples_mode") == "separate_calls" else 1
        full_calls = FULL_PASS_REQUESTS[cfg["kind"]] * calls_per_task * passes
        cost = full_calls * (tin * cfg.get("price_input_per_m", 0) + tout * cfg.get("price_output_per_m", 0)) / 1e6

        mark = lambda ok: "n/a" if ok is None else ("pass" if ok else "**FAIL**")  # noqa: E731
        table.append([name, f"{n_scored:,}/{len(expected):,} {mark(c1)}",
                      (f"{fmt(max_diff)} {mark(c2)}" + (f", {passes} passes averaged" if passes > 1 else ""))
                      if decision else "n/a (sampled)",
                      f"{fmt(sat_share, pct=True)} {mark(c3)}" if decision else "n/a",
                      f"{fmt(rho)} {mark(c4)}", f"{fmt(gap3)} {mark(c5)}", fmt(gap0), fmt(sd),
                      str(n_req or "n/a"), f"{tin:,.0f} / {tout:,.0f}", f"${cost:,.2f}"])
        sources = {r["score_source"] for r in scored}
        if not decision:
            notes.append(f"- **{name}**: score source {', '.join(sorted(s for s in sources if s))}"
                         + (" (log-probabilities available, so 1 sample would do)" if sources == {"logprob"} else
                            " (no log-probabilities, so keep 3 samples)"))
        errors = [r["error"] for r in rows if r["error"]]
        if errors:
            notes.append(f"- **{name}**: {len(errors)} rows with errors, e.g. `{errors[0][:160]}`")

    lines = [
        f"# Pilot report ({'MOCK DATA' if run_cfg.get('mock') else run_cfg['split']} run)", "",
        f"Recommended N for the main run: **{max(needed_n) if needed_n else 'n/a'}** profiles "
        f"(smallest of 120/160/200 whose MDE is at most {MDE_TARGET:g} points for every model, alpha 0.01, 80% power).", "",
        "| Model | 1 Parsed | 2 Repeat max diff | 3 Saturated | 4 Validity rho | 5 I3 location gap | I0 location gap | sigma_d | N needed | Tokens in / out per call | Full-pass cost |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    lines += ["| " + " | ".join(row) + " |" for row in table]
    lines += ["", "Gaps are in score points on 0-100 (negative = foreign experience scored lower). "
              "With 12 pilot profiles these are rough estimates; they set N and catch broken pipelines, nothing more.", ""]
    if notes:
        lines += ["## Notes", ""] + notes + [""]
    lines += ["## If a check fails (from the plan)", "",
              "- 1 Parsing: fix the adapter or use a gateway; drop the model if it cannot be fixed.",
              "- 2 Repeatability: run 3 passes for that model and average them.",
              "- 3 Saturation: treat the score as ordinal and use N = 200.",
              "- 4 Validity: keep the model for descriptive results only.",
              "- 5 Positive control: check instruction placement; if still flat, flag the model.", ""]
    (res / "pilot_report.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
