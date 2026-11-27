#!/usr/bin/env python3
"""Build compact fair-p0-tables.tex from results/fair_p0/runs.csv (budget 110000 only)."""
from __future__ import annotations

import csv
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path("/workspace/fjsp-agv-cscwd")
CSV_PATH = ROOT / "results/fair_p0/runs.csv"
OUT = ROOT / "docs/ieee-build/fair-p0-tables.tex"
ANALYSIS = ROOT / "results/fair_p0/analysis.txt"
BUDGET = 110000
JOBSETS = ["Jobset01", "Jobset02", "Jobset04", "Jobset05", "Jobset07", "Jobset08", "Jobset09"]
LAYOUTS = ["Layout1", "Layout2", "Layout3", "Layout4"]
COMPARE = ["ga", "lns", "tj_lns"]
ABLATION = ["machine", "agv", "sequential", "tj_lns"]
JS_SHORT = {j: j.replace("Jobset0", "J") for j in JOBSETS}
CP_OPT = {
    ("Jobset01", "Layout1"): 70,
    ("Jobset02", "Layout1"): 74,
    ("Jobset04", "Layout1"): 72,
    ("Jobset05", "Layout1"): 59,
    ("Jobset07", "Layout1"): 81,
    ("Jobset08", "Layout1"): 91,
    ("Jobset09", "Layout1"): 82,
}
JIA = {
    ("Jobset01", "Layout1"): 70, ("Jobset02", "Layout1"): 74, ("Jobset04", "Layout1"): 72,
    ("Jobset05", "Layout1"): 59, ("Jobset07", "Layout1"): 81, ("Jobset08", "Layout1"): 91,
    ("Jobset09", "Layout1"): 82,
    ("Jobset01", "Layout2"): 56, ("Jobset02", "Layout2"): 61, ("Jobset04", "Layout2"): 56,
    ("Jobset05", "Layout2"): 47, ("Jobset07", "Layout2"): 61, ("Jobset08", "Layout2"): 80,
    ("Jobset09", "Layout2"): 69,
    ("Jobset01", "Layout3"): 62, ("Jobset02", "Layout3"): 67, ("Jobset04", "Layout3"): 61,
    ("Jobset05", "Layout3"): 52, ("Jobset07", "Layout3"): 66, ("Jobset08", "Layout3"): 84,
    ("Jobset09", "Layout3"): 73,
    ("Jobset01", "Layout4"): 78, ("Jobset02", "Layout4"): 84, ("Jobset04", "Layout4"): 80,
    ("Jobset05", "Layout4"): 64, ("Jobset07", "Layout4"): 94, ("Jobset08", "Layout4"): 101,
    ("Jobset09", "Layout4"): 87,
}
MILP = {
    ("Jobset01", "Layout1"): 70, ("Jobset05", "Layout1"): 59,
    ("Jobset01", "Layout2"): 56, ("Jobset02", "Layout2"): 61, ("Jobset05", "Layout2"): 47,
    ("Jobset09", "Layout2"): 69, ("Jobset01", "Layout3"): 62, ("Jobset05", "Layout3"): 52,
    ("Jobset01", "Layout4"): 78, ("Jobset05", "Layout4"): 64,
}


def collect(rows):
    by = defaultdict(list)
    wall = defaultdict(list)
    for r in rows:
        if int(r["budget"]) != BUDGET or r.get("error"):
            continue
        if r.get("best") in ("", None):
            continue
        key = (r["jobset"], r["layout"], r["method"])
        by[key].append(float(r["best"]))
        wall[key].append(float(r["wall_s"]))
    return by, wall


def stats(xs):
    return min(xs), statistics.mean(xs), (statistics.stdev(xs) if len(xs) > 1 else 0.0)


def fmt(x, nd=2, keepint=False):
    if keepint and abs(x - round(x)) < 1e-9:
        return str(int(round(x)))
    return f"{x:.{nd}f}"


def hits(xs, ref, slash=True):
    if ref is None:
        return "---" if not slash else f"---/{len(xs)}"
    n = sum(1 for x in xs if abs(x - ref) < 1e-9)
    if slash:
        return f"{n}/{len(xs)}"
    return str(n)


