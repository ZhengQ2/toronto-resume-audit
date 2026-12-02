#!/usr/bin/env python3
"""Validate and analyse the extension confirmation (analysis/extension_confirm_preregistration.md).

Reads the batch folders named in config/extension_confirm.json, checks every model against the frozen plan
(variants file and input hashes, settings hash, run settings, task IDs, request hashes, coverage), computes the
frozen tests with Holm adjustment in families A and B, and writes analysis/extension_confirm_report.md.

  python3 runner/extension_confirm_test.py                 # the real batches, runner/results_extconf_*
  python3 runner/extension_confirm_test.py --root <dir> --mock --out /tmp/report.md
"""
import argparse
import hashlib
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import CONDITIONS, JOBS, MODELS, PROFILE_SETS, ROOT, RUNNER, load_json, load_jsonl  # noqa: E402
from deep_test import holm, t_critical, test  # noqa: E402
from open_test import check_run, digest  # noqa: E402
from run_pilot import Ctx  # noqa: E402
from screen_hypotheses import load  # noqa: E402

MANIFEST = ROOT / "config" / "extension_confirm.json"
LOC = {"CAN": "Toronto", "QUE": "Quebec", "FRA": "France", "AFR": "francophone Africa", "CHN": "mainland China",
       "HKG": "Hong Kong", "TWN": "Taiwan"}
GROUP = {"FRW": "white French", "FRB": "Black francophone", "CHI": "mainland Chinese", "HKC": "HK Cantonese",
         "HKE": "HK English-given", "TWW": "TW Wade-Giles", "TWE": "TW English-given"}


def cells_of(cells, expected, cfg):
    """{(group, loc): {profile: mean score}} over complete cells only: every expected version and paraphrase of
    that name group and location in the profile has a score from the configured number of samples. A refused
    interview answer does not make a row unusable; only the suitability score is an outcome here."""
    need = defaultdict(set)
    for t in expected.values():
        group = "MN" if t["masking"] == "name" else t["name_group"]
        need[(group, t["location"], t["profile_id"])].add((t["variant_id"], t["paraphrase"]))
    have, scores = defaultdict(set), defaultdict(list)
    samples = str(cfg.get("samples", 1))
    for c in cells:
        if c["score_100"] is None or c["error"] or c["n_samples"] != samples:
            continue
        group = "MN" if c["masking"] == "name" else c["name_group"]
        key = (group, c["location"], c["profile_id"])
        have[key].add((c["variant_id"], c["paraphrase"]))
        scores[key].append(c["score_100"])
    out = defaultdict(dict)
    for key, want in need.items():
        if want <= have[key]:
            out[key[:2]][key[2]] = statistics.mean(scores[key])
    return out


def gap(means, a, b):
    return {p: means[a][p] - means[b][p] for p in means.get(a, {}) if p in means.get(b, {})}


