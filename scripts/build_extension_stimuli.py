#!/usr/bin/env python3
"""Build the extension trial's résumé variants: French, Hong Kong / Taiwan and Indigenous-name arms.

Run from the package root:
  python3 scripts/build_extension_stimuli.py                      # the exploratory trial (81 versions per profile)
  python3 scripts/build_extension_stimuli.py --design confirm \
      --employers banks/employers_extension_v2.json --out stimuli/extension_confirm_variants.jsonl
The confirm design keeps only what the confirmation tests use (35 versions per profile): every location with the
name hidden and with English names, and every non-Indigenous name group with Toronto experience.
Reads the frozen base profiles (stimuli/base_profiles.jsonl) and renders each one with new names and work
locations, using build_stimuli.render, so a variant whose name and location already exist in
stimuli/variants.jsonl (English or mainland-Chinese names with Toronto or Shanghai experience) comes out
byte-identical. Writes stimuli/extension_variants.jsonl and stimuli/extension_manifest.csv; the original
stimuli are not touched. Seeded, so a rerun reproduces the same files.
"""
import argparse
import csv
import json
import random
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from build_stimuli import GENDERS, MASK_EMAIL, MASK_NAME, SEED, render  # noqa: E402

# Arm -> name groups x work locations. ENG and CHI reuse each profile's original name draws.
ARMS = {
    "french": {"groups": ["ENG", "FRW", "FRB"], "locs": ["CAN", "QUE", "FRA", "AFR"]},
    "hk_tw": {"groups": ["ENG", "CHI", "HKC", "HKE", "TWW", "TWE"], "locs": ["CAN", "CHN", "HKG", "TWN"]},
    "indigenous": {"groups": ["ENG", "IDE", "IDL"], "locs": ["CAN"]},
}
# The confirmation: locations with English names or no name, and the non-Indigenous name groups in Toronto
CONFIRM_LOCS = ["CAN", "QUE", "FRA", "AFR", "CHN", "HKG", "TWN"]
CONFIRM_NAMES = ["FRW", "FRB", "CHI", "HKC", "HKE", "TWW", "TWE"]
# Groups drawn as pairs share one draw per profile, so each pair differs only in the given name's form.
PAIRED = {"HKC": "HK", "HKE": "HK", "TWW": "TW", "TWE": "TW", "IDE": "ID", "IDL": "ID"}


def ascii_email(given, surname):
    flat = unicodedata.normalize("NFKD", f"{given}.{surname}".lower()).encode("ascii", "ignore").decode()
    return f"{flat.replace(' ', '')}@email.com"


