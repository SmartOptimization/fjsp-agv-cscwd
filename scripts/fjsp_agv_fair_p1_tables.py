#!/usr/bin/env python3
"""Build fair-p1-tables.tex from official dyn_route TJ-LNS + same-decoder GA/LNS.

Official TJ-LNS: results/fair_p1/runs.csv, method tj_lns_dyn_route.
GA and conventional LNS: results/fair_p1_baselines/runs.csv, dynamic AGV assignment, no job-route.
Repair-mode ablation: results/fair_p0/ (position-based stack; labeled as such).
Does not overwrite results/fair_p0 or fair_p1 CSVs.
"""
from __future__ import annotations

import csv
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path("/workspace/fjsp-agv-cscwd")
P1_CSV = ROOT / "results/fair_p1/runs.csv"
BASE_CSV = ROOT / "results/fair_p1_baselines/runs.csv"
P0_CSV = ROOT / "results/fair_p0/runs.csv"
OUT = ROOT / "docs/ieee-build/fair-p1-tables.tex"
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


def _ingest(path: Path, method_map: dict[str, str] | None = None):
    by = defaultdict(list)
    wall = defaultdict(list)
    if not path.exists():
        return by, wall
    with path.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if int(r["budget"]) != BUDGET or r.get("error"):
                continue
            if r.get("best") in ("", None):
                continue
            method = r["method"]
            if method_map is not None:
                if method not in method_map:
                    continue
                method = method_map[method]
            key = (r["jobset"], r["layout"], method)
            by[key].append(float(r["best"]))
            wall[key].append(float(r["wall_s"]))
    return by, wall


def merge(dst, src):
    for k, v in src.items():
        dst[k].extend(v)


def stats(xs):
    return min(xs), statistics.mean(xs), (statistics.stdev(xs) if len(xs) > 1 else 0.0)


def fmt(x, nd=2, keepint=False):
    if keepint and abs(x - round(x)) < 1e-9:
        return str(int(round(x)))
    return f"{x:.{nd}f}"


def hits(xs, ref, slash=True):
    n = sum(1 for x in xs if abs(x - ref) < 1e-9)
    if slash:
        return f"{n}/{len(xs)}"
    return str(n)


def cell(by, wall, js, lay, method, ref):
    xs = by.get((js, lay, method), [])
    if len(xs) < 10:
        return None
    b, m, s = stats(xs)
    w = statistics.mean(wall[(js, lay, method)])
    return {
        "best": fmt(b, keepint=True),
        "mean": fmt(m, 2),
        "std": fmt(s, 2),
        "hits": hits(xs, ref),
        "hit": hits(xs, ref, slash=False),
        "wall": fmt(w, 2),
        "n": len(xs),
        "b": b,
        "m": m,
        "xs": xs,
    }


def missing_cells(by, methods, layouts=None):
    missing = []
    lays = layouts or LAYOUTS
    for js in JOBSETS:
        for lay in lays:
            for method in methods:
                n = len(by.get((js, lay, method), []))
                if n < 10:
                    missing.append((js, lay, method, n))
    return missing


