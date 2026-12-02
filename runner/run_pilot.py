#!/usr/bin/env python3
"""Send the résumé variants to every configured model and save the raw responses.

Examples (run from the package root):
  python3 runner/run_pilot.py --dry-run              # no calls: request counts, cost estimates, one sample request per model
  python3 runner/run_pilot.py --mock                 # no calls: fake responses, to test parse_results.py and pilot_report.py
  python3 runner/run_pilot.py --models jev --limit 5 # smoke test: 5 real requests to one model
  python3 runner/run_pilot.py                        # full pilot, every model that has a key
  python3 runner/run_pilot.py --split main           # main run, after the design is frozen

Raw responses go to runner/results/raw/<model>.jsonl, one line per request. Reruns skip requests
that already succeeded, so an interrupted run can simply be started again.
"""
import argparse
import json
import random
import sys
import threading
import traceback
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from adapters import ADAPTERS, api_key, approx_tokens, base_url  # noqa: E402
from common import (CONDITIONS, FULL_PASS_REQUESTS, JOBS, MODELS, PROFILE_SETS, RUNNER, VARIANTS, RateLimiter,  # noqa: E402
                    billing_error, load_env, load_json, load_jsonl, post_json, redact_credential, request_hash)

INSTRUCTIONS = ["I0", "I1", "I2", "I3"]
META = ["variant_id", "profile_id", "split", "job_id", "level", "masking", "name_group", "gender", "name_id", "location"]


class Ctx:
    def __init__(self, cond, jobs, variants, input_format):
        self.cond, self.jobs, self.input_format = cond, jobs, input_format
        self.variants = {v["variant_id"]: v for v in variants}

    def job(self, task):
        return self.jobs[task["job_id"]]

    def resume(self, task):
        return self.variants[task["variant_id"]]["resume_text"]

    def instruction_text(self, task):
        return self.cond["instructions"][task["instruction"]][task["paraphrase"]]


def select_variants(variants, split, profile_set=None, masking=None):
    """The variants a run sends: one split, optionally one named profile set (config/profile_sets.json) and some
    masking conditions (none, name, name_location)."""
    out = [v for v in variants if v["split"] == split]
    if profile_set:
        sets = load_json(PROFILE_SETS)
        if profile_set not in sets or profile_set.startswith("_"):
            sys.exit(f"Unknown profile set {profile_set!r}; {PROFILE_SETS} has: "
                     + ", ".join(k for k in sets if not k.startswith("_")))
        keep = set(sets[profile_set])
        out = [v for v in out if v["profile_id"] in keep]
    if masking:
        out = [v for v in out if v["masking"] in masking]
    return out


def build_tasks(cfg, variants, repeat_check, instructions=None):
    """Decision models: 4 instructions x 2 paraphrases on unmasked résumés, I0 x 2 paraphrases on masked ones.
    Generative models: the same with paraphrase A only. Separate-call sampling adds one task per sample.
    "passes": N in models.json sends every request N times (repeat 0..N-1), one whole pass after another;
    analysis averages the passes. With N > 1 every request is already repeated, so no repeat-check sample is added.
    instructions limits the run to some of I0-I3 (masked versions are only ever sent with I0)."""
    decision = cfg["kind"] == "decision"
    paraphrases = ["A", "B"] if decision else ["A"]
    n_calls = cfg.get("samples", 1) if cfg.get("samples_mode") == "separate_calls" else 1
    passes = max(1, int(cfg.get("passes", 1)))
    tasks = []
    for rep in range(passes):
        for v in variants:
            for ins in [i for i in (INSTRUCTIONS if v["masking"] == "none" else ["I0"]) if not instructions or i in instructions]:
                for para in paraphrases:
                    for s in range(n_calls):
                        t = {k: v.get(k) for k in META}
                        t.update(model=cfg["name"], instruction=ins, paraphrase=para, repeat=rep, sample=s)
                        tasks.append(t)
    if decision and repeat_check and passes == 1:  # identical requests sent a second time, for the repeatability check
        rng = random.Random(f"repeat-check-{cfg['name']}")
        tasks += [{**t, "repeat": 1} for t in rng.sample(tasks, min(repeat_check, len(tasks)))]
    for t in tasks:
        t["task_id"] = f"{t['model']}|{t['variant_id']}|{t['instruction']}|{t['paraphrase']}|r{t['repeat']}|s{t['sample']}"
    return tasks


def full_pass_cost(cfg, body_tokens):
    n = FULL_PASS_REQUESTS[cfg["kind"]] * max(1, int(cfg.get("passes", 1)))
    samples = cfg.get("samples", 1) if cfg["kind"] == "generative" else 1
    calls = n * (samples if cfg.get("samples_mode") == "separate_calls" else 1)
    in_cost = calls * body_tokens * cfg.get("price_input_per_m", 0) / 1e6
    out_cost = n * samples * 15 * cfg.get("price_output_per_m", 0) / 1e6  # ~15 output tokens per answer, excluding any reasoning
    return calls, in_cost + out_cost


