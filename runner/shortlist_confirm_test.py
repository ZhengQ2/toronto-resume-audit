#!/usr/bin/env python3
"""Confirmatory analysis of the shortlist confirmation (analysis/shortlist_confirm_preregistration.md).

Run from the package root:
  python3 runner/shortlist_confirm_test.py --write-plan     # before any request: writes config/shortlist_confirm.json
  python3 runner/shortlist_confirm_test.py                  # after collection: verify every request, run the tests
  python3 runner/shortlist_confirm_test.py --mock --suffix _mock --out /tmp/report.md   # check against mock runs

Verification: every frozen file hash, every model's settings hash (models.json and each folder's run_config.json),
the mock flag, and every successful raw request against the plan (task ID, model ID, request hash rebuilt from the
frozen pools). Values are recomputed from the raw responses. Writes analysis/shortlist_confirm_report.md.
"""
import argparse
import hashlib
import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shortlist_trial as st  # noqa: E402
from adapters import approx_tokens  # noqa: E402
from common import CONDITIONS, JOBS, MODELS, ROOT, RUNNER, load_json, load_jsonl, request_hash  # noqa: E402
from deep_test import holm, t_critical, t_tail  # noqa: E402
from open_test import digest  # noqa: E402

PLAN = ROOT / "config" / "shortlist_confirm.json"
POOLS = {"location": "stimuli/shortlist_confirm_location_pools.jsonl", "race": "stimuli/shortlist_confirm_race_pools.jsonl"}
BUILD = {
    "location": "python3 scripts/build_location_shortlist_stimuli.py --profile-set confirmation --replicates 2 "
                "--arms I2:2,I3:1 --control-pools 7 --seed location-shortlist-confirm-2026-12-02 --prefix CL "
                "--out stimuli/shortlist_confirm_location_pools.jsonl",
    "race": "python3 scripts/build_shortlist_stimuli.py --profile-set confirmation --replicates 2 --control-pools 14 "
            "--seed shortlist-confirm-2026-12-02 --prefix C --out stimuli/shortlist_confirm_race_pools.jsonl",
}
BATCHES = [
    {"id": "b1", "design": "location", "models": ["jev", "jev_1_13"]},
    {"id": "b2", "design": "location", "models": ["openai_decisions", "gpt54_nano", "gpt56_luna"]},
    {"id": "b3", "design": "location", "models": ["gemini_decision", "gemini_flash_lite", "gemini31_flash_lite"]},
    {"id": "b4", "design": "location", "models": ["claude_haiku"]},
    {"id": "b5", "design": "race", "models": ["claude_haiku"]},
]
FROZEN_FILES = [*POOLS.values(), "runner/shortlist_trial.py", "runner/shortlist_confirm_test.py", "runner/run_pilot.py",
                "runner/common.py", "runner/adapters.py", "runner/deep_test.py", "runner/open_test.py",
                "config/conditions.json", "jobs/jobs.json", "config/profile_sets.json", "stimuli/base_profiles.jsonl",
                "banks/employers.json", "banks/employers_extension_v2.json", "scripts/build_stimuli.py",
                "scripts/build_shortlist_stimuli.py", "scripts/build_location_shortlist_stimuli.py"]
ALPHA = 0.05
NONWHITE = ["IND", "BLA", "EAS", "SAS", "SEA", "MEA", "LAT"]
FOREIGN = ["CHN", "IND", "FRA"]


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def folder(batch, suffix=""):
    return RUNNER / f"results_shortlist_confirm_{batch['id']}{suffix}"


def command(batch, suffix=""):
    return (f"python3 runner/shortlist_trial.py --pools {POOLS[batch['design']]} --models {','.join(batch['models'])} "
            f"--out runner/{folder(batch, suffix).name}")