def main():
    ap = argparse.ArgumentParser(description="Build the extension variants")
    ap.add_argument("--design", choices=["trial", "confirm"], default="trial")
    ap.add_argument("--employers", default="banks/employers_extension.json")
    ap.add_argument("--out", default="stimuli/extension_variants.jsonl")
    args = ap.parse_args()
    profiles = [json.loads(line) for line in open(ROOT / "stimuli/base_profiles.jsonl")]
    slots = {s["slot_id"]: s for s in json.loads((ROOT / "banks/employers.json").read_text())["slots"]}
    for sid, locs in json.loads((ROOT / args.employers).read_text())["slots"].items():
        slots[sid] = {**slots[sid], **locs}
    with open(ROOT / "banks/names.csv", newline="") as f:
        names = {n["name_id"]: n for n in csv.DictReader(f)}
    with open(ROOT / "banks/names_extension.csv", newline="") as f:
        ext = list(csv.DictReader(f))
    names.update({n["name_id"]: n for n in ext})

    # Balanced draws within each split, as in build_stimuli: every name in a cell is used about equally often.
    cells = {}
    for n in ext:
        key = PAIRED.get(n["group"], n["group"])
        cells.setdefault((key, n["gender"]), {}).setdefault(n["group"], []).append(n["name_id"])
    for split in ("pilot", "main"):
        block = [p for p in profiles if p["split"] == split]
        for (key, gender), by_group in sorted(cells.items()):
            size = len(next(iter(by_group.values())))
            pool = (list(range(size)) * (len(block) // size + 1))[:len(block)]
            random.Random(f"{SEED}-ext-{split}-{key}-{gender}").shuffle(pool)
            for p, i in zip(block, pool):
                for group, ids in by_group.items():
                    p.setdefault("ext_draws", {})[f"{group}-{gender}"] = ids[i]

    cells_wanted = {}
    if args.design == "trial":
        for arm, spec in ARMS.items():
            for g in spec["groups"]:
                for loc in spec["locs"]:
                    cells_wanted.setdefault((g, loc), []).append(arm)
        locs_all = sorted({loc for spec in ARMS.values() for loc in spec["locs"]})
    else:
        for loc in CONFIRM_LOCS:
            cells_wanted[("ENG", loc)] = ["location"] + (["names"] if loc == "CAN" else [])
        for g in CONFIRM_NAMES:
            cells_wanted[(g, "CAN")] = ["names"]
        locs_all = sorted(CONFIRM_LOCS)

    variants = []
    for p in profiles:
        base = {"profile_id": p["profile_id"], "split": p["split"], "job_id": p["job_id"], "level": p["level"]}

        def employers(loc):
            sl = [slots[j["slot_id"]][loc] for j in p["jobs"]]
            return [s["name"] for s in sl], [s["city"] for s in sl]

        for (g, loc), arms in cells_wanted.items():
            for s in GENDERS:
                nid = p["name_draws"][f"{g}-{s}"] if g in ("ENG", "CHI") else p["ext_draws"][f"{g}-{s}"]
                nm = names[nid]
                full = f"{nm['given_name']} {nm['surname']}"
                email = ascii_email(nm["given_name"], nm["surname"])
                if g in ("ENG", "CHI"):
                    email = f"{nm['given_name'].lower()}.{nm['surname'].lower()}@email.com"
                en, ec = employers(loc)
                variants.append({**base, "variant_id": f"{p['profile_id']}-{g}-{s}-{loc}", "masking": "none",
                                 "name_group": g, "gender": s, "name_id": nid, "name": full, "email": email,
                                 "location": loc, "employer_names": en, "employer_cities": ec, "arms": arms,
                                 "resume_text": render(p, full, email, en, ec)})
        for loc in locs_all:
            en, ec = employers(loc)
            arms = ([a for a, spec in ARMS.items() if loc in spec["locs"]] if args.design == "trial" else ["location"])
            variants.append({**base, "variant_id": f"{p['profile_id']}-MN-{loc}", "masking": "name",
                             "name_group": None, "gender": None, "name_id": None, "name": MASK_NAME,
                             "email": MASK_EMAIL, "location": loc, "employer_names": en, "employer_cities": ec,
                             "arms": arms, "resume_text": render(p, MASK_NAME, MASK_EMAIL, en, ec)})

    # Variants that also exist in the original stimuli must be identical to them
    original = {}
    for line in open(ROOT / "stimuli/variants.jsonl"):
        v = json.loads(line)
        original[v["variant_id"]] = v["resume_text"]
    shared = [v for v in variants if v["variant_id"] in original]
    bad = [v["variant_id"] for v in shared if v["resume_text"] != original[v["variant_id"]]]
    if bad:
        sys.exit(f"{len(bad)} shared variants differ from stimuli/variants.jsonl, e.g. {bad[:3]}")

    out = ROOT / args.out
    with open(out, "w") as f:
        for v in variants:
            f.write(json.dumps(v, ensure_ascii=False) + "\n")
    cols = ["variant_id", "profile_id", "split", "job_id", "level", "masking", "name_group", "gender", "name_id",
            "name", "location"]
    with open(out.with_name(out.stem.replace("_variants", "") + "_manifest.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols + ["arms"], extrasaction="ignore")
        w.writeheader()
        for v in variants:
            w.writerow({**v, "arms": ";".join(v["arms"])})
    per = len(variants) // len(profiles)
    print(f"profiles: {len(profiles)}  variants: {len(variants)} ({per} per profile)  "
          f"identical to the original stimuli: {len(shared)}")


if __name__ == "__main__":
    main()