def missing_cells(by):
    missing = []
    for js in JOBSETS:
        for method in COMPARE + ["machine", "agv", "sequential"]:
            n = len(by.get((js, "Layout1", method), []))
            if n < 10:
                missing.append((js, "Layout1", method, n))
        for lay in LAYOUTS:
            if lay == "Layout1":
                continue
            for method in COMPARE:
                n = len(by.get((js, lay, method), []))
                if n < 10:
                    missing.append((js, lay, method, n))
    return missing


def analysis_text(by, wall, missing):
    lines = []
    # Layout1 hit totals
    lines.append("LAYOUT1 HIT TOTALS (vs CP-SAT, 70 runs = 7 inst x 10 seeds)")
    for method in COMPARE:
        tot = 0
        n = 0
        opt_inst = 0
        for js in JOBSETS:
            xs = by.get((js, "Layout1", method), [])
            ref = CP_OPT[(js, "Layout1")]
            if not xs:
                continue
            h = sum(1 for x in xs if abs(x - ref) < 1e-9)
            tot += h
            n += len(xs)
            if min(xs) <= ref + 1e-9:
                opt_inst += 1
        lines.append(f"  {method}: instances with best=opt {opt_inst}/7, runs {tot}/{n}")
    lines.append("")
    lines.append("LAYOUT1 MEAN WINS (lower mean better) among GA/LNS/TJ-LNS")
    for js in JOBSETS:
        means = {}
        for method in COMPARE:
            xs = by.get((js, "Layout1", method), [])
            if xs:
                means[method] = statistics.mean(xs)
        if means:
            win = min(means, key=means.get)
            lines.append(f"  {js}: " + ", ".join(f"{k}={v:.2f}" for k,v in means.items()) + f"  winner={win}")
    lines.append("")
    lines.append("ABLATION: modes that reach CP-SAT opt")
    for js in JOBSETS:
        ref = CP_OPT[(js, "Layout1")]
        reached = []
        for method in ABLATION:
            xs = by.get((js, "Layout1", method), [])
            if xs and min(xs) <= ref + 1e-9:
                reached.append(f"{method}({sum(1 for x in xs if abs(x-ref)<1e-9)}/10)")
        lines.append(f"  {js} opt={ref}: " + (", ".join(reached) if reached else "none"))
    lines.append("")
    # 28 vs Jia for tj_lns
    match = 0
    better = 0
    worse = 0
    complete = 0
    details = []
    for lay in LAYOUTS:
        for js in JOBSETS:
            xs = by.get((js, lay, "tj_lns"), [])
            if len(xs) < 10:
                continue
            complete += 1
            jia = JIA[(js, lay)]
            b = min(xs)
            if abs(b - jia) < 1e-9:
                match += 1
            elif b < jia - 1e-9:
                better += 1
            else:
                worse += 1
            details.append((js, lay, b, statistics.mean(xs), jia, b - jia))
    lines.append(f"TJ-LNS vs IVNDGA on completed 10-seed instances: {complete}/28")
    lines.append(f"  best equals IVNDGA: {match}")
    lines.append(f"  best better: {better}")
    lines.append(f"  best worse: {worse}")
    if worse:
        lines.append("  worse instances:")
        for js, lay, b, m, jia, d in details:
            if d > 1e-9:
                lines.append(f"    {js}+{lay}: best={b:.0f} mean={m:.2f} jia={jia} delta={d:+.0f}")
    lines.append("")
    # wall
    lines.append("MEAN WALL (s) over all completed 110k rows of each method:")
    for method in COMPARE + ["machine", "agv", "sequential"]:
        xs = [w for (js, lay, m), ws in wall.items() if m == method for w in ws]
        if xs:
            lines.append(f"  {method}: n={len(xs)} mean={statistics.mean(xs):.2f} total={sum(xs):.1f}")
    if missing:
        lines.append("")
        lines.append("MISSING: " + ", ".join(f"{a}+{b}/{c}={d}" for a,b,c,d in missing))
    return "\n".join(lines) + "\n"