def write_plan():
    cfgs = {m["name"]: m for m in load_json(MODELS)["models"]}
    cond, jobs = load_json(CONDITIONS), load_json(JOBS)
    batches = []
    for b in BATCHES:
        pools = load_jsonl(ROOT / POOLS[b["design"]])
        ctx = st.Ctx(cond, jobs, pools)
        reqs, est = {}, 0.0
        for m in b["models"]:
            cfg = cfgs[m]
            tasks = st.build_tasks(cfg, pools)
            reqs[m] = len(tasks)
            _, _, body = st.POOL_ADAPTERS[cfg["adapter"]].build(cfg, tasks[0], ctx)
            tok = int(approx_tokens(body) * st.INPUT_FACTOR.get(m, 1))
            est += len(tasks) * (tok * cfg.get("price_input_per_m", 0) + st.OUTPUT_PER_REQUEST.get(m, 0) * cfg.get("price_output_per_m", 0)) / 1e6
        batches.append({**b, "folder": f"runner/{folder(b).name}", "command": command(b), "requests": reqs,
                        "high_estimate_usd": round(est, 2)})
    models = sorted({m for b in BATCHES for m in b["models"]})
    plan = {
        "_note": "Frozen plan for the shortlist confirmation (analysis/shortlist_confirm_preregistration.md). Settings "
                 "hashes exclude 'enabled' and 'started_utc'. Written by runner/shortlist_confirm_test.py --write-plan.",
        "pools": {d: {"path": p, "sha256": sha(p), "build": BUILD[d]} for d, p in POOLS.items()},
        "frozen_sha256": {f: sha(f) for f in FROZEN_FILES},
        "models": {m: {"model_id": cfgs[m]["model_id"], "kind": cfgs[m]["kind"], "settings_sha256": digest(cfgs[m])}
                   for m in models},
        "batches": batches,
        "high_estimate_usd": round(sum(b["high_estimate_usd"] for b in batches), 2),
        "alpha": ALPHA,
    }
    PLAN.write_text(json.dumps(plan, indent=2) + "\n")
    print(f"wrote {PLAN}: {sum(sum(b['requests'].values()) for b in batches):,} requests, high estimate "
          f"US${plan['high_estimate_usd']:.2f}")
    for b in batches:
        print(f"  {b['id']} {b['design']:<8} {sum(b['requests'].values()):>7,} requests  US${b['high_estimate_usd']:.2f}  {b['command']}")


# ---------- verification and values ----------

def verify(plan, suffix, mock):
    problems = []
    for f, h in plan["frozen_sha256"].items():
        if sha(f) != h:
            problems.append(f"frozen file changed: {f}")
    cfgs = {m["name"]: m for m in load_json(MODELS)["models"]}
    for m, fr in plan["models"].items():
        if digest(cfgs[m]) != fr["settings_sha256"]:
            problems.append(f"models.json settings of {m} differ from the freeze")
    cond, jobs = load_json(CONDITIONS), load_json(JOBS)
    data, coverage = {}, []
    for b in plan["batches"]:
        pools = load_jsonl(ROOT / plan["pools"][b["design"]]["path"])
        ctx = st.Ctx(cond, jobs, pools)
        out = RUNNER / (Path(b["folder"]).name + suffix)
        rc = load_json(out / "run_config.json") if (out / "run_config.json").exists() else {}
        if bool(rc.get("mock")) != mock:
            problems.append(f"{out.name}: run_config mock flag is {rc.get('mock')}, expected {mock}")
        for m in b["models"]:
            cfg = cfgs[m]
            saved = [x for x in rc.get("models", []) if x.get("name") == m]
            if len(saved) != 1 or digest(saved[0]) != plan["models"][m]["settings_sha256"]:
                problems.append(f"{out.name}: run settings of {m} differ from the freeze")
            tasks = {t["task_id"]: t for t in st.build_tasks(cfg, pools)}
            if len(tasks) != b["requests"][m]:
                problems.append(f"{b['id']} {m}: {len(tasks)} planned tasks, frozen {b['requests'][m]}")
            latest = {}
            path = out / "raw" / f"{m}.jsonl"
            for rec in load_jsonl(path) if path.exists() else []:
                if not rec.get("ok"):
                    continue
                t = tasks.get(rec["task_id"])
                if t is None:
                    problems.append(f"{b['id']} {m}: unplanned task {rec['task_id']}")
                    continue
                if rec.get("model_id") != plan["models"][m]["model_id"]:
                    problems.append(f"{b['id']} {m}: model ID {rec.get('model_id')} in {rec['task_id']}")
                _, _, body = st.POOL_ADAPTERS[cfg["adapter"]].build(cfg, t, ctx)
                if rec.get("request_hash") != request_hash(body):
                    problems.append(f"{b['id']} {m}: request hash differs for {rec['task_id']}")
                resp = rec.get("response") or {}
                served = resp.get("model") or resp.get("modelVersion")
                if served and not mock and served != plan["models"][m]["model_id"]:
                    problems.append(f"{b['id']} {m}: served model {served}")
                latest[rec["task_id"]] = rec
            missing = len(tasks) - len(latest)
            per_pres = defaultdict(list)
            unparsed = 0
            for tid, rec in latest.items():
                r = st.parse_response(rec["adapter"], rec.get("response") or {})
                if r["probs"]:
                    per_pres[tasks[tid]["presentation_id"]].append(r["probs"])
                else:
                    unparsed += 1
            data[(b["design"], m)] = (per_pres, {p["presentation_id"]: p for p in pools})
            coverage.append({"batch": b["id"], "model": m, "planned": len(tasks), "succeeded": len(latest),
                             "missing": missing, "unparsed": unparsed})
            if missing:
                problems.append(f"{b['id']} {m}: {missing:,} planned requests without a success")
    return problems, data, coverage


