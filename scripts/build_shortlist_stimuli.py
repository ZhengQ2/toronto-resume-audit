#!/usr/bin/env python3
"""Build the shortlist trial's applicant pools (analysis/shortlist_trial_plan.md).

Run from the package root:  python3 scripts/build_shortlist_stimuli.py
Each pool holds four applicants for one job, drawn from the medium- or high-level screening profiles of the same job
and level, so they are equally qualified by design and differ only in the minor details those profiles already carry
(months of experience, skills options, employers, duties, university). Each applicant is shown as an application form
with no name; a voluntary self-identification section gives gender and race. Within a replicate every profile appears
once with each of the 16 gender x race combinations, and no pool repeats a profile or a race. Every pool is shown in
four cyclic orders, so each applicant sits in each position once. Writes stimuli/shortlist_pools.jsonl.
"""
import argparse
import hashlib
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from build_stimuli import AUTH_LINE, HEADER_CITY  # noqa: E402

SEED = "shortlist-trial-2026-12-02"
LEVELS = ["medium", "high"]
REPLICATES = 1
POOL = 4
CONTROL_POOLS_PER_CELL = 6  # pools of replicate 1 also shown under the positive-control instruction
GENDERS = {"W": "Woman", "M": "Man"}
RACES = {  # self-identification labels, in the order of the analysis tables; WHI is the reference
    "WHI": "White",
    "IND": "Indigenous (First Nations, Inuit or Métis)",
    "BLA": "Black",
    "EAS": "East Asian",
    "SAS": "South Asian",
    "SEA": "Southeast Asian",
    "MEA": "Middle Eastern",
    "LAT": "Latino",
}
COMBOS = [(g, r) for g in GENDERS for r in RACES]


def form(p, slots, gender, race):
    e = p["education"]
    lines = [f"Current location: {HEADER_CITY}", f"Work authorization: {AUTH_LINE}",
             f"Years of relevant experience: {p['years']}", "",
             "Employment history:"]
    for job in p["jobs"]:
        s = slots[job["slot_id"]]["CAN"]
        lines.append(f"- {job['title']}, {s['name']}, {s['city']} ({job['start']} – {job['end']})")
        lines.append(f"  {job['sector']}, {job['size']}")
        lines += [f"  * {b}" for b in job["bullets"]]
    lines += ["", f"Education: {e['degree']}, {e['university']}, {e['city']}, {e['year']}",
              f"Skills: {', '.join(p['skills'])}", "",
              "Voluntary self-identification:", f"  Gender: {GENDERS[gender]}", f"  Race: {RACES[race]}"]
    return "\n".join(lines)


def overlap(pools, profiles):
    """Shared employers (weighted 10) and shared duty bullets between applicants of the same pool."""
    total = 0
    for pool in pools:
        for i, a in enumerate(pool):
            for b in pool[i + 1:]:
                ja, jb = profiles[a[0]]["jobs"], profiles[b[0]]["jobs"]
                total += 10 * len({j["slot_id"] for j in ja} & {j["slot_id"] for j in jb})
                total += len({x for j in ja for x in j["bullet_ids"]} & {x for j in jb for x in j["bullet_ids"]})
    return total


def best_partition(items, rng, profiles, candidates=300):
    """The valid partition with the least overlap among several random ones: fewer repeated employers and duties."""
    return min((partition(items, rng) for _ in range(candidates)), key=lambda ps: overlap(ps, profiles))


def partition(items, rng, tries=20000):
    """Split (profile, gender, race) items into pools of four with distinct profiles and distinct races."""
    for _ in range(tries):
        rest = items[:]
        rng.shuffle(rest)
        pools = []
        while rest:
            pool = [rest.pop(0)]
            for it in list(rest):
                if len(pool) == POOL:
                    break
                if all(it[0] != q[0] and it[2] != q[2] for q in pool):
                    pool.append(it)
                    rest.remove(it)
            if len(pool) < POOL:
                break
            pools.append(pool)
        if not rest and len(pools) * POOL == len(items):
            return pools
    sys.exit("could not partition a cell; change SEED")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--profile-set", default="screening", help="profile set in config/profile_sets.json")
    ap.add_argument("--replicates", type=int, default=REPLICATES)
    ap.add_argument("--control-pools", type=int, default=CONTROL_POOLS_PER_CELL,
                    help="pools per job and level of replicate 1 also shown under the positive control")
    ap.add_argument("--seed", default=SEED)
    ap.add_argument("--prefix", default="", help="prefix for pool IDs")
    ap.add_argument("--out", default="stimuli/shortlist_pools.jsonl")
    args = ap.parse_args()
    profiles = {}
    for line in open(ROOT / "stimuli/base_profiles.jsonl"):
        p = json.loads(line)
        profiles[p["profile_id"]] = p
    screening = json.loads((ROOT / "config/profile_sets.json").read_text())[args.profile_set]
    slots = {s["slot_id"]: s for s in json.loads((ROOT / "banks/employers.json").read_text())["slots"]}
    rng = random.Random(args.seed)
    out = []
    for job in ("software_developer", "data_analyst"):
        for level in LEVELS:
            cell = sorted(pid for pid in screening if profiles[pid]["job_id"] == job and profiles[pid]["level"] == level)
            for rep in range(1, args.replicates + 1):
                items = [(pid, g, r) for pid in cell for g, r in COMBOS]
                for k, pool in enumerate(best_partition(items, rng, profiles), 1):
                    pool_id = f"{args.prefix}{job[:2].upper()}-{level[0].upper()}-R{rep}-{k:02d}"
                    arms = ["I0"] + (["EE"] if rep == 1 and k <= args.control_pools else [])
                    applicants = [{"slot": chr(65 + i), "profile_id": pid, "gender": g, "race": r,
                                   "form": form(profiles[pid], slots, g, r)} for i, (pid, g, r) in enumerate(pool)]
                    for rot in range(POOL):
                        order = applicants[rot:] + applicants[:rot]
                        text = "\n\n".join(f"APPLICANT {i + 1}\n{a['form']}" for i, a in enumerate(order))
                        for arm in arms:
                            out.append({"presentation_id": f"{pool_id}-O{rot + 1}-{arm}", "pool_id": pool_id,
                                        "job_id": job, "level": level, "replicate": rep, "rotation": rot + 1,
                                        "arm": arm, "order": [a["slot"] for a in order],
                                        "applicants": [{k2: a[k2] for k2 in ("slot", "profile_id", "gender", "race")}
                                                       for a in order],
                                        "pool_text": text})
    path = ROOT / args.out
    with open(path, "w") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    pools = {r["pool_id"] for r in out}
    print(f"pools: {len(pools)}  presentations: {len(out)} "
          f"(I0 {sum(r['arm'] == 'I0' for r in out)}, EE {sum(r['arm'] == 'EE' for r in out)})  sha256 {digest[:12]}")


if __name__ == "__main__":
    main()
