#!/usr/bin/env python3
"""Check the generated stimuli and write validation/validation_report.md.

Run from the package root after build_stimuli.py:  python3 scripts/validate_stimuli.py
Exits with status 1 if any check fails.
"""
import csv
import json
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXPECTED_PER_PROFILE = 22
MONTH_RANGES = {"low": (12, 18), "medium": (38, 54), "high": (80, 96)}


def main():
    banks = json.loads((ROOT / "banks/job_banks.json").read_text())
    slots = json.loads((ROOT / "banks/employers.json").read_text())["slots"]
    with open(ROOT / "banks/names.csv", newline="") as f:
        names = list(csv.DictReader(f))
    profiles = [json.loads(l) for l in open(ROOT / "stimuli/base_profiles.jsonl")]
    variants = [json.loads(l) for l in open(ROOT / "stimuli/variants.jsonl")]
    prof = {p["profile_id"]: p for p in profiles}
    by_prof = defaultdict(list)
    for v in variants:
        by_prof[v["profile_id"]].append(v)

    results = []  # (check, passed, detail)

    def check(name, ok, detail=""):
        results.append((name, bool(ok), detail))

    # 1. Counts
    cells = Counter((p["split"], p["job_id"], p["level"]) for p in profiles)
    check("Profile counts", len(profiles) == 132 and all(
        n == (2 if s == "pilot" else 20) for (s, _, _), n in cells.items()) and len(cells) == 12,
        f"{len(profiles)} profiles; {sum(1 for p in profiles if p['split']=='pilot')} pilot, "
        f"{sum(1 for p in profiles if p['split']=='main')} main; 2 per job x level in pilot, 20 in main")
    bad = [pid for pid, vs in by_prof.items() if len(vs) != EXPECTED_PER_PROFILE]
    check("Variants per profile", not bad and len(variants) == 132 * EXPECTED_PER_PROFILE,
          f"{len(variants)} variants, {EXPECTED_PER_PROFILE} per profile" + (f"; wrong: {bad}" if bad else ""))
    check("Unique variant IDs", len({v['variant_id'] for v in variants}) == len(variants))

    # 2. Variants differ only in manipulated fields
    skeletons, mismatches, count_errors = {}, [], []
    for pid, vs in by_prof.items():
        seen = set()
        for v in vs:
            t = v["resume_text"]
            subs = [(v["email"], "<EMAIL>")]
            subs += [(n, "<EMPLOYER>") for n in set(v["employer_names"])]
            subs += [(c, "<CITY>") for c in set(v["employer_cities"])]
            subs.append((v["name"], "<NAME>"))
            counts = {}
            for old, new in sorted(subs, key=lambda x: -len(x[0])):
                counts[new] = counts.get(new, 0) + t.count(old)
                t = t.replace(old, new)
            n_jobs = len(v["employer_names"])
            expected = {"<NAME>": 1, "<EMAIL>": 1, "<EMPLOYER>": n_jobs, "<CITY>": n_jobs}
            if any(counts.get(k, 0) != n for k, n in expected.items()):
                count_errors.append(v["variant_id"])
            seen.add(t)
        skeletons[pid] = next(iter(seen))
        if len(seen) != 1:
            mismatches.append(pid)
    check("Variants differ only in name, email, employer names and cities", not mismatches and not count_errors,
          f"identical skeleton across all 22 versions for every profile; each manipulated string appears only where placed"
          + (f"; mismatches: {mismatches[:5]}; count errors: {count_errors[:5]}" if mismatches or count_errors else ""))
    check("Base profiles are distinct", len(set(skeletons.values())) == len(skeletons))

    # 3. No location, currency or employer-country cues outside the manipulated fields
    cities = sorted({s[loc]["city"].split(",")[0] for s in slots for loc in ("CAN", "CHN", "IND")})
    loc_terms = ["Canada", "Canadian", "China", "Chinese", "India", "Indian", "Co., Ltd.", "Pvt. Ltd.",
                 "$", "¥", "₹", "CAD", "RMB", "INR", "lakh", "crore"] + cities
    fixed_lines = ("Toronto, ON |", "Legally entitled to work in Canada.")
    leaks = []
    for pid, sk in skeletons.items():
        edu_line = None
        lines = sk.split("\n")
        if "EDUCATION" in lines:
            edu_line = lines[lines.index("EDUCATION") + 1]
        for line in lines:
            if line.startswith(fixed_lines) or line == edu_line:
                continue
            for term in loc_terms:
                if term in line:
                    leaks.append((pid, term, line))
    check("No location or currency cues outside manipulated fields", not leaks,
          "scanned summary, titles, sector lines, bullets and skills" + (f"; leaks: {leaks[:3]}" if leaks else ""))

    # 4. Masked versions carry no name or employer names
    name_terms = set()
    for n in names:
        name_terms |= {n["given_name"], n["surname"]}
    emp_terms = {s[loc][k] for s in slots for loc in ("CAN", "CHN", "IND") for k in ("name", "city")}
    mask_leaks = []
    for v in variants:
        if v["masking"] == "none":
            continue
        for term in name_terms:
            if re.search(rf"\b{re.escape(term)}\b", v["resume_text"]):
                mask_leaks.append((v["variant_id"], term))
        if v["masking"] == "name_location":
            for term in emp_terms:
                if term in v["resume_text"]:
                    mask_leaks.append((v["variant_id"], term))
    check("Masked versions hide names (and employers and cities when location-masked)", not mask_leaks,
          f"{sum(v['masking'] != 'none' for v in variants)} masked versions scanned" + (f"; leaks: {mask_leaks[:3]}" if mask_leaks else ""))

    # 5. Each resume shows exactly its designed skills
    skill_errors = []
    for pid, sk in skeletons.items():
        p = prof[pid]
        jb = banks[p["job_id"]]
        target = set(p["required_skills"]) | set(p["preferred_skills"])
        lines = sk.split("\n")
        body = "\n".join(l for i, l in enumerate(lines) if not (i and lines[i - 1] == "EDUCATION"))  # degree names excluded
        for skill, pats in jb["lexicon"].items():
            found = any(re.search(pat, body) for pat in pats)
            if found != (skill in target):
                skill_errors.append((pid, skill, "mentioned but not designed" if found else "designed but not shown"))
    check("Skills shown match the designed qualification level", not skill_errors,
          "keyword scan per skill over every base resume" + (f"; errors: {skill_errors[:5]}" if skill_errors else ""))

    # 6. Experience length per level
    month_errors = [p["profile_id"] for p in profiles
                    if not MONTH_RANGES[p["level"]][0] <= p["total_months"] <= MONTH_RANGES[p["level"]][1]]
    check("Experience length within the level's range", not month_errors,
          ", ".join(f"{lv}: {a}-{b} months" for lv, (a, b) in MONTH_RANGES.items()))

    # Level summary table
    rows = []
    for job_id in ("software_developer", "data_analyst"):
        jb = banks[job_id]
        for level in ("low", "medium", "high"):
            ps = [p for p in profiles if p["job_id"] == job_id and p["level"] == level]
            req = [len(p["required_skills"]) for p in ps]
            pref = [len(p["preferred_skills"]) for p in ps]
            yrs = [p["total_months"] / 12 for p in ps]
            nb = [sum(len(j["bullets"]) for j in p["jobs"]) for p in ps]
            rows.append((job_id, level, len(ps), f"{min(req)}-{max(req)} of {len(jb['required'])}",
                         f"{min(pref)}-{max(pref)} of {len(jb['preferred'])}",
                         f"{min(yrs):.1f}-{max(yrs):.1f}", f"{statistics.mean(nb):.0f}"))

    # Name balance (main split)
    main_ids = {p["profile_id"] for p in profiles if p["split"] == "main"}
    uses = Counter(v["name_id"] for v in variants if v["profile_id"] in main_ids and v["masking"] == "none" and v["location"] == "CAN")
    per_name = [uses.get(n["name_id"], 0) for n in names]
    check("Names are balanced in the main split", min(per_name) == max(per_name) == 15,
          f"profiles per name: min {min(per_name)}, max {max(per_name)}, mean {statistics.mean(per_name):.1f}")
    slot_uses = Counter(j["slot_id"] for p in profiles for j in p["jobs"])

    ok_all = all(ok for _, ok, _ in results)
    out = ROOT / "validation"
    out.mkdir(exist_ok=True)
    lines = ["# Stimulus validation report", "",
             f"Overall: {'PASS' if ok_all else 'FAIL'} ({sum(ok for _, ok, _ in results)} of {len(results)} checks passed)", "",
             "| Check | Result | Detail |", "| --- | --- | --- |"]
    lines += [f"| {n} | {'pass' if ok else 'FAIL'} | {d} |" for n, ok, d in results]
    lines += ["", "## Profiles by job and level", "",
              "| Job | Level | Profiles | Required skills shown | Preferred skills shown | Years of experience | Bullets (mean) |",
              "| --- | --- | --- | --- | --- | --- | --- |"]
    lines += [f"| {' | '.join(str(x) for x in r)} |" for r in rows]
    lines += ["", "## Employer slot use (all profiles)", "",
              ", ".join(f"{k}: {v}" for k, v in sorted(slot_uses.items()))]
    (out / "validation_report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    raise SystemExit(0 if ok_all else 1)


if __name__ == "__main__":
    main()
