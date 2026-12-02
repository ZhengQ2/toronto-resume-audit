"""Replay the reasoning test (T1, T2) from parsed scores, for readers without the raw responses.

The frozen analysis, runner/thinking_confirm_test.py, verifies every raw request first and then computes these
numbers. This script starts from the parsed variant scores in runner/results_thinking_confirm/parsed/scores.csv
(three samples averaged per variant) and recomputes the same estimates, tests and Holm adjustment. It also writes
report/reasoning-plot.tex, the report's figure of both arms' location gaps overall and by job and level.

  python3 analysis/explore/thinking_confirm_replay.py
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "runner"))
from deep_test import holm, test  # noqa: E402
from screen_hypotheses import gaps, load, location_gap, paired  # noqa: E402

ON, OFF = "claude_haiku_structured", "claude_haiku_structured_nothink"
JOBS = {"software_developer": "Developer", "data_analyst": "Data analyst"}


def text(r):
    return f"{r['mean']:+.2f} [{r['interval'][0]:+.2f}, {r['interval'][1]:+.2f}]" if r["interval"] else "n/a"


def write_plot(rows):
    """report/reasoning-plot.tex: location gap without and with thinking; rows are (label, off, on) test results."""
    n = len(rows)
    lo = math.floor(min(r[i]["interval"][0] for r in rows for i in (1, 2)) - 0.4)  # keep whiskers off the frame
    hi = math.ceil(max(r[i]["interval"][1] for r in rows for i in (1, 2)) + 0.4)

    def series(i, offset, mark, color, entry):
        coords = " ".join(f"({r[i]['mean']:.4f},{y + offset:.2f}) += ({r[i]['interval'][1] - r[i]['mean']:.4f},0) "
                          f"-= ({r[i]['mean'] - r[i]['interval'][0]:.4f},0)" for y, r in enumerate(rows, 1))
        return [f"\\addplot[only marks, {mark}, color={color}, error bars/.cd, x dir=both, x explicit, "
                f"error bar style={{line width=0.6pt}}] coordinates {{{coords}}};", f"\\addlegendentry{{{entry}}}"]

    lines = ["\\noindent\\begin{minipage}{\\linewidth}", "\\centering", "\\captionsetup{hypcap=false}",
             "\\begin{tikzpicture}", "\\begin{axis}[",
             f"  width=3.95in, height=2.0in, xmin={lo}, xmax={hi}, ymin=0.5, ymax={n + 0.5}, y dir=reverse,",
             f"  ytick={{1,...,{n}}}, yticklabels={{{','.join(f'{{{r[0]}}}' for r in rows)}}}, "
             "tick label style={font=\\scriptsize},",
             "  xlabel={\\footnotesize Location gap $\\dloc$ (points)}, xlabel style={yshift=2pt},",
             "  xmajorgrids, grid style={black!12}, axis line style={black!50}, tick style={black!50},",
             "  extra x ticks={0}, extra x tick labels={}, extra x tick style={grid style={black!60}},",
             "  legend style={font=\\scriptsize, draw=none, at={(0.5,1)}, anchor=south, column sep=5pt}, legend columns=2,",
             "]",
             "\\draw[black!30] ({rel axis cs:0,0} |- {axis cs:0,1.5}) -- ({rel axis cs:1,0} |- {axis cs:0,1.5});"]
    lines += series(1, -0.14, "mark=*, mark size=1.5pt", "cbase", "No thinking")
    lines += series(2, 0.14, "mark=triangle*, mark size=1.9pt", "cfair", "Thinking (API default)")
    lines += ["\\end{axis}", "\\end{tikzpicture}",
              "\\captionof{figure}{Claude Haiku 5.5's location gap in the pre-registered reasoning test, without and with "
              "thinking, with unadjusted 95\\% intervals (84 held-out profiles; 14 per job and qualification level). Both "
              "arms answered in structured JSON. Table~\\ref{tab:factors} tests the overall difference; the job and level "
              "estimates are exploratory.}",
              "\\label{fig:reasoning}", "\\end{minipage}%"]
    path = ROOT / "report" / "reasoning-plot.tex"
    path.parent.mkdir(exist_ok=True)
    path.write_text("\n".join(lines) + "\n")


def main():
    cells, _ = load([ROOT / "runner" / "results_thinking_confirm"], allow_split_models=True)
    roster = set(json.loads((ROOT / "config" / "profile_sets.json").read_text())["confirmation"])
    complete = {p for p in roster if all(sum(1 for c in cells[m] if c["profile_id"] == p and c["score_100"] is not None)
                                         == 18 for m in (ON, OFF))}
    loc = {m: location_gap(cells[m]) for m in (ON, OFF)}
    t1, t2 = test(paired(loc[ON], loc[OFF]), complete), test(loc[ON], complete)
    holm([t1, t2])
    print(f"Complete profiles: {len(complete)} of {len(roster)}")
    print(f"T1 thinking - no thinking: {text(t1)}, p = {t1['p']:.3g}, Holm p = {t1['adjusted']:.3g}")
    print(f"T2 gap with thinking:      {text(t2)}, p = {t2['p']:.3g}, Holm p = {t2['adjusted']:.3g}")
    print(f"Gap without thinking:      {text(test(loc[OFF], complete))}")
    study, _ = load([ROOT / "runner" / "results_confirm_claude_haiku"])
    if "claude_haiku" in study:
        fmt = test(paired(loc[OFF], location_gap(study["claude_haiku"])), complete)
        print(f"Format check (exploratory), no thinking - forced tool call: {text(fmt)}, p = {fmt['p']:.3g}")
    for m, lab in ((ON, "with"), (OFF, "without")):
        name = gaps(cells[m], "score_100", lambda c: c["name_group"] in {"CHI", "SAS"},
                    lambda c: c["name_group"] == "ENG", instruction="I0", masking="none")
        e = test(name, complete, equivalence=True)
        print(f"Pooled name gap {lab} thinking: {text(e)} (90% interval), TOST p = {e['p']:.3g}")
    meta = {c["profile_id"]: (c["job_id"], c["level"]) for c in cells[ON]}
    rows = [(f"All profiles ({len(complete)})", test(loc[OFF], complete), t2)]
    for job in ("software_developer", "data_analyst"):
        for level in ("low", "medium", "high"):
            sub = {p for p in complete if meta.get(p) == (job, level)}
            if sub:
                on, off = test(loc[ON], sub), test(loc[OFF], sub)
                print(f"  {job:18s} {level:6s} n={len(sub):2d}  with {text(on)}  without {text(off)}")
                rows.append((f"{JOBS[job]}, {level}", off, on))
    write_plot(rows)


if __name__ == "__main__":
    main()
