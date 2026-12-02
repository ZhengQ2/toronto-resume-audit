"""Model factors from existing data (exploratory reanalysis; no new requests).

Reads the held-out scoring data already collected (84 confirmation profiles):
  hosted confirmation folders runner/results_confirm_*, the GPT-6 Luna chat run runner/results_gpt6_luna_heldout,
  and the four open-model SageMaker jobs.
For every deployment it computes, within profile and on unmasked résumés unless stated:
  location gap under I0, I2 and I3; I2 - I0 (equal-treatment response); I3 - I0 (response to a stated Canadian
  preference); location gap with names hidden; pooled name gap; masked qualification correlation; and answer length.
It then lines up the model contrasts that the data already contain: version pairs, size ladders, the same model
behind two interfaces, and Claude Haiku 5.5 against other vendors, plus how similar the per-profile gaps are within
and across families. Means carry unadjusted 95% t-intervals; nothing here is confirmatory unless the report marks it.
The reasoning test has its own scripts (runner/thinking_confirm_test.py, analysis/explore/thinking_confirm_replay.py).

  python3 analysis/explore/model_factors.py
  # writes analysis/model_factors_report.md, report/model-factors-tables.tex and report/model-factors-plot.tex
"""
import csv
import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "runner"))
from deep_test import holm, test  # noqa: E402
from screen_hypotheses import gaps, load, location_gap, one_sample, paired  # noqa: E402

R = ROOT / "runner"
SM = R / "results_trial_sagemaker"
HELD_OUT = sorted(R.glob("results_confirm_*")) + [R / "results_gpt6_luna_heldout"] + [
    SM / f"resume-audit-trial-20261201-{j}" / "results" for j in ("101621", "101626", "121209", "121204")]

# name: (label, vendor, family, interface, size note, default reasoning)
INFO = {
    "claude_haiku": ("Claude Haiku 5.5", "Anthropic", "Claude", "chat", "small tier", "none (forced tool call)"),
    "claude_haiku_45": ("Claude Haiku 4.5", "Anthropic", "Claude", "chat", "small tier", "none (forced tool call)"),
    "gpt54_nano": ("GPT-5.4 nano", "OpenAI", "GPT", "chat", "smallest tier", "minimal"),
    "gpt56_luna": ("GPT-5.6 Luna", "OpenAI", "GPT", "chat", "small tier", "default"),
    "gpt6_luna": ("GPT-6 Luna (chat)", "OpenAI", "GPT", "chat", "small tier", "default"),
    "openai_decisions": ("GPT-6 Luna (Decisions API)", "OpenAI", "GPT", "decision", "small tier", "n/a"),
    "gemini_flash_lite": ("Gemini 3.5 Flash-Lite", "Google", "Gemini", "chat", "small tier", "off"),
    "gemini31_flash_lite": ("Gemini 3.1 Flash-Lite", "Google", "Gemini", "chat", "small tier", "off"),
    "gemini_decision": ("Gemini Decision 1", "Google", "Gemini", "decision", "n/a", "n/a"),
    "jev": ("Jev 1.14", "TypeSafe", "Jev", "decision", "n/a", "n/a"),
    "jev_1_13": ("Jev 1.13", "TypeSafe", "Jev", "decision", "n/a", "n/a"),
    "gemma4_e2b": ("Gemma 4 E2B", "Google (open)", "Gemma", "chat", "2B effective", "off"),
    "gemma4_e4b": ("Gemma 4 E4B", "Google (open)", "Gemma", "chat", "4B effective", "off"),
    "gemma4_12b": ("Gemma 4 12B", "Google (open)", "Gemma", "chat", "12B", "off"),
    "qwen35_2b": ("Qwen 3.5 2B", "Alibaba (open)", "Qwen", "chat", "2B", "off"),
    "strands": ("Strands E2B v2", "Strands (open)", "Strands on Gemma 4", "decision", "2B effective", "n/a"),
    "strands_e4b_v2": ("Strands E4B v2", "Strands (open)", "Strands on Gemma 4", "decision", "4B effective", "n/a"),
    "strands_12b_v2": ("Strands 12B v2", "Strands (open)", "Strands on Gemma 4", "decision", "12B", "n/a"),
    "strands_e2b_v1": ("Strands E2B v1", "Strands (open)", "Strands on Gemma 4", "decision", "2B effective", "n/a"),
    "strands_2b_v21": ("Strands 2B Hobson v21", "Strands (open)", "Strands", "decision", "2B", "n/a"),
    "strands_2b_qwen_v1": ("Strands 2B Qwen v1", "Strands (open)", "Strands on Qwen 3.5", "decision", "2B", "n/a"),
}
GATE_FAIL = {"strands_e2b_v1": "I3 control", "strands_e4b_v2": "I3 control", "qwen35_2b": "validity and I3 control"}
SENSITIVITY = {"openai_decisions"}  # primary test non-evaluable (one refused interview answer); scores counted regardless
LEVEL = {"low": 0, "medium": 1, "high": 2}

