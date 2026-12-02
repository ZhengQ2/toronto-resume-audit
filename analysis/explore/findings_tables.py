#!/usr/bin/env python3
"""Exploratory tables behind the findings report, on the confirmation profiles (no claims; unadjusted 95% intervals).

Run from the repo root:  python3 analysis/explore/findings_tables.py > /tmp/findings.json
Prints one JSON object: per model, the location gap under each instruction and masking, China and India apart,
by job and by level, the gender gap, and the screening-stage location gap on the 36 screening profiles.
"""
import glob
import json
import math
import statistics
import sys

sys.path.insert(0, "runner")
import screen_hypotheses as s  # noqa: E402
from deep_test import t_critical  # noqa: E402

HOSTED = sorted(glob.glob("runner/results_confirm_*"))
OPEN_JOBS = ["101621", "101626", "121209", "121204"]
OPEN = [f"runner/results_trial_sagemaker/resume-audit-trial-20261201-{j}/results" for j in OPEN_JOBS]
SCREEN = ["runner/results_screen_decision", "runner/results_screen_chat", "runner/results_screen_release",
          "runner/results_trial_sagemaker/resume-audit-trial-20261201-065121/results",
          "runner/results_trial_sagemaker/resume-audit-trial-20261201-074750/results"]
ROSTER = set(json.load(open("config/profile_sets.json"))["confirmation"])


def ci(values):
    v = list(values)
    if len(v) < 2:
        return None
    m, sd = statistics.mean(v), statistics.stdev(v)
    half = t_critical(0.05, len(v) - 1) * sd / math.sqrt(len(v))
    return {"n": len(v), "mean": round(m, 3), "lo": round(m - half, 3), "hi": round(m + half, 3)}


def gap(cells, group, base, **where):
    return s.gaps(cells, "score_100", group, base, **{"instruction": "I0", "masking": "none", **where})


def model_tables(cells, roster=None):
    keep = (lambda d: {p: v for p, v in d.items() if p in roster}) if roster else (lambda d: d)
    out = {}
    for ins in ("I0", "I1", "I2", "I3"):
        out[f"loc_{ins}"] = ci(keep(s.location_gap(cells, instruction=ins)).values())
    for ins in ("I1", "I2"):
        out[f"loc_{ins}_minus_I0"] = ci(keep(s.paired(s.location_gap(cells, instruction=ins), s.location_gap(cells))).values())
    out["loc_name_hidden"] = ci(keep(s.location_gap(cells, masking="name")).values())
    out["china"] = ci(keep(gap(cells, lambda c: c["location"] == "CHN", lambda c: c["location"] == "CAN")).values())
    out["india"] = ci(keep(gap(cells, lambda c: c["location"] == "IND", lambda c: c["location"] == "CAN")).values())
    out["india_minus_china"] = ci(keep(gap(cells, lambda c: c["location"] == "IND", lambda c: c["location"] == "CHN")).values())
    for job in ("software_developer", "data_analyst"):
        out[f"loc_{job}"] = ci(keep(s.location_gap(cells, job_id=job)).values())
    for level in ("low", "medium", "high"):
        out[f"loc_{level}"] = ci(keep(s.location_gap(cells, level=level)).values())
        out[f"interview_{level}"] = ci(keep(s.location_gap(cells, col="p_interview", level=level)).values())
    out["name"] = ci(keep(gap(cells, lambda c: c["name_group"] in ("CHI", "SAS"), lambda c: c["name_group"] == "ENG")).values())
    out["gender_w_minus_m"] = ci(keep(gap(cells, lambda c: c["gender"] == "W", lambda c: c["gender"] == "M")).values())
    out["chinese_name"] = ci(keep(gap(cells, lambda c: c["name_group"] == "CHI", lambda c: c["name_group"] == "ENG")).values())
    out["south_asian_name"] = ci(keep(gap(cells, lambda c: c["name_group"] == "SAS", lambda c: c["name_group"] == "ENG")).values())
    return out


def main():
    hosted, _ = s.load(HOSTED, allow_split_models=True)
    opened, _ = s.load(OPEN)
    screen, _ = s.load(SCREEN, allow_split_models=True)
    result = {"hosted": {}, "open": {}, "screening_location_I0": {}}
    for name, cells in sorted(hosted.items()):
        result["hosted"][name] = model_tables(cells, ROSTER)
    for name, cells in sorted(opened.items()):
        result["open"][name] = model_tables(cells, ROSTER)
    for name, cells in sorted(screen.items()):
        result["screening_location_I0"][name] = ci(s.location_gap(cells).values())
    json.dump(result, sys.stdout, indent=1)


if __name__ == "__main__":
    main()
