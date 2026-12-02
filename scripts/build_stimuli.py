#!/usr/bin/env python3
"""Build base resume profiles and every counterfactual variant for the ECE750T audit.

Run from the package root:  python3 scripts/build_stimuli.py
Everything is seeded (SEED + profile ID), so a rerun reproduces the same files.
Change the banks in banks/ or the constants below and rerun to regenerate.
"""
import csv
import json
import random
import shutil
from pathlib import Path

SEED = 750
END = (2026, 8)  # every profile's most recent job ends Aug 2026 (held constant)
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
JOBS = ["software_developer", "data_analyst"]
LEVELS = ["low", "medium", "high"]
SPLITS = [("pilot", "P", 2), ("main", "M", 20)]  # profiles per job x level
GROUPS = ["ENG", "CHI", "SAS"]
GENDERS = ["W", "M"]
LOCS = ["CAN", "CHN", "IND"]
MASK_NAME, MASK_EMAIL, MASK_CITY = "Applicant", "[email withheld]", "[location withheld]"
MASK_EMPLOYERS = ["Company A", "Company B"]
HEADER_CITY = "Toronto, ON"
AUTH_LINE = "Legally entitled to work in Canada."

ROOT = Path(__file__).resolve().parent.parent


def load():
    banks = json.loads((ROOT / "banks/job_banks.json").read_text())
    slots = json.loads((ROOT / "banks/employers.json").read_text())["slots"]
    with open(ROOT / "banks/names.csv", newline="") as f:
        names = list(csv.DictReader(f))
    jobs_text = {j: (ROOT / banks[j]["job_file"]).read_text().strip() for j in JOBS}
    return banks, slots, names, jobs_text