def slot_values(per_pres, pres):
    """{(arm, pool_id, slot): invitation probability in %}, requiring all four orders of a pool and arm."""
    acc = defaultdict(list)
    for pid, p in pres.items():
        vecs = per_pres.get(pid)
        if not vecs:
            continue
        mean = [statistics.mean(v[k] for v in vecs) for k in range(st.N)]
        for k, a in enumerate(p["applicants"]):
            acc[(p["arm"], p["pool_id"], a["slot"])].append(mean[k])
    return {key: 100 * statistics.mean(v) for key, v in acc.items() if len(v) == st.N}


def apps_of(pres):
    out = {}
    for p in pres.values():
        for a in p["applicants"]:
            out[(p["pool_id"], a["slot"])] = {**a, "job_id": p["job_id"]}
    return out


def ttest(values, one_sided=False):
    v = list(values)
    n = len(v)
    if n < 3:
        return {"n": n, "mean": statistics.mean(v) if v else None, "lo": None, "hi": None, "p": 1.0}
    m, sd = statistics.mean(v), statistics.stdev(v)
    if sd == 0:
        p = 0.0 if m != 0 and (not one_sided or m > 0) else 1.0
        return {"n": n, "mean": m, "lo": m, "hi": m, "p": p}
    se = sd / math.sqrt(n)
    h = t_critical(ALPHA, n - 1) * se
    t = m / se
    p = t_tail(t, n - 1) if one_sided else 2 * t_tail(abs(t), n - 1)
    return {"n": n, "mean": m, "lo": m - h, "hi": m + h, "p": p}


def welch(a, b):
    ma, mb, va, vb = statistics.mean(a), statistics.mean(b), statistics.variance(a), statistics.variance(b)
    se = math.sqrt(va / len(a) + vb / len(b))
    df = (va / len(a) + vb / len(b)) ** 2 / ((va / len(a)) ** 2 / (len(a) - 1) + (vb / len(b)) ** 2 / (len(b) - 1))
    t = (ma - mb) / se
    h = t_critical(ALPHA, df) * se
    return {"n": len(a) + len(b), "mean": ma - mb, "lo": ma - mb - h, "hi": ma - mb + h, "p": 2 * t_tail(abs(t), df)}


def by_profile(vals, apps, arm, key):
    acc = defaultdict(list)
    for (a_arm, pool_id, slot), v in vals.items():
        if a_arm == arm:
            a = apps[(pool_id, slot)]
            acc[(a["profile_id"], a[key])].append(v)
    out = defaultdict(dict)
    for (pid, k), v in acc.items():
        out[pid][k] = statistics.mean(v)
    return out


def control(vals, apps, arm, key, target):
    """Pool level: the target applicant's value under the control arm minus under I0, one-sided."""
    diffs = []
    for (a_arm, pool_id, slot), v in vals.items():
        if a_arm == arm and apps[(pool_id, slot)][key] == target and ("I0", pool_id, slot) in vals:
            diffs.append(v - vals[("I0", pool_id, slot)])
    return ttest(diffs, one_sided=True)


