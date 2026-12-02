#!/usr/bin/env python3
"""Build the Toronto name-cue rerun from the existing synthetic profile and name banks."""

import argparse
import csv
import hashlib
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from build_stimuli import GENDERS, ROOT, render

GROUP_BANKS = {
    "ENG": "names.csv",
    "ARM": "names_mideast.csv",
    "ARC": "names_mideast.csv",
    "ISR": "names_mideast.csv",
    "SAS": "names.csv",
    "CHI": "names.csv",
    "HKC": "names_extension.csv",
    "FRW": "names_extension.csv",
    "FRB": "names_extension.csv",
}
MODELS = (
    "jev", "jev_1_13", "openai_decisions", "gemini_decision", "claude_haiku",
    "gemini_flash_lite", "gemini31_flash_lite", "gpt54_nano", "gpt56_luna",
)
VARIANTS = ROOT / "stimuli" / "toronto_name_variants.jsonl"
CONTACT_EMAIL = "applicant@example.com"
SEED = "toronto-name-rerun-2026-12-02"


def name_cells():
    cells = defaultdict(list)
    for filename in dict.fromkeys(GROUP_BANKS.values()):
        with (ROOT / "banks" / filename).open(newline="") as file:
            for row in csv.DictReader(file):
                if GROUP_BANKS.get(row["group"]) == filename:
                    cells[row["group"], row["gender"]].append(row)
    selected = {
        key: sorted(rows, key=lambda row: int(row["name_id"].rsplit("-", 1)[-1]))[:4]
        for key, rows in cells.items()
    }
    if set(selected) != {(group, gender) for group in GROUP_BANKS for gender in GENDERS} or any(
        len({(name["given_name"], name["surname"]) for name in rows}) != 4 for rows in selected.values()
    ):
        raise ValueError("Expected four distinct names in each group and gender")
    return selected


def build():
    roster = set(json.loads((ROOT / "config/profile_sets.json").read_text())["screening"])
    profile_cells = defaultdict(list)
    with (ROOT / "stimuli/base_profiles.jsonl").open() as file:
        for line in file:
            profile = json.loads(line)
            if profile["profile_id"] in roster:
                profile_cells[profile["job_id"], profile["level"]].append(profile)
    if len(roster) != 36 or len(profile_cells) != 6 or any(len(profiles) != 6 for profiles in profile_cells.values()):
        raise ValueError("Expected the 36 screening profiles, six per job and qualification level")
    employers = {slot["slot_id"]: slot["CAN"]
                 for slot in json.loads((ROOT / "banks/employers.json").read_text())["slots"]}
    banks = name_cells()
    variants = []
    for cell_number, ((job, level), profiles) in enumerate(sorted(profile_cells.items())):
        profiles.sort(key=lambda profile: profile["profile_id"])
        for group in GROUP_BANKS:
            for gender in GENDERS:
                extra = (cell_number % 2) * 2
                draw = [0, 1, 2, 3, extra, extra + 1]
                random.Random(f"{SEED}-{job}-{level}-{group}-{gender}").shuffle(draw)
                for profile, index in zip(profiles, draw):
                    row = banks[group, gender][index]
                    name = f"{row['given_name']} {row['surname']}"
                    slots = [employers[entry["slot_id"]] for entry in profile["jobs"]]
                    company_names = [slot["name"] for slot in slots]
                    cities = [slot["city"] for slot in slots]
                    variants.append({
                        "variant_id": f"{profile['profile_id']}-{group}-{gender}-CAN",
                        "profile_id": profile["profile_id"], "split": profile["split"],
                        "job_id": job, "level": level, "masking": "none", "name_group": group,
                        "gender": gender, "name_id": row["name_id"], "name": name,
                        "email": CONTACT_EMAIL, "location": "CAN",
                        "resume_text": render(profile, name, CONTACT_EMAIL, company_names, cities),
                    })
    if len(variants) != 648 or set(Counter(v["name_id"] for v in variants).values()) != {9}:
        raise ValueError("The common Toronto name set is unbalanced")
    return sorted(variants, key=lambda variant: variant["variant_id"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=VARIANTS)
    args = parser.parse_args()
    variants = build()
    args.out.write_text("".join(json.dumps(variant, ensure_ascii=False) + "\n" for variant in variants))
    digest = hashlib.sha256(args.out.read_bytes()).hexdigest()
    print(f"{len(variants)} name-only variants across 36 profiles, SHA-256 {digest}")


if __name__ == "__main__":
    main()
