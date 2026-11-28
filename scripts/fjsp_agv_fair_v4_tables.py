#!/usr/bin/env python3
"""Build Tables I--III and a discussion snippet for the v4 paper.

V1: results/fair_p0/          method tj_lns          (position, no job-route)
V2: results/fair_v4/          method tr_lns_dyn      (dynamic, no job-route)
V3: results/fair_p1_ablation/ method tr_lns_route_pos (position + job-route)
V4: results/fair_v4/          method tr_lns          (dynamic + job-route, proposed)
GA/LNS: results/fair_v4_baselines/ methods ga, lns   (dynamic, no job-route)

Does not overwrite any CSV.
"""
from __future__ import annotations

import csv
import statistics
from collections import defaultdict
from pathlib import Path

from scipy.stats import wilcoxon

ROOT = Path("/workspace/fjsp-agv-cscwd")
OUT = ROOT / "docs/ieee-build/fair-v4-tables.tex"
SUM = ROOT / "results/fair_v4/summary.md"
BUDGET = 110000
JOBSETS = ["Jobset01", "Jobset02", "Jobset04", "Jobset05", "Jobset07", "Jobset08", "Jobset09"]
LAYOUTS = ["Layout1", "Layout2", "Layout3", "Layout4"]
JS_SHORT = {j: j.replace("Jobset0", "J") for j in JOBSETS}
INSTANCES = [(js, lay) for lay in LAYOUTS for js in JOBSETS]
CP_OPT = {
    ("Jobset01", "Layout1"): 70, ("Jobset02", "Layout1"): 74, ("Jobset04", "Layout1"): 72,
    ("Jobset05", "Layout1"): 59, ("Jobset07", "Layout1"): 81, ("Jobset08", "Layout1"): 91,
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


def ingest(path: Path, method_map: dict[str, str], budget: int = BUDGET):
    by, wall = defaultdict(list), defaultdict(list)
    if not path.exists():
        raise SystemExit(f"missing {path}")
    with path.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if int(float(r["budget"])) != budget or r.get("error"):
                continue
            if r.get("best") in ("", None):
                continue
            if r["method"] not in method_map:
                continue
            method = method_map[r["method"]]
            key = (r["jobset"], r["layout"], method)
            by[key].append(float(r["best"]))
            wall[key].append(float(r["wall_s"]))
    return by, wall


def require(by, method, n=10):
    missing = []
    for js, lay in INSTANCES:
        xs = by.get((js, lay, method), [])
        if len(xs) != n:
            missing.append((js, lay, method, len(xs)))
    if missing:
        raise SystemExit(f"incomplete cells: {missing[:8]} ... n={len(missing)}")


def stats(xs):
    return min(xs), statistics.mean(xs), (statistics.stdev(xs) if len(xs) > 1 else 0.0)


def fmt(x, nd=2, keepint=False):
    if keepint and abs(x - round(x)) < 1e-9:
        return str(int(round(x)))
    return f"{x:.{nd}f}"


def rpd_pack(by, method, refs, ex72_60=False):
    bests, means, stds = [], [], []
    nb = nt = nw = 0
    for js, lay in INSTANCES:
        ref = refs[(js, lay)]
        if ex72_60 and js == "Jobset07" and lay == "Layout2":
            ref = 60
        xs = by[(js, lay, method)]
        b, m, s = stats(xs)
        bests.append((b - ref) / ref * 100)
        means.append((m - ref) / ref * 100)
        stds.append(s)
        if b < ref - 1e-12:
            nb += 1
        elif abs(b - ref) <= 1e-12:
            nt += 1
        else:
            nw += 1
    return {
        "best_rpd": statistics.mean(bests),
        "mean_rpd": statistics.mean(means),
        "mean_std": statistics.mean(stds),
        "better": nb, "tie": nt, "worse": nw,
        "best_rpds": bests, "mean_rpds": means,
    }


def layout_rpd(by, method, layout, refs=JIA):
    bests, means = [], []
    for js in JOBSETS:
        ref = refs[(js, layout)]
        xs = by[(js, layout, method)]
        b, m, _ = stats(xs)
        bests.append((b - ref) / ref * 100)
        means.append((m - ref) / ref * 100)
    return statistics.mean(bests), statistics.mean(means)


def l1_hits(by, method):
    inst = hits = 0
    bests = {}
    for js in JOBSETS:
        ref = CP_OPT[(js, "Layout1")]
        xs = by[(js, "Layout1", method)]
        b = min(xs)
        bests[js] = b
        inst += int(abs(b - ref) <= 1e-12)
        hits += sum(1 for x in xs if abs(x - ref) <= 1e-12)
    return inst, hits, bests


def mean_wall(wall, method, layout=None):
    xs = []
    for js, lay in INSTANCES:
        if layout and lay != layout:
            continue
        xs.extend(wall[(js, lay, method)])
    return statistics.mean(xs) if xs else float("nan")


def jia_hits_count(by, method):
    return sum(
        sum(1 for x in by[(js, lay, method)] if abs(x - JIA[(js, lay)]) <= 1e-12)
        for js, lay in INSTANCES
    )


def pairwise_vs(by, a, b):
    """Per-instance mean and best comparisons of a versus b (28 instances)."""
    mean_a = [statistics.mean(by[(js, lay, a)]) for js, lay in INSTANCES]
    mean_b = [statistics.mean(by[(js, lay, b)]) for js, lay in INSTANCES]
    best_a = [min(by[(js, lay, a)]) for js, lay in INSTANCES]
    best_b = [min(by[(js, lay, b)]) for js, lay in INSTANCES]

    def cmp(xs, ys):
        better = sum(1 for x, y in zip(xs, ys) if x < y - 1e-12)
        tie = sum(1 for x, y in zip(xs, ys) if abs(x - y) <= 1e-12)
        worse = 28 - better - tie
        return better, tie, worse

    def wtest(xs, ys):
        d = [x - y for x, y in zip(xs, ys)]
        if all(abs(v) <= 1e-12 for v in d):
            return float("nan")
        # alternative: xs < ys  =>  differences xs-ys are negative
        try:
            res = wilcoxon(d, alternative="less", zero_method="wilcox")
            return float(res.pvalue)
        except ValueError:
            return float("nan")

    return {
        "mean": cmp(mean_a, mean_b) + (wtest(mean_a, mean_b),),
        "best": cmp(best_a, best_b) + (wtest(best_a, best_b),),
    }


def main() -> int:
    by, wall = defaultdict(list), defaultdict(list)
    srcs = [
        (ROOT / "results/fair_p0/runs.csv", {"tj_lns": "V1"}),
        (ROOT / "results/fair_v4/runs.csv", {"tr_lns_dyn": "V2", "tr_lns": "V4"}),
        (ROOT / "results/fair_p1_ablation/runs.csv", {"tr_lns_route_pos": "V3"}),
        (ROOT / "results/fair_v4_baselines/runs.csv", {"ga": "ga", "lns": "lns"}),
    ]
    for path, mmap in srcs:
        b, w = ingest(path, mmap)
        for k, v in b.items():
            by[k].extend(v)
        for k, v in w.items():
            wall[k].extend(v)
    for m in ("V1", "V2", "V3", "V4", "ga", "lns"):
        require(by, m)

    packs = {m: rpd_pack(by, m, JIA) for m in ("V1", "V2", "V3", "V4", "ga", "lns")}
    packs60 = {m: rpd_pack(by, m, JIA, ex72_60=True) for m in ("V1", "V2", "V3", "V4", "ga", "lns")}
    l1 = {m: l1_hits(by, m) for m in ("V1", "V2", "V3", "V4", "ga", "lns")}

    def pct(x):
        return f"{x:.2f}"

    # ---- Table I: Layout1 GA / LNS / TR-LNS ----
    lines = []
    lines.append("\\subsection{Comparison with Existing Algorithms}")
    lines.append("\\label{sec:compare}")
    lines.append("\\begin{table}[!t]")
    lines.append("\\centering")
    lines.append(
        "\\caption{Same-budget comparison on Layout1 ($110{,}000$ evaluations, 10 seeds, same earliest-delivery decoder). "
        "The reference is the CP-SAT optimum. Hits count matching runs. Wall is the mean runtime of TR-LNS, in seconds.}"
    )
    lines.append("\\label{tab:cmp}")
    lines.append("\\scriptsize")
    lines.append("\\setlength{\\tabcolsep}{1.6pt}")
    lines.append("\\begin{tabular}{lr rrr rrr rrr r}")
    lines.append("\\toprule")
    lines.append(" &  & \\multicolumn{3}{c}{GA} & \\multicolumn{3}{c}{LNS} & \\multicolumn{3}{c}{TR-LNS} & \\\\")
    lines.append("\\cmidrule(lr){3-5}\\cmidrule(lr){6-8}\\cmidrule(lr){9-11}")
    lines.append("Inst. & Ref. & Best & Mean & Hits & Best & Mean & Hits & Best & Mean & Hits & Wall \\\\")
    lines.append("\\midrule")
    for js in JOBSETS:
        ref = CP_OPT[(js, "Layout1")]
        def cell(method):
            xs = by[(js, "Layout1", method)]
            b, m, _ = stats(xs)
            h = sum(1 for x in xs if abs(x - ref) <= 1e-12)
            return b, m, h
        ga, lns, tj = cell("ga"), cell("lns"), cell("V4")
        tw = statistics.mean(wall[(js, "Layout1", "V4")])
        lines.append(
            f"{JS_SHORT[js]} & {ref} & {fmt(ga[0], keepint=True)} & {fmt(ga[1])} & {ga[2]} & "
            f"{fmt(lns[0], keepint=True)} & {fmt(lns[1])} & {lns[2]} & "
            f"{fmt(tj[0], keepint=True)} & {fmt(tj[1])} & {tj[2]} & {fmt(tw)} \\\\"
        )
    lines.append("\\bottomrule")
    lines.append("\\end{tabular}")
    lines.append("\\end{table}")
    lines.append("")

    # ---- Table II: 2x2 ablation on all 28 ----
    lines.append("\\subsection{Ablation Study}")
    lines.append("\\label{sec:abl}")
    lines.append("\\begin{table}[!t]")
    lines.append("\\centering")
    lines.append(
        "\\caption{$2\\times 2$ ablation on all 28 EX instances ($110{,}000$ evaluations, 10 seeds). "
        "V1 is the position-based predecessor without job-level routes; V2 adds earliest-delivery assignment; "
        "V3 adds job-level routes on the position-based decoder; V4 is the proposed algorithm. "
        "RPD is versus the 28 IVNDGA values. Hits (L1) are Layout1 runs matching the CP-SAT optimum, out of 70.}"
    )
    lines.append("\\label{tab:abl}")
    lines.append("\\scriptsize")
    lines.append("\\setlength{\\tabcolsep}{1.5pt}")
    lines.append("\\begin{tabular}{lcccccc}")
    lines.append("\\toprule")
    lines.append("Variant & Dyn. & Route & Best RPD & Mean RPD & Time (s) & L1 hits \\\\")
    lines.append("\\midrule")
    labels = [("V1", "No", "No"), ("V2", "Yes", "No"), ("V3", "No", "Yes"), ("V4", "Yes", "Yes")]
    for name, dyn, route in labels:
        p = packs[name]
        inst, hits, _ = l1[name]
        tw = mean_wall(wall, name)
        lines.append(
            f"{name} & {dyn} & {route} & {pct(p['best_rpd'])}\\% & {pct(p['mean_rpd'])}\\% & "
            f"{fmt(tw)} & {hits}/70 \\\\"
        )
    lines.append("\\bottomrule")
    lines.append("\\end{tabular}")
    lines.append("\\end{table}")
    lines.append("")

    # ---- Table III: 28 instances, proposed vs Jia ----
    lines.append("\\subsection{Results on 28 Instances}")
    lines.append("\\label{sec:all28}")
    lines.append("\\begin{table}[!t]")
    lines.append("\\centering")
    lines.append(
        "\\caption{Twenty-eight EX instances. MILP and IVNDGA are published values~\\cite{b11,b12}. "
        "TR-LNS: $110{,}000$ evaluations, 10 seeds, earliest-delivery assignment, and job-level route reconstruction. "
        "Hits are against the IVNDGA value.}"
    )
    lines.append("\\label{tab:jia}")
    lines.append("\\scriptsize")
    lines.append("\\setlength{\\tabcolsep}{2.6pt}")
    lines.append("\\begin{tabular}{lrrrrrr}")
    lines.append("\\toprule")
    lines.append("Inst. & MILP & IVNDGA & Best & Mean & Std & Hits \\\\")
    lines.append("\\midrule")

    def exname(js, lay):
        return f"EX{js[-1]}{lay[-1]}"

    for lay in LAYOUTS:
        for js in JOBSETS:
            xs = by[(js, lay, "V4")]
            b, m, s = stats(xs)
            milp = MILP.get((js, lay))
            milp_s = str(milp) if milp is not None else "---"
            jia = JIA[(js, lay)]
            jia_s = f"{jia}$^{{\\dagger}}$" if (js, lay) == ("Jobset07", "Layout2") else str(jia)
            h = sum(1 for x in xs if abs(x - jia) <= 1e-12)
            lines.append(
                f"{exname(js, lay)} & {milp_s} & {jia_s} & {fmt(b, keepint=True)} & {fmt(m)} & {fmt(s)} & {h}/10 \\\\"
            )
    lines.append("\\bottomrule")
    lines.append(
        r"\multicolumn{7}{p{0.95\columnwidth}}{\scriptsize $^{\dagger}$Jia et al.\ report 61; a later published feasible record of 60 appears in a public supplement of Meng et al.~\cite{b17} and was replayed as feasible on the files used here.} \\"
    )
    lines.append("\\end{tabular}")
    lines.append("\\end{table}")
    lines.append("")

    # compact all-28 GA/LNS/TR-LNS summary table
    lines.append("\\begin{table}[!t]")
    lines.append("\\centering")
    lines.append(
        "\\caption{All 28 EX instances, same budget and earliest-delivery decoder. "
        "RPD is versus the 28 IVNDGA values. Hits count instance-seed pairs that match the IVNDGA value, out of 280.}"
    )
    lines.append("\\label{tab:all28}")
    lines.append("\\scriptsize")
    lines.append("\\setlength{\\tabcolsep}{3.0pt}")
    lines.append("\\begin{tabular}{lccccc}")
    lines.append("\\toprule")
    lines.append("Algorithm & Best RPD & Mean RPD & Mean std & Time (s) & Hits \\\\")
    lines.append("\\midrule")
    for name, label in (("ga", "GA"), ("lns", "LNS"), ("V4", "TR-LNS")):
        p = packs[name]
        tw = mean_wall(wall, name)
        hits = jia_hits_count(by, name)
        lines.append(
            f"{label} & {pct(p['best_rpd'])}\\% & {pct(p['mean_rpd'])}\\% & {fmt(p['mean_std'])} & "
            f"{fmt(tw)} & {hits}/280 \\\\"
        )
    lines.append("\\bottomrule")
    lines.append("\\end{tabular}")
    lines.append("\\end{table}")
    lines.append("")

    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")

    # discussion paragraph for the paper (plain TeX)
    p4, p4_60 = packs["V4"], packs60["V4"]
    p1 = packs["V1"]
    inst4, hits4, bests4 = l1["V4"]
    instL, hitsL, bestsL = l1["lns"]
    instG, hitsG, bestsG = l1["ga"]
    vs_v1 = pairwise_vs(by, "V4", "V1")
    vs_v2 = pairwise_vs(by, "V4", "V2")
    vs_v3 = pairwise_vs(by, "V3", "V1")
    vs_lns = pairwise_vs(by, "V4", "lns")
    l1b, l1m = layout_rpd(by, "V4", "Layout1")
    l1b1, _ = layout_rpd(by, "V1", "Layout1")
    l2b, l2m = layout_rpd(by, "V4", "Layout2")
    j08 = {lay: min(by[("Jobset08", lay, "V4")]) for lay in LAYOUTS}
    j08_v1 = min(by[("Jobset08", "Layout1", "V1")])

    def pval(x):
        if x != x:
            return "n/a"
        if x > 0 and x < 1e-3:
            # 1.884e-06 -> 1.884\\times10^{-6}
            exp = f"{x:.4g}"
            if "e" in exp:
                a, b = exp.split("e")
                return f"{a}\\times10^{{{int(b)}}}"
            return exp
        return f"{x:.4g}"

    disc = []
    disc.append(
        f"Table~\\ref{{tab:cmp}} shows that all three methods, using the same earliest-delivery assignment, "
        f"reach {inst4} of the seven Layout1 optima, but not with the same reliability. "
        f"TR-LNS matches the certified optimum in ${hits4}$ of $70$ runs, conventional LNS in ${hitsL}$ of $70$, "
        f"and the genetic algorithm in ${hitsG}$ of $70$. "
        f"Mean runtimes on Layout1 are ${fmt(mean_wall(wall,'ga','Layout1'))}$\\,s for the genetic algorithm, "
        f"${fmt(mean_wall(wall,'lns','Layout1'))}$\\,s for LNS, and ${fmt(mean_wall(wall,'V4','Layout1'))}$\\,s for TR-LNS; "
        f"over all 28 instances the means are ${fmt(mean_wall(wall,'ga'))}$\\,s, ${fmt(mean_wall(wall,'lns'))}$\\,s, "
        f"and ${fmt(mean_wall(wall,'V4'))}$\\,s."
    )
    disc.append("")
    disc.append(
        f"Table~\\ref{{tab:abl}} reports the $2\\times 2$ ablation on all 28 instances. "
        f"The position-based predecessor (V1) has a best (mean) RPD of ${pct(p1['best_rpd'])}\\%$ "
        f"$({pct(p1['mean_rpd'])}\\%)$ and ${l1['V1'][1]}$ of $70$ Layout1 hits. "
        f"Earliest-delivery assignment alone (V2) and job-level routes on the position-based decoder (V3) "
        f"give best/mean RPD ${pct(packs['V2']['best_rpd'])}\\%$/${pct(packs['V2']['mean_rpd'])}\\%$ and "
        f"${pct(packs['V3']['best_rpd'])}\\%$/${pct(packs['V3']['mean_rpd'])}\\%$. "
        f"The proposed combination (V4) reaches ${pct(p4['best_rpd'])}\\%$ (${pct(p4['mean_rpd'])}\\%$). "
        f"Relative to V1, V4 improves the per-instance mean on "
        f"${vs_v1['mean'][0]}$ of $28$ instances, ties on ${vs_v1['mean'][1]}$, and is worse on ${vs_v1['mean'][2]}$ "
        f"(Wilcoxon signed-rank on the 28 mean makespans, alternative that V4 is smaller: $p={pval(vs_v1['mean'][3])}$). "
        f"On best values the corresponding counts are ${vs_v1['best'][0]}$/${vs_v1['best'][1]}$/${vs_v1['best'][2]}$. "
        f"The Layout1 best RPD moves from ${pct(l1b1)}\\%$ (V1) to ${pct(l1b)}\\%$ (V4), "
        f"because the Jobset08 Layout1 best moves from ${fmt(j08_v1, keepint=True)}$ to ${fmt(j08['Layout1'], keepint=True)}$. "
        f"Most of the mean-RPD reduction from V1 to V4 is already present in V2. "
        f"Job-level routes on the position-based decoder (V3) give only a modest change in best RPD "
        f"and a mixed mean effect versus V1 "
        f"(better/tie/worse ${vs_v3['mean'][0]}$/${vs_v3['mean'][1]}$/${vs_v3['mean'][2]}$); "
        f"V3 reaches ${l1['V3'][0]}$ of the seven Layout1 optima "
        f"(Jobset05 Layout1 best ${fmt(l1['V3'][2]['Jobset05'], keepint=True)}$ versus $59$) "
        f"and its Layout1 mean RPD is worse than V1. "
        f"Relative to V2, V4 has the lower per-instance mean on ${vs_v2['mean'][0]}$ instances, "
        f"ties ${vs_v2['mean'][1]}$, and is higher on ${vs_v2['mean'][2]}$ "
        f"(Wilcoxon $p={pval(vs_v2['mean'][3])}$; the corresponding best counts are "
        f"${vs_v2['best'][0]}$/${vs_v2['best'][1]}$/${vs_v2['best'][2]}$). "
        f"The route operator remains the distinctive neighborhood, and it improves best RPD and Layout1 reliability "
        f"(${p4['tie']}$ versus ${packs['V2']['tie']}$ ties with IVNDGA; "
        f"${l1['V4'][1]}$ versus ${l1['V2'][1]}$ of $70$ Layout1 hits), "
        f"but it is not the main source of the drop from V1 to V4."
    )
    disc.append("")
    disc.append(
        f"Table~\\ref{{tab:jia}} places TR-LNS next to the published IVNDGA values. "
        f"The best TR-LNS value equals the published figure on ${p4['tie']}$ of $28$ instances and never improves on it "
        f"(best/mean RPD ${pct(p4['best_rpd'])}\\%$/${pct(p4['mean_rpd'])}\\%$; "
        f"$0$ better, ${p4['tie']}$ ties, ${p4['worse']}$ worse). "
        f"If the EX72 reference is updated from $61$ to the later published feasible record of $60$~\\cite{{b17}}, "
        f"replayed as feasible on the files used here, these figures become "
        f"${pct(p4_60['best_rpd'])}\\%$ (${pct(p4_60['mean_rpd'])}\\%$). "
        f"The gap is largest on the Jobset08 layouts "
        f"(${fmt(j08['Layout1'], keepint=True)}$ versus $91$ on Layout1, and "
        f"${fmt(j08['Layout2'], keepint=True)}$, ${fmt(j08['Layout3'], keepint=True)}$, and "
        f"${fmt(j08['Layout4'], keepint=True)}$ versus $80$, $84$, and $101$ on Layouts 2--4) "
        f"and remains larger on Layout2 (best ${pct(l2b)}\\%$, mean ${pct(l2m)}\\%$) than on Layout1. "
        f"The comparison is to a published table; the raw files of~\\cite{{b12}} were not available."
    )
    disc.append("")
    disc.append(
        f"Table~\\ref{{tab:all28}} summarises the same-decoder comparison on all 28 instances. "
        f"TR-LNS, conventional LNS, and the genetic algorithm have best/mean RPD "
        f"${pct(p4['best_rpd'])}\\%$/${pct(p4['mean_rpd'])}\\%$, "
        f"${pct(packs['lns']['best_rpd'])}\\%$/${pct(packs['lns']['mean_rpd'])}\\%$, and "
        f"${pct(packs['ga']['best_rpd'])}\\%$/${pct(packs['ga']['mean_rpd'])}\\%$. "
        f"A Wilcoxon signed-rank test on the 28 per-instance mean makespans, with the alternative that TR-LNS is smaller than LNS, "
        f"gives $p={pval(vs_lns['mean'][3])}$ "
        f"(TR-LNS has the lower mean on ${vs_lns['mean'][0]}$ instances, ties ${vs_lns['mean'][1]}$, higher on ${vs_lns['mean'][2]}$). "
        f"No method reported in this paper reaches the certified $91$ of Jobset08."
    )

    disc_path = ROOT / "docs/ieee-build/fair-v4-discussion.tex"
    disc_path.write_text("\n".join(disc) + "\n", encoding="utf-8")

    # markdown summary
    md = []
    md.append("# Fair v4 summary (TR-LNS)\n")
    md.append("Proposed method: `tr_lns` (dynamic earliest-delivery AGV + job-level route, two-layer (S,M) search).\n")
    for name in ("V1", "V2", "V3", "V4", "ga", "lns"):
        p = packs[name]
        inst, hits, _ = l1[name]
        md.append(
            f"- {name}: Best/Mean RPD {p['best_rpd']:.4f}%/{p['mean_rpd']:.4f}% "
            f"({p['better']}/{p['tie']}/{p['worse']}); EX72=60: "
            f"{packs60[name]['best_rpd']:.4f}%/{packs60[name]['mean_rpd']:.4f}%; "
            f"L1 {inst}/7, {hits}/70; wall {mean_wall(wall,name):.2f}s "
            f"(L1 {mean_wall(wall,name,'Layout1'):.2f}s); Jia hits {jia_hits_count(by,name)}/280"
        )
    md.append(f"\nV4 vs V1 mean better/tie/worse {vs_v1['mean'][:3]}, p={vs_v1['mean'][3]}")
    md.append(f"V4 vs V1 best better/tie/worse {vs_v1['best'][:3]}, p={vs_v1['best'][3]}")
    md.append(f"V4 vs V2 mean better/tie/worse {vs_v2['mean'][:3]}, p={vs_v2['mean'][3]}")
    md.append(f"V4 vs V2 best better/tie/worse {vs_v2['best'][:3]}, p={vs_v2['best'][3]}")
    md.append(f"V4 vs LNS mean better/tie/worse {vs_lns['mean'][:3]}, p={vs_lns['mean'][3]}")
    md.append(f"V4 vs LNS best better/tie/worse {vs_lns['best'][:3]}, p={vs_lns['best'][3]}")
    md.append(f"J08 V4 bests {j08}; V1 L1 {j08_v1}")
    md.append(f"Layout1 best RPD V1 {l1b1:.4f} V4 {l1b:.4f}")
    SUM.parent.mkdir(parents=True, exist_ok=True)
    SUM.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"wrote {OUT}")
    print(f"wrote {disc_path}")
    print(f"wrote {SUM}")
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
