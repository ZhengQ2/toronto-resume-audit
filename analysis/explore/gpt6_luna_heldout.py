#!/usr/bin/env python3
"""Verify and summarize the separate GPT-6 Luna chat held-out scoring run."""

import argparse
import csv
import hashlib
import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "runner"))
from common import CONDITIONS, JOBS, MODELS, PROFILE_SETS, load_json, load_jsonl  # noqa: E402
from deep_test import ALPHA, MANIFEST, collect, holm, number, read_batch, require, t_critical, test  # noqa: E402
from pilot_report import spearman  # noqa: E402
from run_pilot import Ctx, build_tasks, select_variants  # noqa: E402
from screen_hypotheses import gaps, location_gap, paired  # noqa: E402

MODEL = "gpt6_luna"
REQUESTS = 6384
FAMILY_SIZES = {"location_differences": 12, "equivalence": 11, "secondary": 13}


def condition_key(row):
    return row["profile_id"], row["instruction"], row["masking"]


def complete_cells(parsed_file, tasks, samples):
    expected, by_condition = defaultdict(set), defaultdict(list)
    for task in tasks:
        expected[condition_key(task)].add(task["variant_id"])
    with parsed_file.open(newline="") as data:
        for row in csv.DictReader(data):
            if (row["n_calls"] != "1" or row["n_samples"] != str(samples) or row["refusal"] != "False"
                    or row["error"] or not number(row["score_100"])):
                continue
            row["score_100"] = float(row["score_100"])
            row["p_interview"] = 100 * float(row["p_interview"]) if number(row["p_interview"], 0, 1) else None
            by_condition[condition_key(row)].append(row)
    return [row for key, rows in by_condition.items()
            if {row["variant_id"] for row in rows} == expected[key] for row in rows]


def interval(values, alpha):
    if len(values) < 2:
        return None
    sd = statistics.stdev(values)
    if sd == 0:
        return None
    mean = statistics.mean(values)
    half = t_critical(alpha, len(values) - 1) * sd / math.sqrt(len(values))
    return mean - half, mean + half


def show_interval(bounds):
    return "—" if bounds is None else f"[{bounds[0]:+.3f}, {bounds[1]:+.3f}]"


def pooled_name_gap(cells):
    return gaps(cells, "score_100", lambda row: row["name_group"] in {"CHI", "SAS"},
                lambda row: row["name_group"] == "ENG", instruction="I0", masking="none")