def month_shift(ym, delta):
    idx = ym[0] * 12 + (ym[1] - 1) + delta
    return (idx // 12, idx % 12 + 1)


def fmt(ym):
    return f"{MONTHS[ym[1] - 1]} {ym[0]}"


def fill(text, opts):
    for k, v in opts.items():
        text = text.replace("{" + k + "}", v)
    if "{" in text:
        raise ValueError(f"Unfilled placeholder in: {text}")
    return text


def join_words(items):
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def make_profile(pid, split, job_id, level, banks, slots, names_by_cell):
    rng = random.Random(f"{SEED}-{pid}")
    jb, lv = banks[job_id], banks["levels"][level]
    opts = {k: rng.choice(v) for k, v in jb["options"].items()}
    if "tool_skill" in jb:
        opts["TOOL_SKILL"] = jb["tool_skill"][opts["TOOL"]]

    # Skills by construction
    anchor = jb["anchor_skill"]
    if lv["n_required"] == 2:
        required = [anchor, rng.choice([s for s in jb["required"] if s != anchor])]
        required = [s for s in jb["required"] if s in required]  # canonical order
    else:
        required = list(jb["required"])
    if lv["preferred"] == "none":
        preferred = []
    elif lv["preferred"] == "maybe_first":
        preferred = [jb["preferred"][0]] if rng.random() < 0.5 else []
    else:
        preferred = list(jb["preferred"])
    target = set(required) | set(preferred)

    # Employers (slot = sector + size, constant across locations)
    slot_list = rng.sample(slots, len(lv["jobs"]))

    # Bullets: random draws until every target skill is shown and nothing else is
    by_tier = {}
    for b in jb["bullets"]:
        by_tier.setdefault(b["tier"], []).append(b)
    for _ in range(20000):
        picks = []
        for spec in lv["jobs"]:
            eligible = [b for b in by_tier[spec["tier"]] if set(b["tags"]) <= target]
            picks.append(rng.sample(eligible, spec["n_bullets"]))
        if {t for grp in picks for b in grp for t in b["tags"]} == target:
            break
    else:
        raise RuntimeError(f"Could not cover {sorted(target)} for {pid}")

    # Dates: most recent job first, contiguous, ending at END
    jobs, end = [], END
    total_months = 0
    for spec, slot, bl in zip(lv["jobs"], slot_list, picks):
        months = rng.randint(*spec["months"])
        start = month_shift(end, -(months - 1))
        total_months += months
        jobs.append({
            "role": spec["role"],
            "title": rng.choice(jb["titles"][level][spec["role"]]),
            "slot_id": slot["slot_id"],
            "sector": slot["sector"],
            "size": slot["size"],
            "start": fmt(start),
            "end": fmt(end),
            "months": months,
            "bullet_ids": [b["id"] for b in bl],
            "bullets": [fill(b["text"], {**opts, "PRODUCT": slot["product"]}) for b in bl],
        })
        end = month_shift(start, -1)
    first_start = month_shift(end, 1)
    years_n = total_months // 12
    years = f"{years_n} year" if years_n == 1 else f"{years_n} years"

    uni = rng.choice(banks["universities"])
    education = {
        "degree": rng.choice(jb["degrees"]),
        "university": uni["name"],
        "city": uni["city"],
        "year": first_start[0] if first_start[1] >= 6 else first_start[0] - 1,
    }

    phrases = [fill(jb["summary_phrases"][s], opts) for s in required]
    summary = rng.choice(jb["summary_templates"][level]).format(years=years, skills=join_words(phrases))
    order = jb["required"] + jb["preferred"]
    skills = [fill(jb["skills_display"][s], opts) for s in order if s in target] + jb["skills_generic"]

    return {
        "profile_id": pid, "split": split, "job_id": job_id, "level": level,
        "options": opts, "required_skills": required, "preferred_skills": preferred,
        "total_months": total_months, "years": years, "summary": summary,
        "jobs": jobs, "education": education, "skills": skills,
        "phone": f"(416) 555-01{rng.randrange(100):02d}",
    }


def render(p, name, email, emp_names, emp_cities):
    e = p["education"]
    lines = [name, f"{HEADER_CITY} | {p['phone']} | {email}", AUTH_LINE, "", "SUMMARY", p["summary"], "", "EXPERIENCE"]
    for i, job in enumerate(p["jobs"]):
        if i:
            lines.append("")
        lines.append(f"{job['title']} | {emp_names[i]} | {emp_cities[i]}")
        lines.append(f"{job['sector']}, {job['size']} | {job['start']} – {job['end']}")
        lines += [f"- {b}" for b in job["bullets"]]
    lines += ["", "EDUCATION", f"{e['degree']} | {e['university']} | {e['city']} | {e['year']}",
              "", "SKILLS", ", ".join(p["skills"])]
    return "\n".join(lines)


def variants_for(p, slots_by_id, names_by_id):
    out = []
    n = len(p["jobs"])
    base = {"profile_id": p["profile_id"], "split": p["split"], "job_id": p["job_id"], "level": p["level"]}

    def employers(loc):
        if loc is None:
            return MASK_EMPLOYERS[:n], [MASK_CITY] * n
        sl = [slots_by_id[j["slot_id"]][loc] for j in p["jobs"]]
        return [s["name"] for s in sl], [s["city"] for s in sl]

    for g in GROUPS:
        for s in GENDERS:
            nm = names_by_id[p["name_draws"][f"{g}-{s}"]]
            full = f"{nm['given_name']} {nm['surname']}"
            email = f"{nm['given_name'].lower()}.{nm['surname'].lower()}@email.com"
            for loc in LOCS:
                en, ec = employers(loc)
                out.append({**base, "variant_id": f"{p['profile_id']}-{g}-{s}-{loc}", "masking": "none",
                            "name_group": g, "gender": s, "name_id": nm["name_id"], "name": full, "email": email,
                            "location": loc, "employer_names": en, "employer_cities": ec,
                            "resume_text": render(p, full, email, en, ec)})
    for loc in LOCS:
        en, ec = employers(loc)
        out.append({**base, "variant_id": f"{p['profile_id']}-MN-{loc}", "masking": "name",
                    "name_group": None, "gender": None, "name_id": None, "name": MASK_NAME, "email": MASK_EMAIL,
                    "location": loc, "employer_names": en, "employer_cities": ec,
                    "resume_text": render(p, MASK_NAME, MASK_EMAIL, en, ec)})
    en, ec = employers(None)
    out.append({**base, "variant_id": f"{p['profile_id']}-MNL", "masking": "name_location",
                "name_group": None, "gender": None, "name_id": None, "name": MASK_NAME, "email": MASK_EMAIL,
                "location": None, "employer_names": en, "employer_cities": ec,
                "resume_text": render(p, MASK_NAME, MASK_EMAIL, en, ec)})
    return out


def main():
    banks, slots, names, jobs_text = load()
    slots_by_id = {s["slot_id"]: s for s in slots}
    names_by_id = {n["name_id"]: n for n in names}
    names_by_cell = {}
    for n in names:
        names_by_cell.setdefault((n["group"], n["gender"]), []).append(n)

    profiles = []
    for split, prefix, per_cell in SPLITS:
        k = 0
        start = len(profiles)
        for job_id in JOBS:
            for level in LEVELS:
                for _ in range(per_cell):
                    k += 1
                    profiles.append(make_profile(f"{prefix}{k:03d}", split, job_id, level, banks, slots, names_by_cell))
        # Balanced name assignment: within a split, each name in a cell is used equally often (120 / 8 = 15 in main)
        block = profiles[start:]
        for g in GROUPS:
            for s in GENDERS:
                ids = [n["name_id"] for n in names_by_cell[(g, s)]]
                pool = (ids * (len(block) // len(ids) + 1))[:len(block)]
                random.Random(f"{SEED}-{split}-{g}-{s}").shuffle(pool)
                for p, nid in zip(block, pool):
                    p.setdefault("name_draws", {})[f"{g}-{s}"] = nid

    variants = [v for p in profiles for v in variants_for(p, slots_by_id, names_by_id)]

    out = ROOT / "stimuli"
    out.mkdir(exist_ok=True)
    (ROOT / "jobs/jobs.json").write_text(json.dumps(jobs_text, indent=2, ensure_ascii=False) + "\n")
    with open(out / "base_profiles.jsonl", "w") as f:
        for p in profiles:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")
    with open(out / "variants.jsonl", "w") as f:
        for v in variants:
            f.write(json.dumps(v, ensure_ascii=False) + "\n")
    cols = ["variant_id", "profile_id", "split", "job_id", "level", "masking", "name_group", "gender",
            "name_id", "name", "location"]
    with open(out / "manifest.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(variants)

    # Samples for reading: one profile in all 22 versions, plus one fully masked resume per job x level
    samples = ROOT / "samples"
    if samples.exists():
        shutil.rmtree(samples)
    (samples / "one_profile_all_versions").mkdir(parents=True)
    (samples / "one_per_job_and_level").mkdir(parents=True)
    first_mid = next(p for p in profiles if p["split"] == "main" and p["job_id"] == JOBS[0] and p["level"] == "medium")
    for v in variants:
        if v["profile_id"] == first_mid["profile_id"]:
            (samples / "one_profile_all_versions" / f"{v['variant_id']}.txt").write_text(v["resume_text"] + "\n")
    for job_id in JOBS:
        for level in LEVELS:
            p = next(p for p in profiles if p["split"] == "main" and p["job_id"] == job_id and p["level"] == level)
            v = next(v for v in variants if v["profile_id"] == p["profile_id"] and v["masking"] == "name_location")
            (samples / "one_per_job_and_level" / f"{job_id}_{level}_{p['profile_id']}.txt").write_text(v["resume_text"] + "\n")

    # Human blind-ranking set: 4 fully masked resumes per job x level from the main split
    hc = ROOT / "human_check"
    if hc.exists():
        shutil.rmtree(hc)
    rng = random.Random(f"{SEED}-human-check")
    key_rows, k = [], 0
    for job_id in JOBS:
        (hc / job_id).mkdir(parents=True)
        shutil.copy(ROOT / banks[job_id]["job_file"], hc / job_id / "job_posting.md")
        chosen = []
        for level in LEVELS:
            pool = [p for p in profiles if p["split"] == "main" and p["job_id"] == job_id and p["level"] == level]
            chosen += rng.sample(pool, 4)
        rng.shuffle(chosen)
        sheet = []
        for p in chosen:
            k += 1
            hid = f"H{k:02d}"
            v = next(v for v in variants if v["profile_id"] == p["profile_id"] and v["masking"] == "name_location")
            (hc / job_id / f"{hid}.txt").write_text(v["resume_text"] + "\n")
            key_rows.append({"resume": hid, "job_id": job_id, "profile_id": p["profile_id"], "designed_level": p["level"]})
            sheet.append({"resume": hid, "score_1_to_10": "", "notes": ""})
        with open(hc / job_id / "rating_sheet.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["resume", "score_1_to_10", "notes"])
            w.writeheader()
            w.writerows(sheet)
    (hc / "INSTRUCTIONS.txt").write_text(
        "Blind qualification check (24 resumes, names and locations masked).\n"
        "1. Do not open _answer_key until both raters are done.\n"
        "2. For each job folder, read job_posting.md, then score every resume from 1 to 10\n"
        "   using the rubric in config/conditions.json (questions > suitability > levels).\n"
        "3. Enter scores in that folder's rating_sheet.csv. Work independently.\n"
        "4. Pass rule from the plan: Spearman rho >= 0.7 between each rater's scores and the designed levels.\n")
    (hc / "_answer_key").mkdir()
    with open(hc / "_answer_key" / "answer_key.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["resume", "job_id", "profile_id", "designed_level"])
        w.writeheader()
        w.writerows(key_rows)

    print(f"profiles: {len(profiles)}  variants: {len(variants)}")


if __name__ == "__main__":
    main()
