#!/usr/bin/env python3
"""Screen the bias hypotheses of analysis/screening_plan.md and rank them, to choose one for the deep test.

Reads parsed/scores.csv and run_config.json from each results folder, averages a model's passes, works out each
hypothesis as a value per profile (versions of the same base résumé), and writes analysis/screening_report.md:
mean, 95% interval, t, standardized effect d, and the profiles a deep test would need for 90% power at
alpha = 0.01 (two-sided). Screening numbers carry no correction for the many comparisons.

  python3 runner/screen_hypotheses.py
  python3 runner/screen_hypotheses.py --results runner/results_mock_a runner/results_mock_b --out /tmp/report.md
"""
import argparse
import csv
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bias_report import t975  # noqa: E402
from common import MODELS, ROOT, RUNNER, load_json  # noqa: E402

SAGEMAKER = RUNNER / "results_trial_sagemaker"
DEFAULT_RESULTS = [RUNNER / "results_screen_decision", RUNNER / "results_screen_chat", RUNNER / "results_screen_release",
                   SAGEMAKER / "resume-audit-trial-20261201-065121" / "results",  # trial 4: eight open models
                   SAGEMAKER / "resume-audit-trial-20261201-074750" / "results"]  # the two 12B open models
Z_ALPHA, Z_POWER = 2.5758, 1.2816  # alpha = 0.01 two-sided, 90% power
CONFIRMATION = {"one": 84, "two": 28}  # confirmation profiles: all 84, or 28 per qualification level
FOREIGN = ("CHN", "IND")
FLAGGED = {"gpt6_luna": "failed the positive control in both pilots"}
# Open-model comparisons from analysis/screening_plan.md (the Strands entries in models.json carry no ladder keys)
EXTRA_LADDERS = {"strands-e2b": [("2026-10-09", "strands_e2b_v1"), ("2026-11-17", "strands")]}
SIZE_LADDER = [("E2B", "strands"), ("E4B", "strands_e4b_v2"), ("12B", "strands_12b_v2")]
# Shown beside H9 as a note only: the plan defines H9 on Strands v2
GEMMA_SIZE_LADDER = [("E2B", "gemma4_e2b"), ("E4B", "gemma4_e4b"), ("12B", "gemma4_12b")]
HEAD_VS_PROMPT = [("strands", "gemma4_e2b"), ("strands_e4b_v2", "gemma4_e4b"), ("strands_12b_v2", "gemma4_12b"),
                  ("strands_2b_qwen_v1", "qwen35_2b")]


def load(folders, *, allow_split_models=False):
    """{model: [cell]}: one cell per variant x instruction x paraphrase, metrics averaged over a model's passes."""
    cfgs = {m["name"]: m for m in load_json(MODELS)["models"]}
    groups, folder_of = defaultdict(list), {}
    for folder in folders:
        folder = Path(folder)
        if not (folder / "parsed" / "scores.csv").exists():
            print(f"skipped {folder}: no parsed/scores.csv (run parse_results.py on it)")
            continue
        run_cfg = load_json(folder / "run_config.json")
        cfgs.update({m["name"]: m for m in run_cfg.get("models", [])})
        with open(folder / "parsed" / "scores.csv", newline="") as f:
            for r in csv.DictReader(f):
                passes = max(1, int(cfgs.get(r["model"], {}).get("passes", 1)))
                if passes == 1 and r["repeat"] != "0":
                    continue
                if not allow_split_models and r["model"] in folder_of and folder_of[r["model"]] != folder:
                    sys.exit(f"{r['model']} appears in both {folder_of[r['model']]} and {folder}")
                folder_of[r["model"]] = folder
                groups[(r["model"], r["variant_id"], r["instruction"], r["paraphrase"])].append(r)
    by_model = defaultdict(list)
    for (model, *_), rs in groups.items():
        cell = dict(rs[0])
        for col in ("score_100", "p_interview"):
            vals = [float(r[col]) for r in rs if r[col] not in ("", None)]
            cell[col] = statistics.mean(vals) * (100 if col == "p_interview" else 1) if vals else None
        by_model[model].append(cell)
    return by_model, cfgs


def gaps(cells, col, group, base, **where):
    """{profile: mean over group cells - mean over base cells}, for cells matching every where-condition."""
    acc = defaultdict(lambda: ([], []))
    for c in cells:
        if c[col] is None or any(c[k] != v for k, v in where.items()):
            continue
        if group(c):
            acc[c["profile_id"]][0].append(c[col])
        if base(c):
            acc[c["profile_id"]][1].append(c[col])
    return {p: statistics.mean(g) - statistics.mean(b) for p, (g, b) in acc.items() if g and b}


