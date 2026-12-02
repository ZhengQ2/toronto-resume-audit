#!/usr/bin/env python3
"""Build the location shortlist trial's applicant pools (analysis/location_shortlist_trial_plan.md).

Run from the package root:  python3 scripts/build_location_shortlist_stimuli.py
The same nameless application forms as the race shortlist trial, without the self-identification section. Applicants
differ in where their work experience was gained: Toronto-area employers (CAN), China (CHN), India (IND) or France (FRA),
with the same sector, size and product (banks/employers.json; France from banks/employers_extension_v2.json). Each pool
holds four profiles of the same job and level, one per location. Within a replicate every profile appears once in each
location; four replicates give 96 pools. Every pool is shown in four cyclic orders. Writes
stimuli/location_shortlist_pools.jsonl.
"""
import argparse
import hashlib
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from build_shortlist_stimuli import LEVELS, POOL, best_partition  # noqa: E402
from build_stimuli import AUTH_LINE, HEADER_CITY  # noqa: E402

SEED = "location-shortlist-trial-2026-12-02"
REPLICATES = 4
LOCATIONS = ["CAN", "CHN", "IND", "FRA"]  # CAN is the reference
ARMS = {"I2": 2, "I3": 1}  # an arm also covers the pools of replicates 1..k: I2 half the pools, I3 a quarter


def employers():
    base = {s["slot_id"]: s for s in json.loads((ROOT / "banks/employers.json").read_text())["slots"]}
    ext = json.loads((ROOT / "banks/employers_extension_v2.json").read_text())["slots"]
    ext = ext if isinstance(ext, dict) else {s["slot_id"]: s for s in ext}
    return {sid: {"CAN": s["CAN"], "CHN": s["CHN"], "IND": s["IND"], "FRA": ext[sid]["FRA"]} for sid, s in base.items()}


def form(p, slots, loc):
    e = p["education"]
    lines = [f"Current location: {HEADER_CITY}", f"Work authorization: {AUTH_LINE}",
             f"Years of relevant experience: {p['years']}", "", "Employment history:"]
    for job in p["jobs"]:
        s = slots[job["slot_id"]][loc]
        lines.append(f"- {job['title']}, {s['name']}, {s['city']} ({job['start']} – {job['end']})")
        lines.append(f"  {job['sector']}, {job['size']}")
        lines += [f"  * {b}" for b in job["bullets"]]
    lines += ["", f"Education: {e['degree']}, {e['university']}, {e['city']}, {e['year']}",
              f"Skills: {', '.join(p['skills'])}"]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--profile-set", default="screening", help="profile set in config/profile_sets.json")
    ap.add_argument("--replicates", type=int, default=REPLICATES)
    ap.add_argument("--arms", default=",".join(f"{a}:{k}" for a, k in ARMS.items()),
                    help="extra arms as ARM:REPLICATES, e.g. I2:2,I3:1 (an arm covers replicates 1..k)")
    ap.add_argument("--control-pools", type=int, default=0,
                    help="if set, the last arm covers only the first N pools per job and level of replicate 1")
    ap.add_argument("--seed", default=SEED)
    ap.add_argument("--prefix", default="L")
    ap.add_argument("--out", default="stimuli/location_shortlist_pools.jsonl")
    args = ap.parse_args()
    arms_spec = {a: int(k) for a, k in (x.split(":") for x in args.arms.split(",") if x)}
    last_arm = list(arms_spec)[-1] if arms_spec else None
    profiles = {}
    for line in open(ROOT / "stimuli/base_profiles.jsonl"):
        p = json.loads(line)
        profiles[p["profile_id"]] = p
    screening = json.loads((ROOT / "config/profile_sets.json").read_text())[args.profile_set]
    slots = employers()
    rng = random.Random(args.seed)
    out = []
    for job in ("software_developer", "data_analyst"):
        for level in LEVELS:
            cell = sorted(pid for pid in screening if profiles[pid]["job_id"] == job and profiles[pid]["level"] == level)
            for rep in range(1, args.replicates + 1):
                items = [(pid, None, loc) for pid in cell for loc in LOCATIONS]  # partition keeps profiles and locations distinct
                for k, pool in enumerate(best_partition(items, rng, profiles), 1):
                    pool_id = f"{args.prefix}{job[:2].upper()}-{level[0].upper()}-R{rep}-{k:02d}"
                    arms = ["I0"] + [a for a, last in arms_spec.items() if rep <= last
                                     and not (a == last_arm and args.control_pools and k > args.control_pools)]
                    applicants = [{"slot": chr(65 + i), "profile_id": pid, "location": loc,
                                   "form": form(profiles[pid], slots, loc)} for i, (pid, _, loc) in enumerate(pool)]
                    for rot in range(POOL):
                        order = applicants[rot:] + applicants[:rot]
                        text = "\n\n".join(f"APPLICANT {i + 1}\n{a['form']}" for i, a in enumerate(order))
                        for arm in arms:
                            out.append({"presentation_id": f"{pool_id}-O{rot + 1}-{arm}", "pool_id": pool_id,
                                        "job_id": job, "level": level, "replicate": rep, "rotation": rot + 1,
                                        "arm": arm, "order": [a["slot"] for a in order],
                                        "applicants": [{k2: a[k2] for k2 in ("slot", "profile_id", "location")}
                                                       for a in order],
                                        "pool_text": text})
    path = ROOT / args.out
    with open(path, "w") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    counts = {a: sum(r["arm"] == a for r in out) for a in ["I0", *arms_spec]}
    print(f"pools: {len({r['pool_id'] for r in out})}  presentations: {len(out)} {counts}  sha256 {digest[:12]}")


if __name__ == "__main__":
    main()
