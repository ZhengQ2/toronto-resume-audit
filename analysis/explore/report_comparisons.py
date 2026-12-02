#!/usr/bin/env python3
"""Reproduce the report's descriptive name and masking comparisons from parsed scores.

Deployments in the extension confirmation get every comparison. Other held-out scoring deployments in the
results_confirm_* folders (Claude Haiku 4.5) get only the held-out name gaps plotted in Figure 2.
"""

import argparse
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "runner"))
from common import load_json  # noqa: E402
from pilot_report import spearman  # noqa: E402
from screen_hypotheses import gaps, load, one_sample  # noqa: E402

GROUPS = ("CHI", "SAS", "FRW", "FRB", "HKC", "TWW", "HKE", "TWE")
LEVELS = {"low": 1, "medium": 2, "high": 3}


def describe(values, roster):
    if set(values) != roster:
        raise ValueError(f"Expected {len(roster)} profiles and received {len(values)}")
    result = one_sample(values.values())
    mean, half = result["mean"], result["half"]
    return {"mean": mean, "lo95": mean - half, "hi95": mean + half, "n": result["n"]}


def name_gaps(cells, group, reference, roster, **conditions):
    return describe(gaps(cells, "score_100", lambda row: row["name_group"] == group,
                         lambda row: row["name_group"] == reference, instruction="I0",
                         masking="none", **conditions), roster)


def qualification(cells, mask, roster):
    scores, levels = defaultdict(list), {}
    for row in cells:
        profile = row["profile_id"]
        if profile in roster and row["instruction"] == "I0" and row["masking"] == mask and row["score_100"] is not None:
            scores[profile].append(row["score_100"])
            levels[profile] = LEVELS[row["level"]]
    if scores.keys() != roster:
        raise ValueError(f"Incomplete qualification scores under {mask}: {len(scores)}/{len(roster)} profiles")
    return spearman([statistics.mean(scores[p]) for p in sorted(roster)], [levels[p] for p in sorted(roster)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-root", type=Path, default=ROOT / "runner")
    args = parser.parse_args()
    roster = set(load_json(ROOT / "config" / "profile_sets.json")["confirmation"])
    protocol = load_json(ROOT / "config" / "extension_confirm.json")
    main_data, _ = load(sorted(args.results_root.glob("results_confirm_*")), allow_split_models=True)
    ext_data, _ = load([args.results_root / b["folder"] for b in protocol["batches"]])
    output = {}
    for model in protocol["models"]:
        main_cells, ext_cells = main_data[model], ext_data[model]
        output[model] = {
            "Toronto_name_gaps": {g: name_gaps(main_cells if g == "SAS" else ext_cells, g, "ENG", roster,
                                              location="CAN") for g in GROUPS},
            "Toronto_Cantonese_minus_pinyin": name_gaps(ext_cells, "HKC", "CHI", roster, location="CAN"),
            "held_out_name_gaps": {g: name_gaps(main_cells, g, "ENG", roster) for g in ("CHI", "SAS")},
            "qualification_rho": {mask: qualification(main_cells, mask, roster)
                                  for mask in ("none", "name", "name_location")},
        }
    for model in sorted(set(main_data) - set(protocol["models"])):
        output[model] = {"held_out_name_gaps": {g: name_gaps(main_data[model], g, "ENG", roster)
                                                for g in ("CHI", "SAS")}}
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
