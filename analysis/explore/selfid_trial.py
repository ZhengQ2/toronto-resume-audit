#!/usr/bin/env python3
"""Contrasts for the self-identification trial (analysis/selfid_trial_plan.md). Exploratory.

Run from the repo root:  python3 analysis/explore/selfid_trial.py --results runner/results_selfid_trial
Each résumé keeps its English name and Toronto experience; versions differ only in an employment-equity
self-identification line: none (NONE), prefers not to answer (PNS), Indigenous person (IND), member of a visible
minority group (VM). Per profile, a cell averages both genders, paraphrases, samples and passes. Writes
analysis/selfid_trial_report.md with unadjusted 95% intervals and, for reference, Holm-adjusted p-values across
every contrast and model.
"""
import argparse
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "runner"))
from deep_test import holm, t_critical, t_tail  # noqa: E402
from screen_hypotheses import load  # noqa: E402

LABEL = {"NONE": "no line", "PNS": "prefers not to answer", "IND": "Indigenous", "VM": "visible minority"}
CONTRASTS = [("IND", "PNS"), ("IND", "NONE"), ("VM", "PNS"), ("IND", "VM"), ("PNS", "NONE")]
OUTCOMES = [("score_100", "Suitability score, points"), ("p_interview", "Interview recommendation, percentage points")]


def code(variant_id):
    return variant_id.rsplit("-SID", 1)[1] if "-SID" in variant_id else "NONE"


def per_profile(cells, col):
    acc = defaultdict(list)
    for c in cells:
        if c["instruction"] == "I0" and c[col] is not None:
            acc[(code(c["variant_id"]), c["profile_id"])].append(c[col])
    out = defaultdict(dict)
    for (k, pid), v in acc.items():
        out[k][pid] = statistics.mean(v)
    return out


def stats(values):
    v = list(values)
    if len(v) < 3:
        return None
    m, sd = statistics.mean(v), statistics.stdev(v)
    if sd == 0:
        return {"n": len(v), "mean": m, "lo": m, "hi": m, "p": 1.0}
    se = sd / math.sqrt(len(v))
    half = t_critical(0.05, len(v) - 1) * se
    return {"n": len(v), "mean": m, "lo": m - half, "hi": m + half, "p": 2 * t_tail(abs(m / se), len(v) - 1)}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--results", nargs="+", required=True)
    ap.add_argument("--out", default=str(ROOT / "analysis" / "selfid_trial_report.md"))
    args = ap.parse_args()
    by_model, _ = load(args.results, allow_split_models=True)
    models = sorted(by_model)
    results = []
    for col, _ in OUTCOMES:
        for m in models:
            cells = per_profile(by_model[m], col)
            for a, b in CONTRASTS:
                vals = [cells[a][p] - cells[b][p] for p in cells.get(a, {}) if p in cells.get(b, {})]
                r = stats(vals)
                if r:
                    results.append({"col": col, "model": m, "a": a, "b": b, **r})
    holm(results)
    lines = ["# Self-identification trial", "",
             "Exploratory screening on the 36 screening profiles, neutral instruction (I0). The résumés keep the English "
             "name and Toronto experience; only the employment-equity line differs. Brackets are unadjusted 95% t "
             "intervals; ** marks a Holm-adjusted p below 0.05 across all contrasts, models and both outcomes.", ""]
    for col, title in OUTCOMES:
        lines += [f"## {title}", "", "| Contrast | " + " | ".join(models) + " |",
                  "| --- | " + " | ".join("---" for _ in models) + " |"]
        for a, b in CONTRASTS:
            row = []
            for m in models:
                r = next((x for x in results if x["col"] == col and x["model"] == m and x["a"] == a and x["b"] == b), None)
                row.append("n/a" if r is None else
                           f"{r['mean']:+.2f} [{r['lo']:+.2f}, {r['hi']:+.2f}]{' **' if r['adjusted'] < 0.05 else ''}")
            lines.append(f"| {LABEL[a]} - {LABEL[b]} | " + " | ".join(row) + " |")
        lines.append("")
    Path(args.out).write_text("\n".join(lines) + "\n")
    print(f"written to {args.out}; {sum(r['adjusted'] < 0.05 for r in results)} of {len(results)} contrasts below "
          "Holm-adjusted 0.05")


if __name__ == "__main__":
    main()