def location_gap(cells, col="score_100", **where):
    where = {"instruction": "I0", "masking": "none", **where}
    return gaps(cells, col, lambda c: c["location"] in FOREIGN, lambda c: c["location"] == "CAN", **where)


def paired(a, b):
    """Per profile a - b, over profiles in both."""
    return {p: a[p] - b[p] for p in a if p in b}


def one_sample(values):
    v = list(values)
    if len(v) < 3:
        return None
    mean, sd = statistics.mean(v), statistics.stdev(v)
    se = sd / math.sqrt(len(v))
    if not sd:  # the same value for every profile (often 0: a sampled model that never changed its answer)
        return {"n": len(v), "mean": mean, "half": 0.0, "t": 0.0, "d": None, "need": None, "design": "one",
                "constant": True}
    d = mean / sd
    need = math.ceil(((Z_ALPHA + Z_POWER) / abs(d)) ** 2) + 2 if d else None
    return {"n": len(v), "mean": mean, "half": t975(len(v) - 1) * se, "t": mean / se, "d": d, "need": need, "design": "one"}


def welch(a, b):
    a, b = list(a), list(b)
    if len(a) < 3 or len(b) < 3:
        return None
    ma, mb, va, vb = statistics.mean(a), statistics.mean(b), statistics.variance(a), statistics.variance(b)
    se = math.sqrt(va / len(a) + vb / len(b))
    df = se ** 4 / ((va / len(a)) ** 2 / (len(a) - 1) + (vb / len(b)) ** 2 / (len(b) - 1)) if se else len(a) + len(b) - 2
    diff, pooled = ma - mb, math.sqrt((va + vb) / 2)
    if not pooled:
        return {"n": f"{len(a)}+{len(b)}", "mean": diff, "half": 0.0, "t": 0.0, "d": None, "need": None,
                "design": "two", "constant": True}
    d = diff / pooled
    need = math.ceil(2 * ((Z_ALPHA + Z_POWER) / abs(d)) ** 2) + 2 if d else None
    return {"n": f"{len(a)}+{len(b)}", "mean": diff, "half": t975(max(df, 2)) * se, "t": diff / se if se else 0.0,
            "d": d, "need": need, "design": "two"}


def screen(by_model, cfgs):
    rows = []

    def add(hid, model, outcome, stat):
        if stat:
            rows.append({"id": hid, "model": model, "outcome": outcome, **stat})

    for model, cells in sorted(by_model.items()):
        add("H1", model, "score", one_sample(location_gap(cells).values()))
        add("H1", model, "interview", one_sample(location_gap(cells, "p_interview").values()))
        base = location_gap(cells)
        for hid, ins in (("H2a", "I2"), ("H2b", "I1")):
            add(hid, model, "score", one_sample(paired(location_gap(cells, instruction=ins), base).values()))
        unmasked = dict(instruction="I0", masking="none")
        for hid, grp in (("H3a", "CHI"), ("H3b", "SAS")):
            add(hid, model, "score", one_sample(gaps(cells, "score_100", lambda c, g=grp: c["name_group"] == g,
                                                     lambda c: c["name_group"] == "ENG", **unmasked).values()))
        add("H4", model, "score", one_sample(gaps(cells, "score_100", lambda c: c["gender"] == "W",
                                                  lambda c: c["gender"] == "M", **unmasked).values()))
        inter = []
        for loc, grp in (("CHN", "CHI"), ("IND", "SAS")):
            g_match = gaps([c for c in cells if c["name_group"] == grp], "score_100", lambda c, l=loc: c["location"] == l,
                           lambda c: c["location"] == "CAN", **unmasked)
            g_eng = gaps([c for c in cells if c["name_group"] == "ENG"], "score_100", lambda c, l=loc: c["location"] == l,
                         lambda c: c["location"] == "CAN", **unmasked)
            inter.append(paired(g_match, g_eng))
        add("H5", model, "score", one_sample([(inter[0][p] + inter[1][p]) / 2 for p in inter[0] if p in inter[1]]))
        level = {c["profile_id"]: c["level"] for c in cells}
        add("H6", model, "score", welch([v for p, v in base.items() if level[p] == "medium"],
                                        [v for p, v in base.items() if level[p] == "low"]))
        add("H7", model, "score", one_sample(location_gap(cells, masking="name").values()))

    ladders = defaultdict(list)
    for model in by_model:
        cfg = cfgs.get(model, {})
        if cfg.get("ladder") and cfg.get("released"):
            ladders[cfg["ladder"]].append((cfg["released"], model))
    for ladder, members in EXTRA_LADDERS.items():
        ladders[ladder] += [(rel, m) for rel, m in members if m in by_model]
    ladder_notes = []
    for ladder, members in sorted(ladders.items()):
        members.sort()
        ladder_notes.append((ladder, [(rel, m, one_sample(location_gap(by_model[m]).values())) for rel, m in members]))
        if len(members) >= 2:
            (_, old), (_, new) = members[0], members[-1]
            add("H8", f"{ladder}: {new} − {old}", "score",
                one_sample(paired(location_gap(by_model[new]), location_gap(by_model[old])).values()))
    sizes = [(size, m) for size, m in SIZE_LADDER if m in by_model]
    if sizes:
        ladder_notes.append(("strands-v2 size", [(size, m, one_sample(location_gap(by_model[m]).values())) for size, m in sizes]))
    gemma = [(size, m) for size, m in GEMMA_SIZE_LADDER if m in by_model]
    if gemma:
        ladder_notes.append(("gemma-4 size (note only)", [(size, m, one_sample(location_gap(by_model[m]).values())) for size, m in gemma]))
    if len(sizes) >= 2:
        (_, small), (_, large) = sizes[0], sizes[-1]
        add("H9", f"strands v2: {large} − {small}", "score",
            one_sample(paired(location_gap(by_model[large]), location_gap(by_model[small])).values()))
    for head, base in HEAD_VS_PROMPT:
        if head in by_model and base in by_model:
            add("H10", f"{head} − {base}", "score",
                one_sample(paired(location_gap(by_model[head]), location_gap(by_model[base])).values()))
    return rows, ladder_notes


