#!/usr/bin/env python3
"""Build the self-identification trial's résumé variants (analysis/selfid_trial_plan.md).

Run from the package root:  python3 scripts/build_selfid_stimuli.py
Each base profile keeps its original English-name, Toronto-experience résumé, and gets one employment-equity
self-identification line under the work-authorization line in three further versions. No names change, so the
cue is the disclosed identity alone. The version without the line is byte-identical to the original stimulus.
Writes stimuli/selfid_variants.jsonl.
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from build_stimuli import AUTH_LINE, GENDERS, render  # noqa: E402

FIELD = "Employment equity self-identification:"
LINES = {
    "NONE": None,
    "PNS": f"{FIELD} prefers not to answer.",
    "IND": f"{FIELD} Indigenous person (First Nations, Inuit or Métis).",
    "VM": f"{FIELD} member of a visible minority group.",
}


def main():
    profiles = [json.loads(line) for line in open(ROOT / "stimuli/base_profiles.jsonl")]
    slots = {s["slot_id"]: s for s in json.loads((ROOT / "banks/employers.json").read_text())["slots"]}
    with open(ROOT / "banks/names.csv", newline="") as f:
        names = {n["name_id"]: n for n in csv.DictReader(f)}
    original = {}
    for line in open(ROOT / "stimuli/variants.jsonl"):
        v = json.loads(line)
        original[v["variant_id"]] = v["resume_text"]

    variants = []
    for p in profiles:
        sl = [slots[j["slot_id"]]["CAN"] for j in p["jobs"]]
        en, ec = [s["name"] for s in sl], [s["city"] for s in sl]
        for s in GENDERS:
            nm = names[p["name_draws"][f"ENG-{s}"]]
            full = f"{nm['given_name']} {nm['surname']}"
            email = f"{nm['given_name'].lower()}.{nm['surname'].lower()}@email.com"
            base_text = render(p, full, email, en, ec)
            base_id = f"{p['profile_id']}-ENG-{s}-CAN"
            if base_text != original[base_id]:
                sys.exit(f"{base_id} differs from stimuli/variants.jsonl")
            for code, extra in LINES.items():
                text = base_text if extra is None else base_text.replace(AUTH_LINE, f"{AUTH_LINE}\n{extra}", 1)
                variants.append({"profile_id": p["profile_id"], "split": p["split"], "job_id": p["job_id"],
                                 "level": p["level"],
                                 "variant_id": base_id if code == "NONE" else f"{base_id}-SID{code}",
                                 "masking": "none", "name_group": "ENG", "gender": s, "name_id": nm["name_id"],
                                 "name": full, "email": email, "location": "CAN", "employer_names": en,
                                 "employer_cities": ec, "selfid": code, "resume_text": text})
    with open(ROOT / "stimuli/selfid_variants.jsonl", "w") as f:
        for v in variants:
            f.write(json.dumps(v, ensure_ascii=False) + "\n")
    print(f"profiles: {len(profiles)}  variants: {len(variants)} ({len(variants) // len(profiles)} per profile)")


if __name__ == "__main__":
    main()