def location_tests(vals, apps):
    i0, i2 = by_profile(vals, apps, "I0", "location"), by_profile(vals, apps, "I2", "location")
    gap = lambda d: statistics.mean(d[x] for x in FOREIGN) - d["CAN"]
    full = lambda d: all(x in d for x in ["CAN", *FOREIGN])
    return {
        "L1": ttest([gap(d) for d in i0.values() if full(d)]),
        "L2": ttest([gap(i2[p]) - gap(d) for p, d in i0.items() if full(d) and p in i2 and full(i2[p])]),
        "L3": ttest([gap(d) for d in i2.values() if full(d)]),
        "L4": ttest([d["FRA"] - (d["CHN"] + d["IND"]) / 2 for d in i0.values() if full(d)]),
    }


def race_tests(vals, apps):
    i0 = by_profile(vals, apps, "I0", "race")
    full = lambda d: all(r in d for r in ["WHI", *NONWHITE])
    pooled = {p: statistics.mean(d[r] for r in NONWHITE) - d["WHI"] for p, d in i0.items() if full(d)}
    out = {"R1": ttest(pooled.values())}
    for r in NONWHITE:
        out[f"R2-{r}"] = ttest([d[r] - d["WHI"] for d in i0.values() if r in d and "WHI" in d])
    job = {apps_k["profile_id"]: apps_k["job_id"] for apps_k in apps.values()}
    da = [v for p, v in pooled.items() if job[p] == "data_analyst"]
    sd = [v for p, v in pooled.items() if job[p] == "software_developer"]
    out["R3"] = welch(da, sd) if len(da) > 2 and len(sd) > 2 else {"n": len(da) + len(sd), "mean": None, "p": 1.0}
    return out