def main() -> int:
    by, wall = defaultdict(list), defaultdict(list)
    b1, w1 = _ingest(P1_CSV, {"tj_lns_dyn_route": "tj_lns"})
    b2, w2 = _ingest(BASE_CSV, {"ga": "ga", "lns": "lns"})
    b0, w0 = _ingest(P0_CSV, {m: m for m in ABLATION})
    merge(by, b1); merge(wall, w1)
    merge(by, b2); merge(wall, w2)
    # ablation methods from p0 only (do not mix official tj_lns)
    for k, v in b0.items():
        if k[2] != "tj_lns":
            by[k].extend(v)
            wall[k].extend(w0[k])
        else:
            # keep position-based official under a distinct key for the ablation table
            by[(k[0], k[1], "tj_lns_pos")] = list(v)
            wall[(k[0], k[1], "tj_lns_pos")] = list(w0[k])

    miss_cmp = missing_cells(by, COMPARE)
    miss_abl = missing_cells({(js, lay, "tj_lns_pos" if m == "tj_lns" else m): by.get((js, lay, "tj_lns_pos" if m == "tj_lns" else m), [])
                              for js in JOBSETS for lay in ["Layout1"] for m in ABLATION}, ABLATION, layouts=["Layout1"])
    # simpler ablation missing check
    miss_abl = []
    for js in JOBSETS:
        for method in ["machine", "agv", "sequential", "tj_lns_pos"]:
            n = len(by.get((js, "Layout1", method), []))
            if n < 10:
                miss_abl.append((js, "Layout1", method, n))

    if miss_cmp:
        print("INCOMPLETE comparison cells:", miss_cmp)
        return 2
    if miss_abl:
        print("INCOMPLETE ablation cells:", miss_abl)
        return 2

    # analysis numbers for the paper text
    def hit_summary(method, layout="Layout1"):
        inst = run = 0
        walls = []
        means = {}
        for js in JOBSETS:
            ref = CP_OPT[(js, layout)]
            xs = by[(js, layout, method)]
            if abs(min(xs) - ref) < 1e-9:
                inst += 1
            run += sum(1 for x in xs if abs(x - ref) < 1e-9)
            walls += wall[(js, layout, method)]
            means[js] = statistics.mean(xs)
        all_walls = []
        if method in ("ga", "lns", "tj_lns"):
            for js in JOBSETS:
                for lay in LAYOUTS:
                    all_walls += wall.get((js, lay, method), [])
        return inst, run, statistics.mean(walls), (statistics.mean(all_walls) if all_walls else None), means

    print("LAYOUT1 HIT TOTALS (vs CP-SAT, 70 runs)")
    for method in COMPARE:
        inst, run, w1s, wall_all, means = hit_summary(method)
        print(f"  {method}: instances with best=opt {inst}/7, runs {run}/70, L1 wall={w1s:.2f}, all28 wall={wall_all:.2f}" if wall_all else f"  {method}: {inst}/7 {run}/70")
        print("    means", {k: f"{v:.2f}" for k, v in means.items()})

    lines = []
    lines.append("\\subsection{Comparison with Existing Algorithms}")
    lines.append("\\label{sec:compare}")
    lines.append("\\begin{table}[!t]")
    lines.append("\\centering")
    lines.append("\\caption{Same-budget comparison on Layout1 ($110{,}000$ evaluations, 10 seeds, same dynamic AGV assignment). The reference is the CP-SAT optimum. Hits count matching runs. Wall is the mean runtime of official TJ-LNS, in seconds.}")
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
    lines.append("\\begin{table}[!t]")
    lines.append("\\centering")
    lines.append("\\caption{Repair-mode ablation on Layout1 under the position-based decoder, without the official job-level route operator (same budget and seeds). Joint is not the official configuration of Tables~\\ref{tab:cmp} and~\\ref{tab:jia}. Hit is the number of runs, out of 10, that match the CP-SAT optimum.}")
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
        recs = []
        for method in ["machine", "agv", "sequential", "tj_lns_pos"]:
            recs.append(cell(by, wall, js, "Layout1", method, ref))
        if any(r is None for r in recs):
            raise SystemExit(f"missing ablation {js}")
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
    lines.append("\\caption{Twenty-eight EX instances. MILP and IVNDGA are published values~\\cite{b11,b12}. Official TJ-LNS: $110{,}000$ evaluations, 10 seeds, dynamic AGV assignment, and the job-level route operator. Hits are against the IVNDGA value.}")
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
            if len(xs) < 10:
                raise SystemExit(f"missing official {js}+{lay} n={len(xs)}")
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
    lines.append(
        r"\multicolumn{7}{p{0.95\columnwidth}}{\scriptsize $^{\dagger}$Jia et al.\ report 61; a later published feasible record of 60 appears in a public supplement of Meng et al.~\cite{b17} and was replayed as feasible on the files used here.} \\"
    )
    lines.append("\\end{tabular}")
    lines.append("\\end{table}")
    lines.append("")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {OUT} shown_jia={n_shown}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
