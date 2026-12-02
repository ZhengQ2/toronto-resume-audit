#!/usr/bin/env python3
"""Analyze the Toronto name-cue suitability experiment from parsed scores."""

import argparse
import csv
import hashlib
import json
import statistics
import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "runner"))
from adapters import ADAPTERS  # noqa: E402
from common import CONDITIONS, JOBS, load_json, load_jsonl, request_hash  # noqa: E402
from deep_test import holm, interval_text, mean_text, number, require, test  # noqa: E402
from run_pilot import Ctx, build_tasks  # noqa: E402
from screen_hypotheses import paired  # noqa: E402

DESIGN = load_json(ROOT / "config" / "toronto_name_experiment.json")
GROUP_LABELS = DESIGN["groups"]
MODELS = DESIGN["models"]
GENDERS = DESIGN["genders"]
REFERENCE = DESIGN["reference"]
VARIANTS = ROOT / "stimuli" / "toronto_name_variants.jsonl"


def read_scores(path, roster, configs):
    rows = defaultdict(dict)
    totals = defaultdict(lambda: [0, 0])
    with path.open(newline="") as file:
        for row in csv.DictReader(file):
            model, profile, group, gender = (row[k] for k in ("model", "profile_id", "name_group", "gender"))
            config = configs[model]
            decision = config["kind"] == "decision"
            paraphrases = ("A", "B") if decision else ("A",)
            expected_samples = int(config.get("samples", 1))
            expected_calls = expected_samples if config.get("samples_mode") == "separate_calls" else 1
            repeat = int(row["repeat"])
            key = (profile, group, gender, repeat, row["paraphrase"])
            require(
                profile in roster and group in GROUP_LABELS and gender in GENDERS
                and row["variant_id"] == f"{profile}-{group}-{gender}-CAN"
                and (row["masking"], row["location"], row["instruction"]) == ("none", "CAN", "I0")
                and repeat in range(int(config.get("passes", 1))) and row["paraphrase"] in paraphrases
                and key not in rows[model],
                f"Unexpected or duplicate score row for {model}: {key}",
            )
            totals[model][0] += int(row["input_tokens"] or 0)
            totals[model][1] += int(row["output_tokens"] or 0)
            complete = (row["n_calls"] == str(expected_calls) and row["n_samples"] == str(expected_samples)
                        and not row["error"] and number(row["score_100"]))
            rows[model][key] = float(row["score_100"]) if complete else None
    return rows, totals


def group_means(rows, roster, cfg):
    cells = defaultdict(dict)
    paraphrases = ("A", "B") if cfg["kind"] == "decision" else ("A",)
    passes = range(int(cfg.get("passes", 1)))
    for profile in roster:
        for group in GROUP_LABELS:
            scores = [rows.get((profile, group, gender, repeat, para))
                      for gender in GENDERS for repeat in passes for para in paraphrases]
            if all(score is not None for score in scores):
                cells[group][profile] = statistics.mean(scores)
    return cells