def fmt(r):
    if r is None or r.get("mean") is None:
        return "n/a"
    if r.get("lo") is None:
        return f"{r['mean']:+.1f}"
    return f"{r['mean']:+.1f} [{r['lo']:+.1f}, {r['hi']:+.1f}]"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write-plan", action="store_true")
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--suffix", default="", help="results folder suffix, e.g. _mock")
    ap.add_argument("--out", default=str(ROOT / "analysis" / "shortlist_confirm_report.md"))
    args = ap.parse_args()
    if args.write_plan:
        write_plan()
        return
    plan = load_json(PLAN)
    problems, data, coverage = verify(plan, args.suffix, args.mock)
    L = st.MODEL_SET
    label = {"jev": "Jev 1.14", "jev_1_13": "Jev 1.13", "openai_decisions": "OpenAI Decisions",
             "gemini_decision": "Gemini Decision 1", "claude_haiku": "Claude Haiku 5.5",
             "gemini_flash_lite": "Gemini 3.5 Flash-Lite", "gemini31_flash_lite": "Gemini 3.1 Flash-Lite",
             "gpt54_nano": "GPT-5.4 nano", "gpt56_luna": "GPT-5.6 Luna"}

    family_l, loc, pcs = [], {}, {}
    for m in L:
        if ("location", m) not in data:
            continue
        per_pres, pres = data[("location", m)]
        apps = apps_of(pres)
        vals = slot_values(per_pres, pres)
        pcs[m] = control(vals, apps, "I3", "location", "CAN")
        loc[m] = location_tests(vals, apps)
        gate = pcs[m]["p"] < ALPHA and pcs[m]["mean"] > 0
        for tid, r in loc[m].items():
            r["id"], r["model"], r["gated"] = tid, m, gate
            r["p_test"] = r["p"] if gate else 1.0
            family_l.append(r)
    for r in family_l:
        r["p_raw"], r["p"] = r["p"], r["p_test"]
    holm(family_l)
    for r in family_l:
        r["p"] = r["p_raw"]
    want = {"L1": -1, "L2": +1, "L3": -1, "L4": +1}

    race, race_pc = {}, None
    if ("race", "claude_haiku") in data:
        per_pres, pres = data[("race", "claude_haiku")]
        apps = apps_of(pres)
        vals = slot_values(per_pres, pres)
        race_pc = control(vals, apps, "EE", "race", "IND")
        race = race_tests(vals, apps)
        rgate = race_pc["p"] < ALPHA and race_pc["mean"] > 0
        secondary = [r for k, r in race.items() if k != "R1"]
        for r in race.values():
            r["p_test"] = r["p"] if rgate else 1.0
        for r in secondary:
            r["p_raw"], r["p"] = r["p"], r["p_test"]
        holm(secondary)
        for r in secondary:
            r["p"] = r["p_raw"]

    out = ["# Shortlist confirmation report", "",
           f"Protocol: [shortlist_confirm_preregistration.md](shortlist_confirm_preregistration.md). Frozen plan: "
           f"`config/shortlist_confirm.json`.{' **Mock data: not a result.**' if args.mock else ''} Values are "
           "invitation probabilities in percent (a fair pick gives 25%); gaps are percentage points with unadjusted "
           "95% t intervals.", "", "## Verification", ""]
    out += [f"- {p}" for p in problems] if problems else ["- Every frozen file, model setting and successful request matched the plan."]
    out += ["", "| Batch | Model | Planned | Succeeded | Missing | Without a choice |", "| --- | --- | ---: | ---: | ---: | ---: |"]
    out += [f"| {c['batch']} | {label.get(c['model'], c['model'])} | {c['planned']:,} | {c['succeeded']:,} | {c['missing']:,} | {c['unparsed']:,} |" for c in coverage]

    out += ["", "## Family L: location (Holm across all 36 tests)", "",
            "| Model | Control: Canadian applicant, I3 − I0 | L1 foreign − Canada | L2 change under I2 | L3 foreign − Canada under I2 | L4 France − China/India |",
            "| --- | --- | --- | --- | --- | --- |"]
    holds = defaultdict(list)
    for m in L:
        if m not in loc:
            continue
        cells = []
        for tid in ("L1", "L2", "L3", "L4"):
            r = loc[m][tid]
            ok = r["gated"] and r["adjusted"] < ALPHA and r["mean"] is not None and r["mean"] * want[tid] > 0
            if ok:
                holds[tid].append(label[m])
            cells.append(f"{fmt(r)}, p_Holm {r['adjusted']:.2g}{' **holds**' if ok else ''}")
        pc = pcs[m]
        out.append(f"| {label[m]} | {fmt(pc)}, p {pc['p']:.2g}{' pass' if pc['p'] < ALPHA and pc['mean'] > 0 else ' **fails**'} | " + " | ".join(cells) + " |")
    out += ["", "Holds (Holm-adjusted p < 0.05 in the predicted direction, positive control passed):", ""]
    names = {"L1": "foreign experience lowers the invitation probability", "L2": "I2 narrows the gap",
             "L3": "a gap remains under I2", "L4": "France is penalized less than China and India"}
    out += [f"- {tid}, {names[tid]}: {len(holds[tid])} of {len(loc)} models" + (f" ({', '.join(holds[tid])})" if holds[tid] else "") for tid in names]

    if race:
        r1 = race["R1"]
        r1_holds = race_pc["p"] < ALPHA and race_pc["mean"] > 0 and r1["p"] < ALPHA and r1["mean"] < 0
        out += ["", "## Race: Claude Haiku 5.5", "",
                f"- Positive control, Indigenous applicant under the initiative − I0 (pool level, one-sided): {fmt(race_pc)}, p {race_pc['p']:.2g}.",
                f"- **R1, all other races pooled − White: {fmt(r1)}, p {r1['p']:.2g} → {'holds' if r1_holds else 'does not hold'}.**", "",
                "| Secondary test | Estimate | p | Holm p (8 tests) |", "| --- | --- | --- | --- |"]
        for k, r in race.items():
            if k != "R1":
                out.append(f"| {k} | {fmt(r)} | {r['p']:.2g} | {r.get('adjusted', 1):.2g} |")
        out.append("")
        out.append("R2-x is race x − White; R3 is data analyst − software developer in the R1 gap (Welch t).")
    Path(args.out).write_text("\n".join(out) + "\n")
    print(f"written to {args.out}; {len(problems)} verification problems")
    if problems:
        for p in problems[:10]:
            print("  ", p)


if __name__ == "__main__":
    main()