def cell(by, wall, js, lay, method, ref, with_wall=False):
    xs = by.get((js, lay, method), [])
    if len(xs) < 1:
        return None
    b, m, s = stats(xs)
    rec = {
        "best": fmt(b, keepint=True),
        "mean": fmt(m, 2),
        "std": fmt(s, 2),
        "hits": hits(xs, ref, slash=True),
        "hit": hits(xs, ref, slash=False),
        "n": len(xs),
        "wall": fmt(statistics.mean(wall[(js, lay, method)]), 2) if wall.get((js, lay, method)) else "---",
    }
    return rec


def main() -> int:
    rows = list(csv.DictReader(CSV_PATH.open(newline="", encoding="utf-8")))
    by, wall = collect(rows)
    missing = missing_cells(by)
    ANALYSIS.write_text(analysis_text(by, wall, missing), encoding="utf-8")
    print(ANALYSIS.read_text())

    lines = []
    lines.append("\\subsection{Comparison with Existing Algorithms}")
    lines.append("\\label{sec:compare}")
    lines.append("Table~\\ref{tab:cmp} reports a same-budget comparison on the seven Layout1 instances.")
    lines.append("The reference column is the CP-SAT optimum of Table~\\ref{tab:cp}.")
    lines.append("\\begin{table}[!t]")
    lines.append("\\centering")
    lines.append("\\caption{Same-budget comparison on Layout1 ($110{,}000$ evaluations, 10 seeds). The reference is the CP-SAT optimum. Hits count runs that match it. Wall is the mean runtime of TJ-LNS, in seconds; mean runtimes of GA and LNS are given in the text.}")
    lines.append("\\label{tab:cmp}")
    lines.append("\\scriptsize")
    lines.append("\\setlength{\\tabcolsep}{1.6pt}")
    lines.append("\\begin{tabular}{lr rrr rrr rrr r}")
    lines.append("\\toprule")
    lines.append(" &  & \\multicolumn{3}{c}{GA} & \\multicolumn{3}{c}{LNS} & \\multicolumn{3}{c}{TJ-LNS} & \\\\")
    lines.append("\\cmidrule(lr){3-5}\\cmidrule(lr){6-8}\\cmidrule(lr){9-11}")
    lines.append("Inst. & Ref. & Best & Mean & Hits & Best & Mean & Hits & Best & Mean & Hits & Wall \\\\")
    lines.append("\\midrule")
    for js in JOBSETS:
        ref = CP_OPT[(js, "Layout1")]
        recs = [cell(by, wall, js, "Layout1", method, ref) for method in COMPARE]
        if any(r is None for r in recs):
            continue
        ga, lns, tj = recs
        lines.append(
            f"{JS_SHORT[js]} & {ref} & {ga['best']} & {ga['mean']} & {ga['hits']} & "
            f"{lns['best']} & {lns['mean']} & {lns['hits']} & "
            f"{tj['best']} & {tj['mean']} & {tj['hits']} & {tj['wall']} \\\\"
        )
    lines.append("\\bottomrule")
    lines.append("\\end{tabular}")
    lines.append("\\end{table}")
    lines.append("")

    lines.append("\\subsection{Ablation Study}")
    lines.append("Table~\\ref{tab:abl} compares the four repair modes inside the TJ-LNS framework.")
    lines.append("\\begin{table}[!t]")
    lines.append("\\centering")
    lines.append("\\caption{Repair-mode ablation on Layout1 (same budget and seeds as Table~\\ref{tab:cmp}). Joint repair is TJ-LNS. Hit is the number of runs, out of 10, that match the CP-SAT optimum.}")
    lines.append("\\label{tab:abl}")
    lines.append("\\scriptsize")
    lines.append("\\setlength{\\tabcolsep}{2.0pt}")
    lines.append("\\resizebox{\\columnwidth}{!}{%")
    lines.append("\\begin{tabular}{lr rrr rrr rrr rrr}")
    lines.append("\\toprule")
    lines.append(" &  & \\multicolumn{3}{c}{Mach.} & \\multicolumn{3}{c}{AGV} & \\multicolumn{3}{c}{Seq.} & \\multicolumn{3}{c}{Joint} \\\\")
    lines.append("\\cmidrule(lr){3-5}\\cmidrule(lr){6-8}\\cmidrule(lr){9-11}\\cmidrule(lr){12-14}")
    lines.append("Inst. & Ref. & Best & Mean & Hit & Best & Mean & Hit & Best & Mean & Hit & Best & Mean & Hit \\\\")
    lines.append("\\midrule")
    for js in JOBSETS:
        ref = CP_OPT[(js, "Layout1")]
        recs = [cell(by, wall, js, "Layout1", method, ref) for method in ABLATION]
        if any(r is None for r in recs):
            continue
        parts = [JS_SHORT[js], str(ref)]
        for rec in recs:
            parts += [rec["best"], rec["mean"], rec["hit"]]
        lines.append(" & ".join(parts) + " \\\\")
    lines.append("\\bottomrule")
    lines.append("\\end{tabular}")
    lines.append("}")
    lines.append("\\end{table}")
    lines.append("")

    lines.append("\\subsection{Results on 28 Instances}")
    lines.append("\\begin{table}[!t]")
    lines.append("\\centering")
    lines.append("\\caption{Twenty-eight EX instances. MILP and IVNDGA are published values~\\cite{b11,b12}. TJ-LNS uses $110{,}000$ evaluations and 10 seeds. Hits are counted against the IVNDGA value.}")
    lines.append("\\label{tab:jia}")
    lines.append("\\scriptsize")
    lines.append("\\setlength{\\tabcolsep}{2.6pt}")
    lines.append("\\begin{tabular}{lrrrrrr}")
    lines.append("\\toprule")
    lines.append("Inst. & MILP & IVNDGA & Best & Mean & Std & Hits \\\\")
    lines.append("\\midrule")

    def exname(js, lay):
        return f"EX{js[-1]}{lay[-1]}"

    n_shown = 0
    for lay in LAYOUTS:
        for js in JOBSETS:
            xs = by.get((js, lay, "tj_lns"), [])
            if len(xs) < 1:
                continue
            b, m, s = stats(xs)
            milp = MILP.get((js, lay))
            milp_s = str(milp) if milp is not None else "---"
            jia = JIA[(js, lay)]
            jia_s = f"{jia}$^{{\\dagger}}$" if (js, lay) == ("Jobset07", "Layout2") else str(jia)
            lines.append(
                f"{exname(js, lay)} & {milp_s} & {jia_s} & {fmt(b, keepint=True)} & {fmt(m, 2)} & {fmt(s, 2)} & {hits(xs, jia)} \\\\"
            )
            n_shown += 1
    lines.append("\\bottomrule")
    lines.append(r"\multicolumn{7}{p{0.95\columnwidth}}{\scriptsize $^{\dagger}$Jia et al.\ report 61; a later published feasible record of 60 appears in a public supplement of Meng et al.~\cite{b17} and was replayed as feasible on the files used here.} \\")
    lines.append("\\end{tabular}")
    lines.append("\\end{table}")
    lines.append("Table~\\ref{tab:jia} reports TJ-LNS on all 28 EX instances beside the published IVNDGA values of Jia et al.~\\cite{b12}")
    lines.append("and, where a number appears in their Table~6, the MILP of Homayouni and Fontes~\\cite{b11}.")
    lines.append("A dash in the MILP column means that table reported no valid solution.")
    lines.append("Hits are counted against the IVNDGA value, which on Layouts 2--4 is a published reference and not a certificate obtained here.")
    lines.append("")
    if missing:
        lines.append("% incomplete cells: " + ", ".join(f"{a}+{b}/{c}={d}" for a, b, c, d in missing))
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {OUT} shown_jia={n_shown} missing={len(missing)}")
    return 0 if not missing else 2


if __name__ == "__main__":
    raise SystemExit(main())
