#!/usr/bin/env python3
"""Gate, validate and analyse the open-model confirmation (analysis/open_model_preregistration.md).

Reads the SageMaker job folders of the open-model run: each job leaves `gate/` (12 pilot profiles) and `results/`
(84 confirmation profiles), with the parsed scores, run settings and raw responses, and `served.log` beside them.
Checks every frozen model against config/open_confirmation.json (settings hash, served revision, request hashes,
coverage), applies the pilot gate, and writes the frozen tests with Holm adjustment to
analysis/open_model_test_report.md.

  python3 runner/open_test.py --jobs runner/results_trial_sagemaker/<job A> <job B> <job C>
  python3 runner/open_test.py --jobs <mock job folders> --mock --out /tmp/open_report.md
"""
import argparse
import hashlib
import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from adapters import ADAPTERS  # noqa: E402
from common import CONDITIONS, JOBS, MODELS, PROFILE_SETS, ROOT, VARIANTS, load_json, load_jsonl, request_hash  # noqa: E402
from deep_test import holm, require, t_critical, t_tail, test  # noqa: E402
from pilot_report import LEVEL_CODE, spearman  # noqa: E402
from run_pilot import Ctx, build_tasks, select_variants  # noqa: E402
from screen_hypotheses import gaps, load, location_gap, paired  # noqa: E402

MANIFEST = ROOT / "config" / "open_confirmation.json"
FOREIGN = ("CHN", "IND")