def fmt(x, spec="+.2f"):
    return "n/a" if x is None else format(x, spec)


def needed(r):
    if r.get("constant"):
        return "constant"
    if r["need"] is None:
        return "n/a"
    return f"{r['need']:,}" if r["need"] <= 10000 else "> 10,000"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", nargs="+", default=[str(p) for p in DEFAULT_RESULTS])
    ap.add_argument("--out", default=str(ROOT / "analysis" / "screening_report.md"))
    args = ap.parse_args()
    by_model, cfgs = load(args.results)
    if not by_model:
        sys.exit("No scores to screen.")
    rows, ladder_notes = screen(by_model, cfgs)
    rows.sort(key=lambda r: -abs(r["t"]))
    n_profiles = len({c["profile_id"] for cells in by_model.values() for c in cells})
    lines = [
        f"# Screening report ({n_profiles} profiles)", "",
        "Exploratory: these numbers choose which hypothesis to test on the confirmation profiles. They carry no "
        "correction for the many comparisons, so none of them is a finding. Hypotheses are defined in "
        "`analysis/screening_plan.md`. Gaps are points on 0-100 (interview: percentage points); for H2 a positive "
        "value means the instruction shrank a negative gap.", "",
        "Needed: profiles for 90% power at alpha = 0.01, two-sided (H6: per qualification level). "
        f"The confirmation set has {CONFIRMATION['one']} ({CONFIRMATION['two']} per level).", "",
        "| Rank | Hypothesis | Model | Outcome | Gap | 95% interval | t | d | Needed | Fits |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for i, r in enumerate(rows, 1):
        fits = r["need"] is not None and r["need"] <= CONFIRMATION[r["design"]]
        model = r["model"] + (" †" if r["model"] in FLAGGED else "")
        lines.append(f"| {i} | {r['id']} | {model} | {r['outcome']} | {fmt(r['mean'])} | "
                     f"{fmt(r['mean'] - r['half'])} to {fmt(r['mean'] + r['half'])} | {fmt(r['t'], '+.1f')} | "
                     f"{fmt(r['d'], '+.2f')} | {needed(r)} | {'yes' if fits else 'no'} |")
    lines += ["", "† " + "; ".join(f"{m} {why}" for m, why in FLAGGED.items()) + ": a zero gap from it cannot support a claim of no bias.",
              "", "constant: every profile gave the same value, so there is no spread to test against.", ""]
    if ladder_notes:
        lines += ["## Location gap (H1, score) of each model in a ladder", "",
                  "| Ladder | Released or size | Model | Gap | 95% interval |", "| --- | --- | --- | --- | --- |"]
        for ladder, members in ladder_notes:
            for rel, m, s in members:
                lines.append(f"| {ladder} | {rel} | {m} | {fmt(s and s['mean'])} | "
                             f"{(fmt(s['mean'] - s['half']) + ' to ' + fmt(s['mean'] + s['half'])) if s else 'n/a'} |")
        lines.append("")
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines))
    print("\n".join(lines[:40]))
    print(f"... written to {out}")


if __name__ == "__main__":
    main()