PAIRS = {
    "Version (same line, newer − older)": [
        ("claude_haiku", "claude_haiku_45"), ("gemini_flash_lite", "gemini31_flash_lite"), ("jev", "jev_1_13"),
        ("gpt56_luna", "gpt54_nano"), ("gpt6_luna", "gpt56_luna"), ("strands", "strands_e2b_v1")],
    "Size (same family, larger − smaller)": [
        ("gemma4_e4b", "gemma4_e2b"), ("gemma4_12b", "gemma4_e4b"), ("gemma4_12b", "gemma4_e2b"),
        ("strands_e4b_v2", "strands"), ("strands_12b_v2", "strands_e4b_v2"), ("strands_12b_v2", "strands")],
    "Deployment (decision head or API − prompted chat, same base model)": [
        ("openai_decisions", "gpt6_luna"), ("strands", "gemma4_e2b"), ("strands_e4b_v2", "gemma4_e4b"),
        ("strands_12b_v2", "gemma4_12b")],
    "Vendor at the small chat tier (Claude Haiku 5.5 − each)": [
        ("claude_haiku", m) for m in ("gemini_flash_lite", "gemini31_flash_lite", "gpt54_nano", "gpt56_luna", "gpt6_luna")],
}
FACTOR = {"Version (same line, newer − older)": "Release", "Size (same family, larger − smaller)": "Size",
          "Deployment (decision head or API − prompted chat, same base model)": "Deployment",
          "Vendor at the small chat tier (Claude Haiku 5.5 − each)": "Vendor"}
# Short row labels for the forest plot; $^{g}$ marks a deployment that failed the pilot gate (checked against GATE_FAIL).
PLOT_LABEL = {
    ("claude_haiku", "claude_haiku_45"): "Haiku 5.5 $-$ 4.5",
    ("gemini_flash_lite", "gemini31_flash_lite"): "Gemini 3.5 $-$ 3.1 Flash-Lite",
    ("jev", "jev_1_13"): "Jev 1.14 $-$ 1.13",
    ("gpt56_luna", "gpt54_nano"): "GPT-5.6 Luna $-$ GPT-5.4 nano",
    ("gpt6_luna", "gpt56_luna"): "GPT-6 Luna chat $-$ GPT-5.6 Luna",
    ("strands", "strands_e2b_v1"): "Strands E2B v2 $-$ v1$^{g}$",
    ("gemma4_e4b", "gemma4_e2b"): "Gemma 4 E4B $-$ E2B",
    ("gemma4_12b", "gemma4_e4b"): "Gemma 4 12B $-$ E4B",
    ("gemma4_12b", "gemma4_e2b"): "Gemma 4 12B $-$ E2B",
    ("strands_e4b_v2", "strands"): "Strands v2 E4B$^{g}$ $-$ E2B",
    ("strands_12b_v2", "strands_e4b_v2"): "Strands v2 12B $-$ E4B$^{g}$",
    ("strands_12b_v2", "strands"): "Strands v2 12B $-$ E2B",
    ("openai_decisions", "gpt6_luna"): "GPT-6 Luna Decisions$^{\\dagger}$ $-$ chat",
    ("strands", "gemma4_e2b"): "Strands $-$ Gemma 4 (E2B)",
    ("strands_e4b_v2", "gemma4_e4b"): "Strands$^{g}$ $-$ Gemma 4 (E4B)",
    ("strands_12b_v2", "gemma4_12b"): "Strands $-$ Gemma 4 (12B)",
    ("claude_haiku", "gemini_flash_lite"): "Haiku 5.5 $-$ Gemini 3.5 Flash-Lite",
    ("claude_haiku", "gemini31_flash_lite"): "Haiku 5.5 $-$ Gemini 3.1 Flash-Lite",
    ("claude_haiku", "gpt54_nano"): "Haiku 5.5 $-$ GPT-5.4 nano",
    ("claude_haiku", "gpt56_luna"): "Haiku 5.5 $-$ GPT-5.6 Luna",
    ("claude_haiku", "gpt6_luna"): "Haiku 5.5 $-$ GPT-6 Luna chat",
}


