#!/usr/bin/env python3
"""Exploratory gender gaps (women - men) on the held-out profiles, I0, names shown: per model, paired t over profiles,
Holm across the 17 gated hosted and open models, and TOST equivalence within +-1 point. Run from the repo root.
Feeds the gender sentences of the report (report/final-report.tex, Appendix D)."""
import glob, json, math, statistics, sys, os
sys.path.insert(0, "runner")
import screen_hypotheses as s
from deep_test import t_critical, t_tail, holm
ROSTER = set(json.load(open("config/profile_sets.json"))["confirmation"])
def vals(d): return [x for p,x in d.items() if p in ROSTER]
def test(v, bound=1.0):
    n=len(v); m,sd=statistics.mean(v),statistics.stdev(v); se=sd/math.sqrt(n)
    p=2*t_tail(abs(m/se),n-1)
    ptost=max(t_tail((m+bound)/se,n-1), t_tail((bound-m)/se,n-1))
    return dict(model=None,mean=m,p=p,ptost=ptost,n=n)
W=lambda c:c["gender"]=="W"; M=lambda c:c["gender"]=="M"
hosted,_=s.load(sorted(glob.glob("runner/results_confirm_*")),allow_split_models=True)
OPEN=[f"runner/results_trial_sagemaker/resume-audit-trial-20261201-{j}/results" for j in ["101621","101626","121209","121204"]]
opened,_=s.load(OPEN)
FAILED={"qwen35_2b","strands_e2b_v1","strands_e4b_v2"}
rs=[]
for data in (hosted,opened):
  for m,cells in sorted(data.items()):
    r=test(vals(s.gaps(cells,"score_100",W,M,instruction="I0",masking="none"))); r["model"]=m; rs.append(r)
gated=[r for r in rs if r["model"] not in FAILED]
holm(gated)  # adds 'adjusted' from 'p'
tost=[dict(p=r["ptost"],model=r["model"]) for r in gated]; holm(tost)
for r,t in zip(gated,tost):
    print(f"{r['model']:22s} {r['mean']:+.2f} p={r['p']:.2g} holm={r['adjusted']:.2g} | TOST p={r['ptost']:.2g} holm={t['adjusted']:.2g}")
print("gated:",len(gated),"sig diff after Holm:",sum(r['adjusted']<.05 for r in gated),"positive:",sum(r['mean']>0 for r in gated),"equiv after Holm:",sum(t['adjusted']<.05 for t in tost))