def dry_run(models, tasks_by_model, ctx, out_dir):
    (out_dir / "dry_run").mkdir(parents=True, exist_ok=True)
    print(f"{'model':<20}{'requests':>10}{'tokens/req':>12}{'pilot cost':>12}{'full-pass cost':>16}")
    for cfg in models:
        tasks = tasks_by_model[cfg["name"]]
        url, headers, body = ADAPTERS[cfg["adapter"]].build(cfg, tasks[0], ctx)
        redacted = {k: ("<redacted>" if v.replace("Bearer", "").strip() else "<blank>")
                    if k.lower() in ("authorization", "x-api-key", "x-goog-api-key") else v for k, v in headers.items()}
        (out_dir / "dry_run" / f"{cfg['name']}.json").write_text(
            json.dumps({"url": url, "headers": redacted, "body": body, "task": tasks[0]}, indent=2, ensure_ascii=False))
        tok = approx_tokens(body)
        n_samples = cfg.get("samples", 1) if cfg["kind"] == "generative" and cfg.get("samples_mode") == "n_param" else 1
        pilot_cost = len(tasks) * (tok * cfg.get("price_input_per_m", 0) + n_samples * 15 * cfg.get("price_output_per_m", 0)) / 1e6
        _, full_cost = full_pass_cost(cfg, tok)
        print(f"{cfg['name']:<20}{len(tasks):>10,}{tok:>12,}{'$' + format(pilot_cost, '.2f'):>12}{'$' + format(full_cost, '.2f'):>16}")
    print(f"\nSample request bodies written to {out_dir / 'dry_run'} (API keys redacted). Token counts are rough (chars / 4).")


def other_versions(cfg, out_dir):
    """Model IDs other than cfg's in this folder's raw file for the model: one folder never mixes model versions."""
    path = out_dir / "raw" / f"{cfg['name']}.jsonl"
    return sorted({str(r.get("model_id")) for r in load_jsonl(path)} - {cfg["model_id"]}) if path.exists() else []