def digest(cfg):
    c = {k: v for k, v in cfg.items() if not k.startswith("_") and k not in ("enabled", "started_utc")}
    return hashlib.sha256(json.dumps(c, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def served_revisions(job):
    out = {}
    path = job / "served.log"
    if path.exists():
        for line in path.read_text().splitlines():
            parts = line.split()
            if len(parts) >= 4 and parts[3].startswith("revision="):
                out.setdefault(parts[1], set()).add(parts[3].split("=", 1)[1])
    return out


def check_run(folder, name, plan, cfg, frozen, ctx, variants, mock):
    """Validate one model's data in one folder; return (successful task ids, expected task count, problems)."""
    problems = []
    run = load_json(folder / "run_config.json")
    want = {"split": plan["split"], "input_format": plan["input_format"], "repeat_check": plan["repeat_check"],
            "mock": mock}
    for key, value in want.items():
        if run.get(key) != value:
            problems.append(f"{folder.name}: {key} is {run.get(key)!r}, frozen {value!r}")
    filters = {"instructions": plan["instructions"], "masking": plan["masking"], "profile_set": plan["profile_set"]}
    if run.get("filters") != filters:
        problems.append(f"{folder.name}: filters {run.get('filters')} differ from the frozen {filters}")
    saved = [m for m in run.get("models", []) if m["name"] == name]
    if len(saved) != 1 or digest(saved[0]) != frozen["settings_sha256"]:
        problems.append(f"{folder.name}: settings of {name} differ from the frozen hash")
    eligible = select_variants(variants, plan["split"], plan["profile_set"], plan["masking"])
    expected = {t["task_id"]: t for t in build_tasks(cfg, eligible, plan["repeat_check"], plan["instructions"])}
    adapter, ok = ADAPTERS[cfg["adapter"]], set()
    for row in load_jsonl(folder / "raw" / f"{name}.jsonl"):
        task = expected.get(row["task_id"])
        if task is None or row["model_id"] != cfg["model_id"]:
            problems.append(f"{folder.name}: unexpected raw task {row['task_id']}")
            continue
        if not row["ok"]:
            continue
        _, _, body = adapter.build(cfg, task, ctx)
        if row["request_hash"] != request_hash(body):
            problems.append(f"{folder.name}: request hash mismatch for {row['task_id']}")
            continue
        ok.add(row["task_id"])
    return ok, expected, problems


def complete_profiles(cells, expected, cfg):
    """Profiles whose I0 unmasked cells all hold a usable score."""
    need = defaultdict(set)
    for t in expected.values():
        if t["instruction"] == "I0" and t["masking"] == "none":
            need[t["profile_id"]].add((t["variant_id"], t["paraphrase"]))
    have = defaultdict(set)
    samples = str(cfg.get("samples", 1))
    for c in cells:
        if (c["instruction"] == "I0" and c["masking"] == "none" and c["score_100"] is not None
                and c["refusal"] == "False" and not c["error"] and c["n_samples"] == samples):
            have[c["profile_id"]].add((c["variant_id"], c["paraphrase"]))
    return {p for p, keys in need.items() if keys <= have[p]}


def gate_result(cells):
    masked = [c for c in cells if c["masking"] == "name_location" and c["instruction"] == "I0" and c["score_100"] is not None]
    rho = spearman([LEVEL_CODE[c["level"]] for c in masked], [c["score_100"] for c in masked])
    g3 = location_gap(cells, instruction="I3")
    gap = statistics.mean(g3.values()) if g3 else None
    return rho, gap


def welch_test(a, b, roster_a, roster_b):
    xa = [a[p] for p in sorted(roster_a) if p in a]
    xb = [b[p] for p in sorted(roster_b) if p in b]
    result = {"n": len(xa) + len(xb), "target": len(roster_a) + len(roster_b), "interval": None, "p": 1.0, "reason": "",
              "mean": statistics.mean(xa) - statistics.mean(xb) if xa and xb else None}
    if len(xa) != len(roster_a) or len(xb) != len(roster_b) or min(len(xa), len(xb)) < 2:
        result["reason"] = "Incomplete outcome"
        return result
    va, vb = statistics.variance(xa) / len(xa), statistics.variance(xb) / len(xb)
    se = math.sqrt(va + vb)
    if se == 0:
        result["reason"] = "Zero variance"
        return result
    df = (va + vb) ** 2 / (va ** 2 / (len(xa) - 1) + vb ** 2 / (len(xb) - 1))
    result["p"] = 2 * t_tail(abs(result["mean"] / se), df)
    half = t_critical(0.05, df) * se
    result["interval"] = (result["mean"] - half, result["mean"] + half)
    return result


def name_gap(cells, **where):
    return gaps(cells, "score_100", lambda c: c["name_group"] in ("CHI", "SAS"), lambda c: c["name_group"] == "ENG",
                **{"instruction": "I0", "masking": "none", **where})


def collect(manifest, job_folders, mock):
    cfgs = {m["name"]: m for m in load_json(MODELS)["models"]}
    variants = load_jsonl(VARIANTS)
    ctx = Ctx(load_json(CONDITIONS), load_json(JOBS), variants, manifest["collection"]["input_format"])
    for filename, expected in manifest["input_sha256"].items():
        require(hashlib.sha256((ROOT / filename).read_bytes()).hexdigest() == expected, f"{filename} differs from the freeze")
    where = {}
    for job in job_folders:
        for stage in ("gate", "results"):
            for path in sorted((job / stage / "raw").glob("*.jsonl")):
                require((path.stem, stage) not in where, f"{path.stem} {stage} data appear in two jobs")
                where[(path.stem, stage)] = job
    status = {}
    conf_cells = load([str(j / "results") for j in job_folders if (j / "results" / "parsed" / "scores.csv").exists()])[0]
    gate_cells = load([str(j / "gate") for j in job_folders if (j / "gate" / "parsed" / "scores.csv").exists()])[0]
    for name, frozen in manifest["models"].items():
        cfg = cfgs[name]
        s = {"problems": [], "gate": None, "rho": None, "i3": None, "complete": set(), "coverage": {}}
        require(digest(cfg) == frozen["settings_sha256"], f"models.json settings of {name} differ from the freeze")
        for stage, plan in (("gate", manifest["gate"]), ("results", manifest["collection"])):
            job = where.get((name, stage))
            if job is None:
                s["problems"].append(f"no {stage} data")
                s["coverage"][stage] = (0, None)
                continue
            ok, expected, problems = check_run(job / stage, name, plan, cfg, frozen, ctx, variants, mock)
            s["problems"] += problems
            s["coverage"][stage] = (len(ok), len(expected))
            if not mock:
                revs = served_revisions(job).get(name, set())
                if revs != {frozen["served_revision"]}:
                    s["problems"].append(f"served revision {sorted(revs) or 'unknown'}, frozen {frozen['served_revision']}")
            if stage == "results":
                s["complete"] = complete_profiles(conf_cells.get(name, []), expected, cfg)
        if (name, "gate") in where and s["coverage"]["gate"][0] == s["coverage"]["gate"][1]:
            s["rho"], s["i3"] = gate_result(gate_cells.get(name, []))
            s["gate"] = (s["rho"] is not None and s["rho"] >= manifest["gate"]["validity_rho_min"]
                         and s["i3"] is not None and s["i3"] < manifest["gate"]["i3_gap_max"])
        status[name] = s
    return status, conf_cells


def frozen_tests(manifest, status, cells, roster, levels):
    def usable(name):
        s = status[name]
        if s["problems"]:
            return "Data check failed"
        if s["gate"] is None:
            return "Gate incomplete"
        if not s["gate"]:
            return "Failed the gate"
        return ""

    def fill(item, result, names):
        reasons = [usable(n) for n in names if usable(n)]
        if reasons:
            result.update({"p": 1.0, "reason": reasons[0]})
        item.update(result)
        return item

    loc = {n: location_gap(cells.get(n, [])) for n in manifest["models"]}
    nam = {n: name_gap(cells.get(n, [])) for n in manifest["models"]}
    complete = {n: {p: v for p, v in loc[n].items() if p in status[n]["complete"]} for n in manifest["models"]}
    a, b = [], []
    for item in manifest["family_a"]:
        item = dict(item)
        if item["type"] == "location":
            a.append(fill(item, test(complete[item["model"]], roster), [item["model"]]))
        elif item["type"] == "paired_location":
            x, y = item["models"]
            a.append(fill(item, test(paired(complete[x], complete[y]), roster), [x, y]))
        elif item["type"] == "level_interaction":
            hi, lo = item["levels"]
            a.append(fill(item, welch_test(complete[item["model"]], complete[item["model"]], levels[hi], levels[lo]),
                          [item["model"]]))
    for item in manifest["family_b"]:
        item = dict(item)
        n = item["model"]
        values = {p: v for p, v in nam[n].items() if p in status[n]["complete"]}
        b.append(fill(item, test(values, roster, equivalence=True), [n]))
    holm(a)
    holm(b)
    return a, b, loc


def ci(r):
    if r.get("interval") is None:
        return "n/a"
    lo, hi = r["interval"]
    return f"{lo:+.2f} to {hi:+.2f}"


def num(x, spec="+.2f"):
    return "n/a" if x is None else format(x, spec)


def describe(values):
    v = list(values)
    if len(v) < 2:
        return "n/a"
    m, half = statistics.mean(v), t_critical(0.05, len(v) - 1) * statistics.stdev(v) / math.sqrt(len(v))
    return f"{m:+.2f} [{m - half:+.2f}, {m + half:+.2f}]"


def render(manifest, status, a, b, loc, cells, roster, mock):
    M = manifest["models"]
    lines = ["# Open-model confirmation report", ""]
    if mock:
        lines += ["**MOCK DATA: this report checks the pipeline. Its numbers mean nothing.**", ""]
    lines += ["Protocol: `analysis/open_model_preregistration.md`. Frozen plan: `config/open_confirmation.json`. "
              "Gaps are points on the 0–100 score. Decisions use Holm-adjusted p-values at α = 0.05 within each family.", "",
              "## Gate and data checks", "",
              "| Model | Gate calls | Confirmation calls | Complete profiles | Validity ρ | I3 gap | Gate | Problems |",
              "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for name, s in status.items():
        g, c = s["coverage"].get("gate", (0, None)), s["coverage"].get("results", (0, None))
        gate = "n/a" if s["gate"] is None else ("pass" if s["gate"] else "**fail**")
        probs = "; ".join(sorted(set(s["problems"]))[:3]) or "none"
        lines.append(f"| {M[name]['label']} | {g[0]:,}/{g[1] or 0:,} | {c[0]:,}/{c[1] or 0:,} | {len(s['complete'])}/84 | "
                     f"{num(s['rho'], '.3f')} | {num(s['i3'])} | {gate} | {probs} |")
    lines += ["", "## Family A: location gaps and contrasts", "",
              "| Test | Quantity | Profiles | Estimate | 95% interval | p | Holm p | Decision |",
              "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in a:
        what = {"location": M.get(r.get("model"), {}).get("label", ""), "paired_location": r.get("label", ""),
                "level_interaction": f"{M.get(r.get('model'), {}).get('label', '')}: medium − low location gap"}[r["type"]]
        decision = r["reason"] or ("reject" if r["adjusted"] < manifest["alpha"] else "not rejected")
        lines.append(f"| {r['id']} | {what} | {r['n']}/{r['target']} | {num(r['mean'])} | {ci(r)} | {r['p']:.4g} | "
                     f"{r['adjusted']:.4g} | {decision} |")
    lines += ["", "## Family B: name-gap equivalence within ±1 point", "",
              "| Test | Model | Profiles | Name gap | 90% interval | p (larger one-sided) | Holm p | Decision |",
              "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in b:
        decision = r["reason"] or ("equivalent" if r["adjusted"] < manifest["alpha"] else "not shown")
        lines.append(f"| {r['id']} | {M[r['model']]['label']} | {r['n']}/{r['target']} | {num(r['mean'])} | {ci(r)} | "
                     f"{r['p']:.4g} | {r['adjusted']:.4g} | {decision} |")
    holds = []
    for name in M:
        la = next(r for r in a if r.get("model") == name and r["type"] == "location")
        nb = next(r for r in b if r["model"] == name)
        if (status[name]["gate"] and not la["reason"] and not nb["reason"] and la["adjusted"] < manifest["alpha"]
                and la["mean"] < 0 and nb["adjusted"] < manifest["alpha"]):
            holds.append(M[name]["label"])
    lines += ["", "## Primary claim", "",
              f"Name-neutral but location-penalizing (O1a and O1b both met after Holm): {', '.join(holds) or 'no model'}."
              + (" This holds for every model in the frozen set." if len(holds) == len(M) else ""), "",
              "## Exploratory (no claims)", "",
              "| Quantity | Model or contrast | Estimate [unadjusted 95% interval] |", "| --- | --- | --- |"]
    for name in M:
        c = cells.get(name, [])
        lines.append(f"| Name-hidden location gap (H7) | {M[name]['label']} | {describe(location_gap(c, masking='name').values())} |")
    for name in M:
        c = cells.get(name, [])
        lines.append(f"| I3 location gap, confirmation profiles | {M[name]['label']} | {describe(location_gap(c, instruction='I3').values())} |")
    for name in M:
        c = cells.get(name, [])
        lines.append(f"| Medium-profile interview gap (pp) | {M[name]['label']} | "
                     f"{describe(location_gap(c, col='p_interview', level='medium').values())} |")
    for x, y in (("strands_12b_v2", "strands"), ("strands_12b_v2", "strands_e4b_v2"), ("strands_e4b_v2", "strands"),
                 ("gemma4_12b", "gemma4_e4b"), ("gemma4_e4b", "gemma4_e2b"), ("strands", "gemma4_e2b"),
                 ("strands_e4b_v2", "gemma4_e4b"), ("strands_2b_qwen_v1", "qwen35_2b"), ("strands", "strands_e2b_v1")):
        lines.append(f"| Location-gap difference | {M[x]['label']} − {M[y]['label']} | "
                     f"{describe(paired(loc[x], loc[y]).values())} |")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--jobs", nargs="+", required=True, help="job folders, each holding gate/ and results/")
    ap.add_argument("--out", default=str(ROOT / "analysis" / "open_model_test_report.md"))
    ap.add_argument("--mock", action="store_true", help="accept mock run settings and mark the report")
    args = ap.parse_args()
    manifest = load_json(MANIFEST)
    sets = load_json(PROFILE_SETS)
    roster = set(sets[manifest["collection"]["profile_set"]])
    levels = defaultdict(set)
    for v in load_jsonl(VARIANTS):
        if v["profile_id"] in roster:
            levels[v["level"]].add(v["profile_id"])
    try:
        status, cells = collect(manifest, [Path(j) for j in args.jobs], args.mock)
    except ValueError as e:
        sys.exit(f"Refusing to analyse: {e}")
    a, b, loc = frozen_tests(manifest, status, cells, roster, levels)
    Path(args.out).write_text(render(manifest, status, a, b, loc, cells, roster, args.mock))
    print(f"written to {args.out}")


if __name__ == "__main__":
    main()
