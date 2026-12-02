#!/usr/bin/env python3
"""Turn raw responses into one tidy table, results/parsed/scores.csv.

One row per model x résumé variant x instruction x paraphrase x repeat (pass). Samples sent as separate calls
(Gemini Flash-Lite, Claude) are averaged into one row; passes are not, so average them in the analysis.
For each request the latest successful response is used.

  python3 runner/parse_results.py                       # reads runner/results
  python3 runner/parse_results.py --results runner/results_mock
"""
import argparse
import csv
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from adapters import ADAPTERS  # noqa: E402
from common import MODELS, RUNNER, load_json, load_jsonl  # noqa: E402

META = ["model", "kind", "variant_id", "profile_id", "split", "job_id", "level", "masking", "name_group", "gender",
        "name_id", "location", "instruction", "paraphrase", "repeat"]
COLS = META + ["n_calls", "n_samples", "score_100", "p_interview", "confidence", "max_level_prob", "score_source",
               "sampled_levels", "input_tokens", "output_tokens", "refusal", "error"]


def mean_or_none(xs):
    xs = [x for x in xs if x is not None]
    return statistics.mean(xs) if xs else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default=str(RUNNER / "results"))
    args = ap.parse_args()
    res = Path(args.results)
    cfgs = {m["name"]: m for m in load_json(MODELS)["models"]}
    if (res / "run_config.json").exists():  # the settings each model was run with take precedence
        cfgs.update({m["name"]: m for m in load_json(res / "run_config.json").get("models", [])})

    rows = []
    for path in sorted((res / "raw").glob("*.jsonl")):
        latest = {}
        for rec in load_jsonl(path):
            prev = latest.get(rec["task_id"])
            if prev is None or rec.get("ok") or not prev.get("ok"):
                latest[rec["task_id"]] = rec
        groups = defaultdict(list)
        for rec in latest.values():
            groups[(rec["model"], rec["variant_id"], rec["instruction"], rec["paraphrase"], rec["repeat"])].append(rec)

        for recs in groups.values():
            first = recs[0]
            cfg = cfgs.get(first["model"], {})
            adapter = ADAPTERS[first["adapter"]]
            parsed, errors = [], []
            for r in recs:
                if not r.get("ok"):
                    errors.append(r.get("error") or f"HTTP {r.get('http_status')}")
                    continue
                try:
                    p = adapter.parse(cfg, r.get("response") or {})
                except Exception as e:
                    errors.append(f"parse {type(e).__name__}: {e}")
                    continue
                if p["score_100"] is None:
                    errors.append(p.get("parse_error") or ("refusal" if p.get("refusal") else "no score in response"))
                parsed.append(p)
            good = [p for p in parsed if p["score_100"] is not None]
            row = {k: first.get(k) for k in META}
            row["n_calls"] = len(recs)
            row["error"] = "; ".join(errors)[:500] or None
            row["refusal"] = any(p.get("refusal") for p in parsed)
            if good:
                row["n_samples"] = sum(p["n_samples"] for p in good)
                row["score_100"] = mean_or_none(p["score_100"] for p in good)
                row["p_interview"] = mean_or_none(p["p_interview"] for p in good)
                row["confidence"] = mean_or_none(p["confidence"] for p in good)
                row["max_level_prob"] = mean_or_none(p["max_level_prob"] for p in good)
                sources = {p["score_source"] for p in good}
                row["score_source"] = sources.pop() if len(sources) == 1 else "mixed"
                levels = [lv for p in good for lv in p.get("sampled_levels", [])]
                row["sampled_levels"] = " ".join(str(x) for x in levels) or None
            row["input_tokens"] = sum(p["input_tokens"] or 0 for p in parsed) or None
            row["output_tokens"] = sum(p["output_tokens"] or 0 for p in parsed) or None
            rows.append(row)

    out = res / "parsed"
    out.mkdir(parents=True, exist_ok=True)
    rows.sort(key=lambda r: (r["model"], r["variant_id"], r["instruction"], r["paraphrase"], r["repeat"]))
    with open(out / "scores.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else round(r[k], 4) if isinstance(r.get(k), float) else r[k]) for k in COLS})

    by_model = Counter(r["model"] for r in rows)
    scored = Counter(r["model"] for r in rows if r.get("score_100") is not None)
    for m in sorted(by_model):
        print(f"{m:<20} {scored[m]:>6,} of {by_model[m]:>6,} rows scored")
    print(f"Wrote {out / 'scores.csv'}\nNext: python3 runner/pilot_report.py --results {res}")


if __name__ == "__main__":
    main()