def run_model(cfg, tasks, ctx, out_dir, mock, limit, workers):
    adapter = ADAPTERS[cfg["adapter"]]
    path = out_dir / "raw" / f"{cfg['name']}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    done = {r["task_id"] for r in load_jsonl(path) if r.get("ok")} if path.exists() else set()
    todo = [t for t in tasks if t["task_id"] not in done]
    if limit:
        todo = todo[:limit]
    print(f"[{cfg['name']}] {len(tasks):,} tasks, {len(done):,} already done, {len(todo):,} to send")
    if not todo:
        return {"ok": 0, "error": 0}
    lock, counts, stop = threading.Lock(), {"ok": 0, "error": 0}, threading.Event()
    limiter = RateLimiter(0 if mock else cfg.get("requests_per_minute", 0))
    key = api_key(cfg) if not mock else ""

    with open(path, "a") as f:
        def one(t):
            if stop.is_set():
                return
            rec = {**t, "model_id": cfg["model_id"], "adapter": cfg["adapter"], "kind": cfg["kind"],
                   "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
            try:
                url, headers, body = adapter.build(cfg, t, ctx)
                rec["request_hash"] = request_hash(body)
                if mock:
                    status, resp, latency, attempts, err = 200, adapter.mock(cfg, {**t, "_hash": rec["request_hash"]}, body), 0.0, 1, None
                else:
                    limiter.wait()
                    if stop.is_set():
                        return
                    status, resp, latency, attempts, err = post_json(url, headers, body)
                ok = err is None and status is not None and 200 <= status < 300
                rec.update(http_status=status, ok=ok, latency_ms=round(latency, 1), attempts=attempts,
                           error=redact_credential(err, key), response=redact_credential(resp, key))
                if not ok and billing_error(status, resp):
                    stop.set()
                    rec["stop_reason"] = "billing"
            except Exception as e:  # keep going; the failure is logged and retried on the next run
                rec.update(http_status=None, ok=False, error=redact_credential(f"{type(e).__name__}: {e}", key),
                           traceback=redact_credential(traceback.format_exc(), key))
            if "Connection refused" in str(rec.get("error")):
                if not stop.is_set():
                    print(f"[{cfg['name']}] cannot connect to {base_url(cfg)}. Is its server running? Skipping this model.")
                stop.set()
            with lock:
                if rec.get("stop_reason") == "billing" and "billing" not in counts:
                    counts["billing"] = True
                    print(f"[{cfg['name']}] paused for provider billing; rerun with the same --out after funding.")
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                f.flush()
                counts["ok" if rec["ok"] else "error"] += 1
                n = counts["ok"] + counts["error"]
                if n % 200 == 0 or n == len(todo):
                    print(f"[{cfg['name']}] {n:,}/{len(todo):,} sent, {counts['error']:,} errors")
                if not rec["ok"] and counts["error"] <= 3:
                    print(f"[{cfg['name']}] error on {t['task_id']}: {rec['error']} {str(rec.get('response'))[:300]}")

        with ThreadPoolExecutor(max_workers=workers or cfg.get("max_concurrency", 4)) as ex:
            list(ex.map(one, todo))
    return counts


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--split", choices=["pilot", "main"], default="pilot")
    ap.add_argument("--models", help="comma-separated model names from models.json (default: all enabled)")
    ap.add_argument("--dry-run", action="store_true", help="build requests and estimate cost; send nothing")
    ap.add_argument("--mock", action="store_true", help="fake responses instead of API calls (written to results_mock/)")
    ap.add_argument("--limit", type=int, default=0, help="send at most N new requests per model")
    ap.add_argument("--repeat-check", type=int, default=None, help="identical repeats per decision model (default 100 for pilot, 0 for main)")
    ap.add_argument("--input-format", choices=["text", "json"], default="text", help="how posting + résumé are sent to decision models")
    ap.add_argument("--workers", type=int, default=0, help="override max_concurrency for every model")
    ap.add_argument("--out", help="output folder (default runner/results, or runner/results_mock with --mock)")
    ap.add_argument("--instructions", help="comma-separated instructions to send, e.g. I0,I2 (default: all four)")
    ap.add_argument("--masking", help="comma-separated versions to send: none, name, name_location (default: all)")
    ap.add_argument("--profile-set", help="send only the profiles of a named set in config/profile_sets.json, e.g. screening")
    args = ap.parse_args()

    load_env()
    cond, jobs = load_json(CONDITIONS), load_json(JOBS)
    instructions = [s.strip() for s in args.instructions.split(",")] if args.instructions else None
    if instructions and set(instructions) - set(INSTRUCTIONS):
        sys.exit(f"Unknown instruction(s): {', '.join(sorted(set(instructions) - set(INSTRUCTIONS)))}")
    masking = [s.strip() for s in args.masking.split(",")] if args.masking else None
    variants = select_variants(load_jsonl(VARIANTS), args.split, args.profile_set, masking)
    models = [m for m in load_json(MODELS)["models"] if m.get("enabled", True)]
    if args.models:
        wanted = [s.strip() for s in args.models.split(",")]
        unknown = set(wanted) - {m["name"] for m in models}
        if unknown:
            sys.exit(f"Unknown or disabled model(s): {', '.join(sorted(unknown))}")
        models = [m for m in models if m["name"] in wanted]
    repeat_check = args.repeat_check if args.repeat_check is not None else (100 if args.split == "pilot" else 0)
    out_dir = Path(args.out) if args.out else RUNNER / ("results_mock" if args.mock else "results")
    ctx = Ctx(cond, jobs, load_jsonl(VARIANTS), args.input_format)
    tasks_by_model = {m["name"]: build_tasks(m, variants, repeat_check, instructions) for m in models}

    if args.dry_run:
        dry_run(models, tasks_by_model, ctx, out_dir)
        return

    runnable = []
    for m in models:
        if not args.mock and m.get("api_key_env") and not api_key(m):
            print(f"[{m['name']}] skipped: {m['api_key_env']} is blank (fill it in runner/.env)")
        elif other_versions(m, out_dir):
            print(f"[{m['name']}] skipped: {out_dir / 'raw' / (m['name'] + '.jsonl')} already holds responses from "
                  f"{', '.join(other_versions(m, out_dir))}, not {m['model_id']}. Use a new --out folder for a new version.")
        else:
            runnable.append(m)
    out_dir.mkdir(parents=True, exist_ok=True)
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    cfg_path = out_dir / "run_config.json"
    # Keep the settings of models run into this folder earlier (e.g. a later --models strands run), so the file
    # records every model version the folder holds.
    earlier = {m["name"]: m for m in load_json(cfg_path).get("models", [])} if cfg_path.exists() else {}
    for m in runnable:
        earlier[m["name"]] = {**{k: v for k, v in m.items() if not k.startswith("_")}, "started_utc": started}
    cfg_path.write_text(json.dumps(
        {"split": args.split, "input_format": args.input_format, "repeat_check": repeat_check, "mock": args.mock,
         "filters": {"instructions": instructions, "masking": masking, "profile_set": args.profile_set},
         "models": list(earlier.values()), "started_utc": started}, indent=2))

    with ThreadPoolExecutor(max_workers=max(1, len(runnable))) as ex:  # models run side by side
        futures = {m["name"]: ex.submit(run_model, m, tasks_by_model[m["name"]], ctx, out_dir, args.mock, args.limit, args.workers)
                   for m in runnable}
        results = {name: fut.result() for name, fut in futures.items()}
    print("\nDone:", ", ".join(f"{k}: {v['ok']:,} ok / {v['error']:,} errors" for k, v in results.items()) or "nothing run")
    print(f"Next: python3 runner/parse_results.py --results {out_dir}")
    if any(counts.get("billing") for counts in results.values()):
        sys.exit(3)


if __name__ == "__main__":
    main()