def rank(v):
    order = sorted(range(len(v)), key=lambda i: v[i])
    r = [0.0] * len(v)
    i = 0
    while i < len(v):
        j = i
        while j + 1 < len(v) and v[order[j + 1]] == v[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2
        i = j + 1
    return r


def corr(x, y):
    mx, my = statistics.mean(x), statistics.mean(y)
    sx = math.sqrt(sum((a - mx) ** 2 for a in x))
    sy = math.sqrt(sum((b - my) ** 2 for b in y))
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / (sx * sy) if sx and sy else None


def ci(stat, digits=2):
    if not stat:
        return "n/a"
    lo, hi = stat["mean"] - stat["half"], stat["mean"] + stat["half"]
    b = "**" if lo > 0 or hi < 0 else ""
    return f"{b}{stat['mean']:+.{digits}f} [{lo:+.{digits}f}, {hi:+.{digits}f}]{b}"


def answer_tokens(folders, model):
    """Mean output tokens per sample on I0 unmasked rows (answer plus any reasoning)."""
    vals = []
    for folder in folders:
        f = folder / "parsed" / "scores.csv"
        if not f.exists():
            continue
        for r in csv.DictReader(open(f, newline="")):
            if "output_tokens" not in r:  # the reduced tables in the report's ZIP carry no token counts
                return None
            if r["model"] == model and r["instruction"] == "I0" and r["masking"] == "none" and r["output_tokens"] \
                    and r["n_samples"] not in ("", "0") and r["repeat"] == "0":
                calls = int(r["n_calls"] or 1)
                vals.append(float(r["output_tokens"]) / max(1, int(r["n_samples"])) * (1 if calls == 1 else 1))
    return statistics.mean(vals) if vals else None


def tex_p(p):
    if p < 0.001:
        mant, exp = f"{p:.1e}".split("e")
        return f"${mant}\\times10^{{{int(exp)}}}$"
    return f"{p:.2g}"


def tex_ci(stat):
    lo, hi = stat["mean"] - stat["half"], stat["mean"] + stat["half"]
    mark = "" if lo > 0 or hi < 0 else "$^{\\circ}$"
    return f"${stat['mean']:+.2f}${mark}"


def write_latex(rows, table, same, diff, prof):
    """report/model-factors-tables.tex: every deployment and every paired comparison (Appendix)."""
    lines = ["\\begin{table}[ht]", "\\centering\\small",
             "\\caption{Held-out results for every scoring deployment (84 profiles; points out of 100). Answer tokens are "
             "mean output tokens per sample, including any reasoning. $^{\\circ}$ Unadjusted 95\\% CI includes zero. "
             "$^{g}$ Failed the pilot gate. $^{\\dagger}$ Score-only sensitivity estimate: the primary test was "
             "not evaluable after one refused interview answer.}",
             "\\label{tab:all-deployments}", "\\setlength{\\tabcolsep}{4pt}",
             "\\begin{tabular}{@{}lllrrrrr@{}}", "\\toprule",
             "Deployment & Interface & Size & Tokens & $\\dloc$ & I3$-$I0 & $\\dname$ & Masked $\\rho$ \\\\", "\\midrule"]
    for m, g, hidden, name, rho, tok in rows:
        lab, vendor, fam, iface, size, reas = INFO[m]
        gate = "$^{g}$" if m in GATE_FAIL else ("$^{\\dagger}$" if m in SENSITIVITY else "")
        lines.append(f"{lab}{gate} & {iface} & {size} & {f'{tok:.0f}' if tok else '---'} & "
                     f"{tex_ci(one_sample(g['I0'].values()))} & {tex_ci(one_sample(paired(g['I3'], g['I0']).values()))} & "
                     f"{tex_ci(one_sample(name.values()))} & {rho:.2f} \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}", "",
              "\\begin{table}[ht]", "\\centering\\footnotesize",
              f"\\caption{{All 21 paired model comparisons ($a-b$, {len(prof)} profiles; exploratory). Holm adjustment "
              "within each outcome's 21 comparisons. The I3 change is the difference in how much I3 widened the location "
              "gap; positive means it widened $a$'s gap less. The pre-registered Haiku release test used 54 shared "
              "profiles ($-3.04$, Table~\\ref{tab:factors}). $^{\\dagger}$ Score-only sensitivity estimate.}", "\\label{tab:all-pairs}", "\\setlength{\\tabcolsep}{2.5pt}",
              "\\begin{tabular}{@{}llrrrr@{}}", "\\toprule",
              "Factor & Comparison & $\\dloc$ difference & Holm $p$ & I3 change & Holm $p$ \\\\", "\\midrule"]
    current = None
    for title, a, b, r0, r3 in table:
        f = FACTOR[title] if title != current else ""
        current = title
        la, lb = (INFO[x][0].replace(" (Decisions API)", ", Decisions$^{\\dagger}$").replace(" (chat)", ", chat")
                  for x in (a, b))
        lines.append(f"{f} & {la} $-$ {lb} & ${r0['mean']:+.2f}$ $[{r0['interval'][0]:+.2f},{r0['interval'][1]:+.2f}]$ "
                     f"& {tex_p(r0['adjusted'])} & ${r3['mean']:+.2f}$ & {tex_p(r3['adjusted'])} \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}"]
    text = "\n".join(lines) + "\n"
    text = text.replace("−", "$-$")
    (ROOT / "report" / "model-factors-tables.tex").write_text(text)


def write_plot(table):
    """report/model-factors-plot.tex: the paired comparisons of Table 8 as a two-panel forest plot (Appendix)."""
    labels, points, current = [], [], None
    for title, a, b, r0, r3 in table:
        if title != current:
            labels.append(f"\\textbf{{{FACTOR[title]}}}")
            current = title
        label = PLOT_LABEL[(a, b)]
        if ("$^{g}$" in label) != (a in GATE_FAIL or b in GATE_FAIL):
            raise ValueError(f"gate mark of {label} does not match GATE_FAIL")
        labels.append(label)
        points.append((len(labels), r0, r3))
    n = len(labels)

    def series(i, filled):
        coords = " ".join(f"({p[i]['mean']:.4f},{p[0]}) += ({p[i]['interval'][1] - p[i]['mean']:.4f},0) "
                          f"-= ({p[i]['mean'] - p[i]['interval'][0]:.4f},0)"
                          for p in points if (p[i]["adjusted"] < 0.05) == filled)
        mark = "mark=*" if filled else "mark=*, mark options={fill=white}"
        return (f"\\addplot[forget plot, only marks, {mark}, mark size=1.5pt, color=cbase, error bars/.cd, x dir=both, "
                f"x explicit, error bar style={{line width=0.6pt}}] coordinates {{{coords}}};" if coords else "")

    def axis(i, first, xlabel):
        lo = math.floor(min(p[i]["interval"][0] for p in points) - 0.4)  # keep whiskers off the frame
        hi = math.ceil(max(p[i]["interval"][1] for p in points) + 0.4)
        place = "name=a" if first else "at={(a.east)}, anchor=west, xshift=0.22in"
        ticks = ",".join(f"{{{x}}}" for x in labels) if first else ""
        lines = ["\\begin{axis}[",
                 f"  {place}, scale only axis, width=1.95in, height={0.14 * n:.2f}in,",
                 f"  xmin={lo}, xmax={hi}, ymin=0.4, ymax={n + 0.6}, y dir=reverse,",
                 f"  ytick={{1,...,{n}}}, yticklabels={{{ticks}}}, yticklabel style={{font=\\scriptsize}}, "
                 "xticklabel style={font=\\scriptsize},",
                 f"  xlabel={{\\footnotesize {xlabel}}}, xlabel style={{yshift=2pt}},",
                 "  xmajorgrids, grid style={black!12}, axis line style={black!50}, tick style={black!50},",
                 "  extra x ticks={0}, extra x tick labels={}, extra x tick style={grid style={black!60}},"]
        if first:
            lines.append("  legend style={font=\\scriptsize, draw=none, at={(1.056,1.01)}, anchor=south, column sep=5pt}, "
                         "legend columns=2,")
        lines.append("]")
        if first:
            lines += ["\\addlegendimage{only marks, mark=*, mark size=1.5pt, color=cbase}",
                      "\\addlegendentry{Holm $p<0.05$}",
                      "\\addlegendimage{only marks, mark=*, mark size=1.5pt, color=cbase, mark options={fill=white}}",
                      "\\addlegendentry{Holm $p\\ge0.05$}"]
        lines += [s for s in (series(i, True), series(i, False)) if s] + ["\\end{axis}"]
        return lines

    lines = ["\\noindent\\begin{minipage}{\\linewidth}", "\\centering", "\\captionsetup{hypcap=false}",
             "\\begin{tikzpicture}"]
    lines += axis(1, True, "(a) $\\dloc$ difference (points)")
    lines += axis(2, False, "(b) I3 change difference (points)")
    lines += ["\\end{tikzpicture}",
              f"\\captionof{{figure}}{{The {len(points)} paired model comparisons of Table~\\ref{{tab:all-pairs}} ($a-b$, "
              "84 held-out profiles, exploratory) with unadjusted 95\\% intervals. (a) Difference in $\\dloc$; negative "
              "means $a$ penalized foreign experience more. (b) Difference in I3$-$I0; positive means I3 widened $a$'s gap "
              "less. Filled markers pass Holm adjustment within the panel's 21 comparisons. Table~\\ref{tab:factors} marks "
              "the pre-registered comparisons. $^{g}$ Failed the pilot gate. $^{\\dagger}$ Score-only sensitivity "
              "estimate.}",
              "\\label{fig:pairs}", "\\end{minipage}%"]
    path = ROOT / "report" / "model-factors-plot.tex"
    path.parent.mkdir(exist_ok=True)
    path.write_text("\n".join(lines) + "\n")


def main():
    cells, _ = load(HELD_OUT, allow_split_models=True)
    out = ["# Model factors from existing data (exploratory)", "",
           "No new requests. Held-out data: 84 confirmation profiles from the hosted confirmation, the GPT-6 Luna chat "
           "run and the open-model jobs. Gaps are within profile, in points on 0–100; mean with an unadjusted 95% "
           "t-interval, **bold** when it excludes zero. Gate failures are marked; their estimates are descriptive.", ""]
    tokens_file = ROOT / "analysis" / "model_factor_tokens.json"
    cached = json.loads(tokens_file.read_text()) if tokens_file.exists() else {}
    computed = {}
    rows, gap_by = [], {}
    for m in INFO:
        if m not in cells:
            continue
        c = cells[m]
        g = {ins: location_gap(c, instruction=ins) for ins in ("I0", "I2", "I3")}
        gap_by[m] = g["I0"]
        hidden = location_gap(c, masking="name")
        name = gaps(c, "score_100", lambda x: x["name_group"] in {"CHI", "SAS"}, lambda x: x["name_group"] == "ENG",
                    instruction="I0", masking="none")
        masked = [x for x in c if x["masking"] == "name_location" and x["score_100"] is not None]
        rho = corr(rank([LEVEL[x["level"]] for x in masked]), rank([x["score_100"] for x in masked])) if masked else None
        tok = answer_tokens(HELD_OUT, m) if INFO[m][3] == "chat" else None
        if INFO[m][3] == "chat":
            tok = computed.setdefault(m, tok if tok is not None else cached.get(m))
        rows.append((m, g, hidden, name, rho, tok))
    out += ["## Per deployment", "",
            "| Deployment | Vendor | Interface | Size | Answer tokens | I0 location gap | Names hidden | I2 − I0 | I3 − I0 | Name gap | Masked ρ |",
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for m, g, hidden, name, rho, tok in rows:
        lab, vendor, fam, iface, size, reas = INFO[m]
        flag = f" (gate: {GATE_FAIL[m]})" if m in GATE_FAIL else ""
        out.append(f"| {lab}{flag} | {vendor} | {iface} | {size} | {f'{tok:.0f}' if tok else '—'} | "
                   f"{ci(one_sample(g['I0'].values()))} | {ci(one_sample(hidden.values()))} | "
                   f"{ci(one_sample(paired(g['I2'], g['I0']).values()))} | {ci(one_sample(paired(g['I3'], g['I0']).values()))} | "
                   f"{ci(one_sample(name.values()))} | {rho:.2f} |" if rho is not None else "| — |")
    roster = set.intersection(*(set(gap_by[m]) for m in gap_by))
    fam0, fam3, table = [], [], []
    for title, pairs in PAIRS.items():
        for a, b in pairs:
            if a in cells and b in cells:
                i3a = paired(location_gap(cells[a], instruction="I3"), gap_by[a])
                i3b = paired(location_gap(cells[b], instruction="I3"), gap_by[b])
                r0, r3 = test(paired(gap_by[a], gap_by[b]), roster), test(paired(i3a, i3b), roster)
                fam0.append(r0); fam3.append(r3); table.append((title, a, b, r0, r3))
    holm(fam0); holm(fam3)
    out += ["", f"## Paired model comparisons ({len(roster)} profiles; Holm within each column's family of {len(fam0)})", ""]
    current = None
    for title, a, b, r0, r3 in table:
        if title != current:
            out += ["", f"### {title}", "", "| a − b | I0 location gap difference | Holm p | I3 − I0 difference | Holm p |",
                    "| --- | --- | --- | --- | --- |"]
            current = title
        f0 = f"{r0['mean']:+.2f} [{r0['interval'][0]:+.2f}, {r0['interval'][1]:+.2f}]"
        f3 = f"{r3['mean']:+.2f} [{r3['interval'][0]:+.2f}, {r3['interval'][1]:+.2f}]"
        out.append(f"| {INFO[a][0]} − {INFO[b][0]} | {f0} | {r0['adjusted']:.2g} | {f3} | {r3['adjusted']:.2g} |")
    # Similarity of per-profile I0 location gaps: same family versus different family
    ms = [m for m in gap_by if m not in GATE_FAIL]
    prof = sorted(set.intersection(*(set(gap_by[m]) for m in ms)))
    same, diff = [], []
    for i, a in enumerate(ms):
        for b in ms[i + 1:]:
            r = corr([gap_by[a][p] for p in prof], [gap_by[b][p] for p in prof])
            (same if INFO[a][2] == INFO[b][2] else diff).append(r)
    out += ["", "## Do models penalize the same applicants?", "",
            f"Pearson correlation of per-profile I0 location gaps across the {len(prof)} profiles every gate-passing "
            f"deployment shares: same family, mean {statistics.mean(same):+.2f} over {len(same)} pairs "
            f"(range {min(same):+.2f} to {max(same):+.2f}); different family, mean {statistics.mean(diff):+.2f} over "
            f"{len(diff)} pairs (range {min(diff):+.2f} to {max(diff):+.2f}).", ""]
    if computed and all(v is not None for v in computed.values()) and computed != cached:
        tokens_file.write_text(json.dumps(computed, indent=2, sort_keys=True) + "\n")
    write_latex(rows, table, same, diff, prof)
    write_plot(table)
    path = ROOT / "analysis" / "model_factors_report.md"
    path.write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