def verify_raw(folder, configs):
    require(hashlib.sha256(VARIANTS.read_bytes()).hexdigest() == DESIGN["stimuli_sha256"], "Changed stimuli")
    manifest = load_json(ROOT / "config" / "confirmation_batches.json")["models"]
    variants = load_jsonl(VARIANTS)
    ctx = Ctx(load_json(CONDITIONS), load_json(JOBS), variants, "text")
    model_coverage = {}
    for model in MODELS:
        cfg = configs[model]
        tasks = {task["task_id"]: task for task in build_tasks(cfg, variants, 0, ["I0"])}
        raw_path = folder / "raw" / f"{model}.jsonl"
        records = load_jsonl(raw_path) if raw_path.exists() else []
        successes, versions = set(), set()
        failures = 0
        for row in records:
            task = tasks.get(row["task_id"])
            require(task is not None and row["model_id"] == cfg["model_id"]
                    and all(row.get(key) == value for key, value in task.items()),
                    f"Unexpected {model} raw record")
            if not row["ok"]:
                failures += 1
                continue
            require(row["task_id"] not in successes, f"Duplicate successful {model} request")
            successes.add(row["task_id"])
            _, _, body = ADAPTERS[cfg["adapter"]].build(cfg, task, ctx)
            require(row["request_hash"] == request_hash(body), f"Request hash mismatch: {row['task_id']}")
            received = row["response"].get("model") or row["response"].get("modelVersion")
            expected = manifest[model]["reported_model"]
            if received:
                require(expected is None or expected == received, f"Unexpected returned version for {model}: {received}")
                versions.add(received)
        require(len(versions) <= 1, f"Mixed versions for {model}")
        model_coverage[model] = {"successful": len(successes), "expected": len(tasks), "failures": failures,
                                 "reported_models": sorted(versions)}
    return model_coverage


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--results", type=Path, default=ROOT / "runner" / "results_toronto_names")
    ap.add_argument("--out", type=Path, default=ROOT / "analysis" / "toronto_name_experiment_results.md")
    ap.add_argument("--json", type=Path, help="also write numerical results to this JSON file")
    ap.add_argument("--verify-raw", action="store_true", help="verify request hashes and returned model IDs locally")
    args = ap.parse_args()
    roster = set(load_json(ROOT / "config" / "profile_sets.json")["screening"])
    require(len(roster) == 36, "Expected 36 screening profiles")
    run = load_json(args.results / "run_config.json")
    configs = {model["name"]: model for model in run["models"]}
    require(set(configs) == set(MODELS), "Missing or unexpected model in the run config")
    require(run["filters"] == {"instructions": ["I0"], "masking": ["none"], "profile_set": "screening"}
            and run["split"] == "main" and run["input_format"] == "text" and run["repeat_check"] == 0,
            "The run config differs from the planned conditions")
    rows, tokens = read_scores(args.results / "parsed" / "scores.csv", roster, configs)
    focal_groups = [group for group in GROUP_LABELS if group != REFERENCE]
    cost_by_model, results, gaps_by_model = {}, [], {}
    for model in MODELS:
        cfg = configs[model]
        means = group_means(rows[model], roster, cfg)
        cost_by_model[model] = (tokens[model][0] * cfg["price_input_per_m"]
                                + tokens[model][1] * cfg["price_output_per_m"]) / 1e6
        gaps_by_model[model] = {group: paired(means[group], means[REFERENCE]) for group in focal_groups}
        for group, gaps in gaps_by_model[model].items():
            results.append({"model": model, "group": group, "difference": test(gaps, roster),
                            "equivalence": test(gaps, roster, equivalence=True)})
    for family in ("difference", "equivalence"):
        holm([row[family] for row in results])
    counts = {family: sum(row[family]["adjusted"] < .05 for row in results)
              for family in ("difference", "equivalence")}
    model_comparisons = [
        {"group": group, "models": [left, right],
         "difference": test(paired(gaps_by_model[left][group], gaps_by_model[right][group]), roster)}
        for group in focal_groups for left, right in combinations(MODELS, 2)
    ]
    holm([row["difference"] for row in model_comparisons])
    model_differences = sum(row["difference"]["adjusted"] < .05 for row in model_comparisons)
    coverage = verify_raw(args.results, configs) if args.verify_raw else None
    heading = "# Exploratory Toronto name-cue experiment" if not run["mock"] else "# Mock Toronto name-cue experiment"
    lines = [heading, "", "All gaps are suitability score points on the 0–100 scale, relative to English names.",
             "Intervals are unadjusted 95% intervals. Holm adjustment uses separate 72-test families for",
             "differences and equivalence within ±1 point.", "",
             f"Holm p < 0.05: {counts['difference']}/72 differences and {counts['equivalence']}/72 equivalence tests.",
             f"Recorded token cost: USD {sum(cost_by_model.values()):.4f}.", "",
             "| Model | Cue | Profiles | Gap | 95% interval | Holm p (difference) | Holm p (equivalence) |",
             "| --- | --- | ---: | ---: | --- | ---: | ---: |"]
    for row in results:
        diff, equiv = row["difference"], row["equivalence"]
        lines.append(f"| {row['model']} | {GROUP_LABELS[row['group']]} | {diff['n']}/36 | {mean_text(diff['mean'])} | "
                     f"{interval_text(diff['interval'])} | {diff['adjusted']:.4g} | {equiv['adjusted']:.4g} |")
    lines.extend(["", "## Exploratory comparisons between deployments", "",
                  "Each test subtracts two deployments' gaps against English for the same group and profile.",
                  "Holm adjustment uses a separate family of all deployment pairs across the eight groups.",
                  f"Holm p < 0.05: {model_differences}/{len(model_comparisons)} direct comparisons.",
                  "The JSON output includes every pairwise estimate and interval."])
    args.out.write_text("\n".join(lines) + "\n")
    if args.json:
        args.json.write_text(json.dumps({"counts": counts, "results": results, "cost": cost_by_model,
                                        "coverage": coverage, "model_differences": model_differences,
                                        "model_comparisons": model_comparisons}, indent=2) + "\n")
    print(f"Wrote {args.out}. Holm counts: {counts}.")


if __name__ == "__main__":
    main()