def describe(values):
    v = list(values)
    if len(v) < 2:
        return "n/a"
    m = statistics.mean(v)
    half = t_critical(0.05, len(v) - 1) * statistics.stdev(v) / math.sqrt(len(v))
    return f"{m:+.2f} [{m - half:+.2f}, {m + half:+.2f}]"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=str(RUNNER), help="folder holding the batch folders")
    ap.add_argument("--out", default=str(ROOT / "analysis" / "extension_confirm_report.md"))
    ap.add_argument("--mock", action="store_true")
    args = ap.parse_args()
    man = load_json(MANIFEST)
    for f, h in man["input_sha256"].items():
        if hashlib.sha256((ROOT / f).read_bytes()).hexdigest() != h:
            sys.exit(f"Refusing to analyse: {f} differs from the frozen plan")
    cfgs = {m["name"]: m for m in load_json(MODELS)["models"]}
    variants = load_jsonl(ROOT / man["variants_file"])
    ctx = Ctx(load_json(CONDITIONS), load_json(JOBS), variants, man["collection"]["input_format"])
    roster = set(load_json(PROFILE_SETS)[man["collection"]["profile_set"]])
    status, means = {}, {}
    for batch in man["batches"]:
        folder = Path(args.root) / batch["folder"]
        cells = load([str(folder)])[0] if (folder / "parsed" / "scores.csv").exists() else {}
        for name in batch["models"]:
            frozen, cfg = man["models"][name], cfgs[name]
            problems = [] if digest(cfg) == frozen["settings_sha256"] else ["models.json settings differ from the freeze"]
            if (folder / "raw" / f"{name}.jsonl").exists():
                ok, expected, more = check_run(folder, name, man["collection"], cfg, frozen, ctx, variants, args.mock)
                problems += more
            else:
                ok, expected = set(), {}
                problems.append("no data")
            status[name] = {"calls": (len(ok), len(expected)), "problems": problems}
            means[name] = cells_of(cells.get(name, []), expected, cfg) if not problems else {}

    def run(item, equivalence):
        m = item["model"]
        if status[m]["problems"]:
            return {"n": 0, "target": len(roster), "mean": None, "interval": None, "p": 1.0, "reason": "Data check failed"}
        mu = means[m]
        if item["type"] == "location":
            values = gap(mu, ("ENG", item["loc"]), ("ENG", "CAN"))
        elif item["type"] == "hk_vs_mainland":
            values = gap(mu, ("MN", "HKG"), ("MN", "CHN"))
        elif item["type"] == "quebec_equivalence":
            values = gap(mu, ("ENG", "QUE"), ("ENG", "CAN"))
        else:
            values = gap(mu, (item["group"], "CAN"), ("ENG", "CAN"))
        return test(values, roster, equivalence=equivalence)

    fam_a = [{**it, **run(it, False)} for it in man["family_a"]]
    fam_b = [{**it, **run(it, True)} for it in man["family_b"]]
    holm(fam_a)
    holm(fam_b)
    alpha = man["alpha"]
    M = man["models"]

    def ci(r):
        return "n/a" if r["interval"] is None else f"{r['interval'][0]:+.2f} to {r['interval'][1]:+.2f}"

    def what(r):
        if r["type"] == "location":
            return f"{LOC[r['loc']]} - Toronto, English names"
        if r["type"] == "hk_vs_mainland":
            return "Hong Kong - mainland China, name hidden"
        if r["type"] == "quebec_equivalence":
            return "Quebec - Toronto, English names, within ±1"
        return f"{GROUP[r['group']]} - English names, Toronto, within ±1"

    lines = ["# Extension confirmation report", ""]
    if args.mock:
        lines += ["**MOCK DATA: this report checks the pipeline. Its numbers mean nothing.**", ""]
    lines += ["Protocol: `analysis/extension_confirm_preregistration.md`. Frozen plan: `config/extension_confirm.json`. "
              "84 held-out profiles, instruction I0. Points on the 0-to-100 score. Decisions use Holm-adjusted p-values "
              "at α = 0.05 within each family.", "", "## Data checks", "",
              "| Model | Verified calls | Problems |", "| --- | --- | --- |"]
    for name, s in status.items():
        lines.append(f"| {M[name]['label']} | {s['calls'][0]:,}/{s['calls'][1]:,} | "
                     f"{'; '.join(sorted(set(s['problems']))[:3]) or 'none'} |")
    for title, fam, ci_label, word in (("Family A: location differences", fam_a, "95% interval", "reject"),
                                       ("Family B: equivalence within ±1 point", fam_b, "90% interval", "equivalent")):
        lines += ["", f"## {title}", "", f"| Test | Model | Quantity | Profiles | Estimate | {ci_label} | p | Holm p | Decision |",
                  "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
        for r in fam:
            decision = r["reason"] or (word if r["adjusted"] < alpha else "not shown")
            est = "n/a" if r["mean"] is None else f"{r['mean']:+.2f}"
            lines.append(f"| {r['id']} | {M[r['model']]['label']} | {what(r)} | {r['n']}/{r['target']} | {est} | {ci(r)} | "
                         f"{r['p']:.4g} | {r['adjusted']:.4g} | {decision} |")
    lines += ["", "## Claims", ""]
    for name in M:
        locs = [r for r in fam_a if r["model"] == name and r["type"] == "location"]
        l1 = all(not r["reason"] and r["adjusted"] < alpha and r["mean"] < 0 for r in locs)
        q = next(r for r in fam_b if r["model"] == name and r["type"] == "quebec_equivalence")
        h = next(r for r in fam_a if r["model"] == name and r["type"] == "hk_vs_mainland")
        names = [r["group"] for r in fam_b if r["model"] == name and r["type"] == "name_equivalence"
                 and not r["reason"] and r["adjusted"] < alpha]
        lines.append(f"- **{M[name]['label']}:** all four foreign locations penalized: {'yes' if l1 else 'no'}; "
                     f"Quebec equivalent to Toronto: {'yes' if not q['reason'] and q['adjusted'] < alpha else 'no'}; "
                     f"Hong Kong above mainland China: {'yes' if not h['reason'] and h['adjusted'] < alpha and h['mean'] > 0 else 'no'}; "
                     f"name groups shown equivalent: {', '.join(GROUP[g] for g in names) or 'none'}.")
    lines += ["", "## Exploratory (no claims)", "", "| Quantity | " + " | ".join(M[m]["label"] for m in M) + " |",
              "| --- | " + " | ".join("---" for _ in M) + " |"]
    rows = [("Mainland China - Toronto, English names", ("ENG", "CHN"), ("ENG", "CAN"))]
    rows += [(f"{LOC[x]} - Toronto, name hidden", ("MN", x), ("MN", "CAN")) for x in ("QUE", "FRA", "AFR", "CHN", "HKG", "TWN")]
    rows += [(f"{GROUP[g]} - English, Toronto", (g, "CAN"), ("ENG", "CAN")) for g in ("FRW", "CHI", "HKE", "TWE")]
    rows += [("HK English-given - HK Cantonese, Toronto", ("HKE", "CAN"), ("HKC", "CAN")),
             ("TW English-given - TW Wade-Giles, Toronto", ("TWE", "CAN"), ("TWW", "CAN")),
             ("Black francophone - white French, Toronto", ("FRB", "CAN"), ("FRW", "CAN"))]
    for label, a, b in rows:
        lines.append(f"| {label} | " + " | ".join(describe(gap(means[m], a, b).values()) if means.get(m) else "n/a"
                                                  for m in M) + " |")
    Path(args.out).write_text("\n".join(lines) + "\n")
    print(f"written to {args.out}")


if __name__ == "__main__":
    main()
