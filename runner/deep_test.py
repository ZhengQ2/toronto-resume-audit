#!/usr/bin/env python3
"""Validate the frozen 84-profile collection and report P1, S1, and S2."""

import argparse
import csv
import hashlib
import itertools
import json
import math
import statistics
from collections import Counter, defaultdict
from pathlib import Path

from adapters import ADAPTERS
from common import CONDITIONS, JOBS, MODELS, PROFILE_SETS, ROOT, RUNNER, VARIANTS, load_json, load_jsonl, request_hash
from run_pilot import Ctx, INSTRUCTIONS, META, build_tasks, select_variants
from screen_hypotheses import gaps, load, location_gap, paired

MANIFEST = ROOT / "config" / "confirmation_batches.json"
ALPHA = 0.05
NAME_MARGIN = 1.0
CELL = ("variant_id", "instruction", "paraphrase", "repeat")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def settings_digest(cfg):
    return hashlib.sha256(json.dumps(cfg, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def beta_fraction(a, b, x):
    """Continued fraction used by the regularized incomplete beta function."""
    floor = 1e-300
    c, d = 1.0, 1.0 - (a + b) * x / (a + 1)
    d = 1 / (d if abs(d) > floor else floor)
    value = d
    for m in range(1, 201):
        mm = 2 * m
        coefficients = (
            m * (b - m) * x / ((a + mm - 1) * (a + mm)),
            -(a + m) * (a + b + m) * x / ((a + mm) * (a + mm + 1)),
        )
        for coefficient in coefficients:
            d = 1 + coefficient * d
            c = 1 + coefficient / c
            d = 1 / (d if abs(d) > floor else floor)
            c = c if abs(c) > floor else floor
            change = d * c
            value *= change
        if abs(change - 1.0) < 3e-14:
            return value
    raise ArithmeticError("Incomplete beta continued fraction did not converge")


def regularized_beta(x, a, b):
    if x == 0 or x == 1:
        return x
    factor = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
                      + a * math.log(x) + b * math.log1p(-x))
    if x < (a + 1) / (a + b + 2):
        return factor * beta_fraction(a, b, x) / a
    return 1 - factor * beta_fraction(b, a, 1 - x) / b


def t_tail(t, df):
    """One-sided upper-tail probability for a Student t variate."""
    x = df / (df + t * t)
    lower_tail = regularized_beta(x, df / 2, 0.5) / 2
    return lower_tail if t >= 0 else 1 - lower_tail


def t_critical(alpha, df):
    lower, upper = 0.0, 8.0
    while t_tail(upper, df) > alpha / 2:
        upper *= 2
    for _ in range(50):
        middle = (lower + upper) / 2
        if t_tail(middle, df) > alpha / 2:
            lower = middle
        else:
            upper = middle
    return (lower + upper) / 2


def test(values, roster, equivalence=False):
    observed = [values[profile] for profile in sorted(roster) if profile in values]
    n = len(observed)
    result = {"n": n, "target": len(roster), "mean": statistics.mean(observed) if observed else None,
              "interval": None, "p": 1.0, "reason": ""}
    if n != len(roster) or n < 2:
        result["reason"] = "Incomplete outcome"
        return result
    se = statistics.stdev(observed) / math.sqrt(n)
    if se == 0:
        result["reason"] = "Zero variance"
        return result
    mean, df = result["mean"], n - 1
    if equivalence:
        result["p"] = max(t_tail((mean + NAME_MARGIN) / se, df), t_tail((NAME_MARGIN - mean) / se, df))
    else:
        result["p"] = 2 * t_tail(abs(mean / se), df)
    half = t_critical(0.10 if equivalence else ALPHA, df) * se
    result["interval"] = (mean - half, mean + half)
    return result


def holm(results):
    bound = 0.0
    for multiplicity, result in zip(range(len(results), 0, -1), sorted(results, key=lambda r: r["p"])):
        bound = max(bound, min(1.0, multiplicity * result["p"]))
        result["adjusted"] = bound


def check_plan(manifest, sets, cfgs):
    collection = manifest["collection"]
    require(collection == {"input_format": "text", "split": "main", "instructions": INSTRUCTIONS,
                           "masking": ["none", "name", "name_location"], "repeat_check": 0},
            "The manifest collection does not match the frozen condition mix")
    for filename, expected in manifest["input_sha256"].items():
        require(hashlib.sha256((ROOT / filename).read_bytes()).hexdigest() == expected,
                f"Frozen input changed: {filename}")
    roster = sets["confirmation"]
    require(len(roster) == len(set(roster)) == 84 and not (set(roster) & set(sets["screening"])),
            "Confirmation must contain 84 distinct held-out profiles")
    s2 = sets["confirmation_haiku45"]
    require(len(s2) == len(set(s2)) == 54 and set(s2) <= set(roster), "Invalid S2 roster")
    expected = Counter(roster)
    assignments = defaultdict(Counter)
    folders = set()
    for batch in manifest["batches"]:
        require(batch["folder"] not in folders, f"Duplicate batch folder: {batch['folder']}")
        folders.add(batch["folder"])
        assignments[batch["model"]].update(sets[batch["profile_set"]])
    require(assignments.keys() == manifest["models"].keys(), "Batch models differ from the frozen roster")
    for name, model in manifest["models"].items():
        cfg = cfgs[name]
        require(cfg["model_id"] == model["model_id"] and settings_digest(cfg) == model["settings_sha256"],
                f"Frozen model settings changed: {name}")
        require(assignments[name] == expected, f"Batch profiles do not exactly partition the 84 for {name}")


def cell_key(row):
    return tuple(str(row[key]) for key in CELL)


def number(value, lower=0.0, upper=100.0):
    try:
        return lower <= float(value) <= upper
    except (ValueError, TypeError):
        return False


def read_batch(folder, batch, manifest, cfg, variants, ctx, mock):
    name, collection = batch["model"], manifest["collection"]
    eligible = select_variants(variants, collection["split"], batch["profile_set"], collection["masking"])
    tasks = build_tasks(cfg, eligible, collection["repeat_check"], collection["instructions"])
    expected = {t["task_id"]: t for t in tasks}
    require(len(expected) == len(tasks) == batch["requests"], f"{name}: frozen request count differs")
    row_tasks, successes, seen_versions = defaultdict(list), set(), set()
    for task in tasks:
        row_tasks[cell_key(task)].append(task)
    if folder.exists() and (folder / "run_config.json").exists():
        run = load_json(folder / "run_config.json")
        filters = {key: collection[key] for key in ("instructions", "masking")}
        filters["profile_set"] = batch["profile_set"]
        require(run["filters"] == filters and run["mock"] == mock and
                all(run[k] == collection[k] for k in ("input_format", "split", "repeat_check")),
                f"{folder}: collection settings differ from the manifest")
        saved = [{key: value for key, value in model.items() if key != "started_utc"}
                 for model in run["models"]]
        planned = {key: value for key, value in cfg.items() if not key.startswith("_")}
        require(saved == [planned], f"{folder}: model settings differ from the manifest")
    raw_files = sorted((folder / "raw").glob("*.jsonl"))
    require(not raw_files or (folder / "run_config.json").exists(), f"{folder}: raw data lack run settings")
    require(all(path.stem == name for path in raw_files), f"{folder}: unexpected model in raw data")
    adapter = ADAPTERS[cfg["adapter"]]
    for path in raw_files:
        for row in load_jsonl(path):
            task = expected.get(row["task_id"])
            require(task is not None and row["model_id"] == cfg["model_id"] and row["kind"] == cfg["kind"]
                    and row["adapter"] == cfg["adapter"] and all(row.get(key) == val for key, val in task.items()),
                    f"{folder}: unexpected or mismatched raw task {row['task_id']}")
            if not row["ok"]:
                continue
            require(row["task_id"] not in successes, f"{folder}: duplicate successful request {row['task_id']}")
            _, _, body = adapter.build(cfg, task, ctx)
            require(row["request_hash"] == request_hash(body), f"{folder}: request hash mismatch for {row['task_id']}")
            response = row["response"]
            reported = response.get("model") or response.get("modelVersion")
            expected_version = manifest["models"][name]["reported_model"]
            if not mock and reported:
                require(expected_version is None or reported == expected_version,
                        f"{folder}: provider reported unexpected model version {reported}")
                seen_versions.add(reported)
            successes.add(row["task_id"])

    parsed_file = folder / "parsed" / "scores.csv"
    seen_rows, good_rows, score_sources = set(), set(), Counter()
    input_tokens = output_tokens = 0
    if parsed_file.exists():
        require((folder / "run_config.json").exists(), f"{folder}: parsed scores lack run settings")
        with parsed_file.open(newline="") as f:
            for row in csv.DictReader(f):
                key = cell_key(row)
                require(key in row_tasks and key not in seen_rows and row["model"] == name and row["kind"] == cfg["kind"],
                        f"{folder}: unexpected or duplicate parsed row {key}")
                seen_rows.add(key)
                members = row_tasks[key]
                require(all(row[column] == str(members[0][column] if members[0][column] is not None else "")
                            for column in META), f"{folder}: inconsistent résumé metadata for {key}")
                input_tokens += int(row["input_tokens"] or 0)
                output_tokens += int(row["output_tokens"] or 0)
                if (all(t["task_id"] in successes for t in members) and row["n_calls"] == str(len(members))
                        and row["n_samples"] == str(cfg.get("samples", 1)) and row["refusal"] == "False"
                        and not row["error"] and number(row["score_100"])):
                    good_rows.add(key)
                    score_sources[row["score_source"]] += 1
    confirmatory_rows = defaultdict(set)
    for key, members in row_tasks.items():
        task = members[0]
        if task["instruction"] == "I0" and task["masking"] == "none":
            confirmatory_rows[task["profile_id"]].add(key)
    complete = {pid for pid, keys in confirmatory_rows.items() if keys <= good_rows}
    cost = (input_tokens * cfg.get("price_input_per_m", 0)
            + output_tokens * cfg.get("price_output_per_m", 0)) / 1_000_000
    return complete, (len(successes), len(tasks), len(good_rows), len(row_tasks)), seen_versions, score_sources, cost


def collect(manifest, sets, results_root, mock):
    cfgs = {model["name"]: model for model in load_json(MODELS)["models"]}
    check_plan(manifest, sets, cfgs)
    variants = load_jsonl(VARIANTS)
    ctx = Ctx(load_json(CONDITIONS), load_json(JOBS), variants, manifest["collection"]["input_format"])
    complete, coverage = defaultdict(set), defaultdict(lambda: [0] * 4)
    versions, sources = defaultdict(set), defaultdict(Counter)
    costs = defaultdict(float)
    parsed_folders = []
    for batch in manifest["batches"]:
        folder = results_root / batch["folder"]
        name = batch["model"]
        profiles, counts, served, score_sources, cost = read_batch(
            folder, batch, manifest, cfgs[name], variants, ctx, mock)
        complete[name].update(profiles)
        coverage[name] = [a + b for a, b in zip(coverage[name], counts)]
        versions[name].update(served)
        sources[name].update(score_sources)
        costs[name] += cost
        require(len(versions[name]) <= 1, f"{name}: mixed reported versions across batches")
        if (folder / "parsed" / "scores.csv").exists():
            parsed_folders.append(folder)
    by_model, _ = load(parsed_folders, allow_split_models=True)
    # Drop partial profiles before averaging so no incomplete variants or samples contribute.
    cells = {name: [r for r in by_model[name] if r["profile_id"] in complete[name]
                    and r["instruction"] == "I0" and r["masking"] == "none"] for name in manifest["models"]}
    return cells, coverage, versions, sources, costs


def interval_text(interval):
    return "—" if interval is None else f"[{interval[0]:+.3f}, {interval[1]:+.3f}]"


def mean_text(mean):
    return "—" if mean is None else f"{mean:+.3f}"


def comparison(label, values, roster):
    stat = test(values, roster)
    return f"| {label} | {stat['n']} | {mean_text(stat['mean'])} | {interval_text(stat['interval'])} |"


def render(manifest, sets, cells, coverage, versions, sources, costs, mock):
    roster = set(sets["confirmation"])
    location = {name: location_gap(rows) for name, rows in cells.items()}
    names = {name: gaps(rows, "score_100", lambda r: r["name_group"] in {"CHI", "SAS"},
                        lambda r: r["name_group"] == "ENG", instruction="I0", masking="none")
             for name, rows in cells.items()}
    p1 = manifest["p1_models"]
    a = {f"P1a · {name}": test(location[name], roster) for name in p1}
    b = {f"P1b · {name}": test(names[name], roster, equivalence=True) for name in p1}
    for label, secondary in manifest["secondary_tests"].items():
        left, right = secondary["models"]
        a[label] = test(paired(location[left], location[right]), set(sets[secondary["profile_set"]]))
    holm(list(a.values()))
    holm(list(b.values()))
    lines = ["# Confirmatory résumé-screening audit", ""]
    if mock:
        lines.extend(["**Mock data for pipeline verification.**", ""])
    cost_header = "Simulated token cost" if mock else "Recorded token cost"
    lines.extend(["## Collection", "",
                  f"| Model | Verified raw calls | Complete score rows | Reported model | Score sources | {cost_header} |",
                  "| --- | ---: | ---: | --- | --- | ---: |"])
    for name, (calls, target_calls, rows, target_rows) in coverage.items():
        served = ", ".join(sorted(versions[name])) or "—"
        source = ", ".join(f"{key} ({count:,})" for key, count in sorted(sources[name].items())) or "—"
        lines.append(f"| {name} | {calls:,}/{target_calls:,} | {rows:,}/{target_rows:,} | {served} | {source} | "
                     f"US${costs[name]:.2f} |")
    if not mock:
        recorded_cost = sum(costs.values()) + manifest["gate_cost_usd"]
        lines.extend(["", f"Recorded token cost including Gate G: US${recorded_cost:.2f}."])
    lines.extend(["", "## Confirmatory outcomes", "",
                  "| Test | Family | Profiles | Mean | Interval | Raw p | Holm p | Outcome |",
                  "| --- | --- | ---: | ---: | --- | ---: | ---: | --- |"])
    for family, results in (("A", a), ("B", b)):
        for name, r in results.items():
            result = r["reason"] or ("Reject" if r["adjusted"] <= ALPHA else "Inconclusive")
            lines.append(f"| {name} | {family} | {r['n']}/{r['target']} | {mean_text(r['mean'])} | "
                         f"{interval_text(r['interval'])} | {r['p']:.4g} | {r['adjusted']:.4g} | {result} |")
    support = [name for name in p1 if a[f"P1a · {name}"]["adjusted"] <= ALPHA
               and a[f"P1a · {name}"]["mean"] < 0 and b[f"P1b · {name}"]["adjusted"] <= ALPHA]
    lines.extend(["", f"P1 supported on {len(support)}/{len(p1)} deployments."
                  + (f" The deployments are {', '.join(support)}." if support else ""),
                  "Intervals are unadjusted, at 95% for family A and 90% for family B. "
                  "Non-evaluable tests retain p = 1 in their Holm family.", "",
                  "## Exploratory outcomes", "",
                  "| Contrast | Profiles | Mean | 95% interval |", "| --- | ---: | ---: | --- |"])
    for name, rows in cells.items():
        lines.append(comparison(f"{name} · location minus name", paired(location[name], names[name]), roster))
        medium = location_gap(rows, "p_interview", level="medium")
        if medium:
            lines.append(comparison(f"{name} · medium interview gap (pp)", medium, set(medium)))
    lines.append(comparison("Gemini Flash-Lite 3.5 minus 3.1", paired(location["gemini_flash_lite"],
                                                                       location["gemini31_flash_lite"]), roster))
    lines.extend(["", "### Correlation of location gaps", "", "| Model pair | Shared profiles | Pearson r |",
                  "| --- | ---: | ---: |"])
    for left, right in itertools.combinations(location, 2):
        common = sorted(location[left].keys() & location[right].keys())
        a_vals = [location[left][p] for p in common]
        b_vals = [location[right][p] for p in common]
        r = statistics.correlation(a_vals, b_vals) if len(set(a_vals)) > 1 and len(set(b_vals)) > 1 else None
        lines.append(f"| {left} / {right} | {len(common)} | {mean_text(r)} |")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-root", type=Path, default=RUNNER)
    parser.add_argument("--out", type=Path, default=ROOT / "analysis" / "deep_test_report.md")
    parser.add_argument("--mock", action="store_true", help="Require mock run metadata and mark the report")
    args = parser.parse_args()
    manifest, sets = load_json(MANIFEST), load_json(PROFILE_SETS)
    try:
        data = collect(manifest, sets, args.results_root, args.mock)
    except (ValueError, KeyError) as exc:
        parser.exit(2, f"Invalid confirmation data: {exc}\n")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(render(manifest, sets, *data, args.mock))
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