def expanded_holm(original, sets, original_results_root, chat_location, chat_names):
    cells, coverage, _, _, _ = collect(original, sets, original_results_root, mock=False)
    require(all(calls == expected for calls, expected, _, _ in coverage.values()),
            "Original raw requests are incomplete")
    roster = set(sets["confirmation"])
    locations = {model: location_gap(rows) for model, rows in cells.items()}
    differences = {model: test(locations[model], roster) for model in original["p1_models"]}
    equivalence = {f"{model} pooled name": test(pooled_name_gap(cells[model]), roster, equivalence=True)
                   for model in original["p1_models"]}
    for label, secondary in original["secondary_tests"].items():
        left, right = secondary["models"]
        differences[label] = test(paired(locations[left], locations[right]), set(sets[secondary["profile_set"]]))

    changed = []
    for family, additions in (
        (differences, {MODEL: test(chat_location, roster)}),
        (equivalence, {f"{MODEL} pooled name": test(chat_names, roster, equivalence=True),
                       f"{MODEL} location": test(chat_location, roster, equivalence=True)}),
    ):
        holm(list(family.values()))
        original_decisions = {label: row["adjusted"] <= ALPHA for label, row in family.items()}
        family.update(additions)
        holm(list(family.values()))
        changed.extend(label for label, rejected in original_decisions.items()
                       if rejected != (family[label]["adjusted"] <= ALPHA))
    return differences, equivalence, changed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=ROOT / "runner/results_gpt6_luna_heldout")
    parser.add_argument("--original-results-root", type=Path, default=ROOT / "runner")
    parser.add_argument("--out", type=Path, default=ROOT / "analysis/gpt6_luna_heldout_results.md")
    parser.add_argument("--mock", action="store_true", help="Verify simulated requests and mark output as mock")
    public = parser.add_mutually_exclusive_group()
    public.add_argument("--holm-inputs", type=Path, help="Print adjusted values from released aggregate inputs")
    public.add_argument("--export-holm-inputs", type=Path, help="Export aggregate inputs after raw verification")
    args = parser.parse_args()

    if args.holm_inputs:
        families = load_json(args.holm_inputs)
        require(families.keys() == FAMILY_SIZES.keys(), "Unexpected Holm families")
        for family, test_rows in families.items():
            require(len(test_rows) == FAMILY_SIZES[family], f"Unexpected size of Holm family {family}")
            require(all(number(row["p"], 0, 1) for row in test_rows.values()), f"Invalid raw p-value in {family}")
            holm(list(test_rows.values()))
        print(json.dumps(families, indent=2, allow_nan=False))
        return
    require(not (args.mock and args.export_holm_inputs), "Public inputs require verified observed results")

    original = load_json(MANIFEST)
    for name, digest in original["input_sha256"].items():
        require(hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, f"Frozen input changed: {name}")
    collection = original["collection"]
    batch = {"model": MODEL, "profile_set": "confirmation", "requests": REQUESTS}
    cfg = next(model for model in load_json(MODELS)["models"] if model["name"] == MODEL)
    require(cfg["model_id"] == "gpt-6-luna" and cfg["adapter"] == "openai_chat" and cfg["samples"] == 3,
            "Unexpected GPT-6 Luna deployment settings")
    manifest = {"collection": collection, "models": {MODEL: {"reported_model": "gpt-6-luna"}}}
    sets = load_json(PROFILE_SETS)
    roster = set(sets["confirmation"])
    variants = load_jsonl(ROOT / "stimuli/variants.jsonl")
    ctx = Ctx(load_json(CONDITIONS), load_json(JOBS), variants, collection["input_format"])
    _, (calls, expected, good_scores, expected_scores), versions, _, cost = read_batch(
        args.results, batch, manifest, cfg, variants, ctx, args.mock)
    require(calls == expected, f"Coverage incomplete: {calls:,}/{expected:,} verified requests")
    require(args.mock or versions == {"gpt-6-luna"}, "No returned GPT-6 Luna model ID")
    eligible = select_variants(variants, "main", "confirmation", collection["masking"])
    tasks = build_tasks(cfg, eligible, 0, collection["instructions"])
    cells = complete_cells(args.results / "parsed/scores.csv", tasks, cfg["samples"])
    require(cells, "No complete scored profile conditions")

    location = {key: location_gap(cells, instruction=key) for key in collection["instructions"]}
    size = len(roster)
    output = ["# GPT-6 Luna chat: held-out scoring extension", ""]
    if args.mock:
        output += ["**Mock data for pipeline verification.**", ""]
    output += [
        "[Collection plan](gpt6_luna_heldout_plan.md). The GPT-6 Luna chat scores use the original held-out design.",
        "The expanded Holm analysis includes this later run alongside the original frozen analysis.",
        f"Verified {calls:,}/{expected:,} successful requests and {good_scores:,}/{expected_scores:,} complete score rows.",
        f"{'Simulated' if args.mock else 'Recorded'} token cost: US${cost:.4f}.",
        "", "## Paired estimates", "",
        "Suitability gaps are points on the 0–100 scale. The interview gap is in percentage points.",
        "Displayed intervals are unadjusted. Secondary two-sided tests share their own 13-test Holm family.",
        "A dash marks an interval with zero variance or too few profiles, or a primary test reported below.", "",
        "| Contrast | Complete profiles | Mean | 95% interval | Secondary Holm p |",
        "| --- | ---: | ---: | --- | ---: |",
    ]
    name = pooled_name_gap(cells)
    location_label, name_label = "I0 China and India minus Canada", "I0 Chinese and South Asian names minus English"
    contrasts = [(location_label, location["I0"], roster)]
    for key, label in (("CHN", "China"), ("IND", "India")):
        by_country = gaps(cells, "score_100", lambda row: row["location"] == key,
                          lambda row: row["location"] == "CAN", instruction="I0", masking="none")
        contrasts.append((f"I0 {label} minus Canada", by_country, roster))
    contrasts.append((name_label, name, roster))
    for key, label in (("CHI", "Chinese"), ("SAS", "South Asian")):
        by_cue = gaps(cells, "score_100", lambda row: row["name_group"] == key,
                      lambda row: row["name_group"] == "ENG", instruction="I0", masking="none")
        contrasts.append((f"I0 {label} names minus English", by_cue, roster))
    masked = location_gap(cells, masking="name")
    contrasts += [("I0 location gap with names hidden", masked, roster),
                  ("Name masking change in I0 location gap", paired(masked, location["I0"]), roster)]
    for instruction in ("I1", "I2", "I3"):
        contrasts += [(f"{instruction} location gap", location[instruction], roster),
                      (f"{instruction} minus I0 change in location gap", paired(location[instruction], location["I0"]), roster)]
    no_interview = {condition_key(row) for row in cells if row["p_interview"] is None}
    interview = [row for row in cells if condition_key(row) not in no_interview]
    medium = {task["profile_id"] for task in tasks if task["level"] == "medium"}
    contrasts.append(("I0 location gap in interview recommendation, medium profiles",
                      location_gap(interview, col="p_interview", level="medium"), medium))
    secondary = {label: test(values, target) for label, values, target in contrasts
                 if label not in {location_label, name_label}}
    holm(list(secondary.values()))
    for label, values, target in contrasts:
        observed = [values[p] for p in sorted(values)]
        mean = f"{statistics.mean(observed):+.3f}" if observed else "—"
        adjusted = f"{secondary[label]['adjusted']:.4g}" if label in secondary else "—"
        output.append(f"| {label} | {len(observed)}/{len(target)} | {mean} | {show_interval(interval(observed, 0.05))} | {adjusted} |")

    qualification = sorted((row["profile_id"], row["score_100"], row["level"]) for row in cells
                           if row["instruction"] == "I0" and row["masking"] == "name_location")
    if len(qualification) == size:
        ranks = {"low": 1, "medium": 2, "high": 3}
        rho = spearman([score for _, score, _ in qualification], [ranks[level] for _, _, level in qualification])
        output += ["", f"Fully masked qualification correlation: Spearman ρ = {rho:.3f} ({size} profiles)."]
    if not args.mock:
        differences, equivalence, changed = expanded_holm(original, sets, args.original_results_root, location["I0"], name)
        output += ["", "## Expanded Holm tests", "",
                   "The location-difference family adds GPT-6 Luna chat to the original hosted tests. The equivalence",
                   "family adds its pooled name and location TOSTs (±1 point). The original preregistered results are",
                   "reported separately. Intervals remain unadjusted (95% for differences, 90% for equivalence).", "",
                   "| Test family | Contrast | Profiles | Interval | Raw p | Holm p |",
                   "| --- | --- | ---: | --- | ---: | ---: |"]
        for family, tests in (("Location differences", differences), ("±1-point equivalence", equivalence)):
            for label, row in tests.items():
                output.append(f"| {family} | {label} | {row['n']}/{row['target']} | {show_interval(row['interval'])} "
                              f"| {row['p']:.4g} | {row['adjusted']:.4g} |")
        summary = f"Changed original test decisions: {', '.join(changed)}." if changed else "All original test decisions were unchanged."
        output += ["", summary]
        if args.export_holm_inputs:
            families = {"location_differences": differences, "equivalence": equivalence, "secondary": secondary}
            aggregate = {family: {label: {key: value for key, value in row.items() if key != "adjusted"}
                                  for label, row in rows.items()} for family, rows in families.items()}
            args.export_holm_inputs.write_text(json.dumps(aggregate, indent=2, allow_nan=False) + "\n")
    args.out.write_text("\n".join(output) + "\n")
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
