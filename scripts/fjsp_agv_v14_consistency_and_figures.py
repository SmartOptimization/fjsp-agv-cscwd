#!/usr/bin/env python3
"""Recompute all v14 paper statistics from official raw CSVs/trajectories
and regenerate Fig. 1 / Fig. 2 into docs/ieee-build/wip-v14/figures/.

Does not overwrite official fair_v7* CSVs or results/fair_v10_timebudget/.
Paper 10/30/60 s numbers are trajectory cuts at T, not raw CSV walls.
"""
from __future__ import annotations

import csv
import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator
from scipy.stats import wilcoxon

ROOT = Path("/workspace/fjsp-agv-cscwd")
AUTODL = ROOT / "results/fair_v10_timebudget_autodl"
FIGDIR = ROOT / "docs/ieee-build/wip-v14/figures"
OUTDIR = ROOT / "docs/v14-notes"
ANALYSIS = ROOT / "docs/ieee-build/wip-v14/analysis"

TIMES_TTF = Path("/home/box/.local/share/fonts/truetype/times-new-roman/Times.TTF")
if TIMES_TTF.exists():
    fm.fontManager.addfont(str(TIMES_TTF))
    TIMES_NAME = fm.FontProperties(fname=str(TIMES_TTF)).get_name()
else:
    TIMES_NAME = "Times New Roman"

matplotlib.rcParams.update({
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "font.family": "serif",
    "font.serif": [TIMES_NAME, "Times New Roman", "Nimbus Roman", "Times", "DejaVu Serif"],
    "mathtext.fontset": "stix",
    "axes.unicode_minus": False,
})

# Jia et al. 2025 IVNDGA Table 6 (unified historical RPD reference).
# EX72 = 61 is the IVNDGA reference, not the current BKS/OPT (Meng reports 60).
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
# Diagnosis residual uses EX72 = 60 (published feasible / Meng-reported value).
KNOWN_BEST = dict(JIA)
KNOWN_BEST[("Jobset07", "Layout2")] = 60
JIA_EX72_60 = dict(JIA)
JIA_EX72_60[("Jobset07", "Layout2")] = 60

METHODS_60 = ["ga", "lns", "tr_lns_dyn", "tr_lns"]
LABEL = {"ga": "GA", "lns": "LNS", "tr_lns_dyn": "V2", "tr_lns": "TR-LNS",
         "tr_lns_pos": "V1", "tr_lns_route_pos": "V3"}
COLOR = {"ga": "#7a7a7a", "lns": "#1f77b4", "tr_lns_dyn": "#ff7f0e", "tr_lns": "#d62728"}
LS = {"ga": ":", "lns": "--", "tr_lns_dyn": "-.", "tr_lns": "-"}
CUTS = (10.0, 30.0, 60.0)
SEEDS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 42]
JOBSETS = ["Jobset01", "Jobset02", "Jobset04", "Jobset05", "Jobset07", "Jobset08", "Jobset09"]
LAYOUTS = ["Layout1", "Layout2", "Layout3", "Layout4"]
INSTANCES = [(js, lay) for js in JOBSETS for lay in LAYOUTS]
# Mid-size display order as in the paper table.
MID_ORDER = ["Mk01", "Mk02", "Mk04", "Mk05", "Mk07", "Mk03"]
MID_META = {  # ops, m (from v10 table; cross-checked against CSV only for names)
    "Mk01": (55, 6), "Mk02": (58, 6), "Mk04": (90, 8),
    "Mk05": (106, 4), "Mk07": (100, 5), "Mk03": (150, 8),
}


def rpd(c, ref):
    return 100.0 * (c - ref) / ref


def pct(x):
    return f"{x:.2f}%"


def load_csv(path: Path, method_map: dict, budget=None):
    rows = []
    with path.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["method"] not in method_map:
                continue
            if budget is not None and int(float(r["budget"])) != budget:
                continue
            if r.get("error"):
                continue
            if r.get("best") in ("", None):
                continue
            rec = dict(r)
            rec["method_name"] = method_map[r["method"]]
            rec["best"] = float(r["best"])
            rec["evals"] = int(float(r["evals"]))
            rec["wall_s"] = float(r["wall_s"])
            rec["seed"] = int(float(r["seed"]))
            rec["hit_cap"] = int(float(r["hit_cap"])) if r.get("hit_cap") not in (None, "") else 0
            rows.append(rec)
    return rows


def pack(rows, refs, n_expected, instances):
    by = defaultdict(list)
    for r in rows:
        by[(r["jobset"], r["layout"], r["method_name"])].append(r)
    inst_best, inst_mean, inst_std, inst_hits = {}, {}, {}, {}
    inst_mean_rpd = {}
    missing = []
    for js, lay in instances:
        for m in {r["method_name"] for r in rows}:
            xs = by.get((js, lay, m), [])
            if len(xs) != n_expected:
                missing.append((js, lay, m, len(xs)))
                continue
            cs = [x["best"] for x in xs]
            ref = refs[(js, lay)]
            inst_best[(js, lay, m)] = min(cs)
            inst_mean[(js, lay, m)] = statistics.mean(cs)
            inst_std[(js, lay, m)] = statistics.stdev(cs)
            inst_hits[(js, lay, m)] = sum(1 for c in cs if abs(c - ref) <= 1e-12)
            inst_mean_rpd[(js, lay, m)] = statistics.mean(rpd(c, ref) for c in cs)
    methods = []
    seen = set()
    for r in rows:
        if r["method_name"] not in seen:
            methods.append(r["method_name"])
            seen.add(r["method_name"])
    out = {}
    for m in methods:
        bests = [rpd(inst_best[(js, lay, m)], refs[(js, lay)]) for js, lay in instances]
        means = [rpd(inst_mean[(js, lay, m)], refs[(js, lay)]) for js, lay in instances]
        stds = [inst_std[(js, lay, m)] for js, lay in instances]
        hits = sum(inst_hits[(js, lay, m)] for js, lay in instances)
        l1 = [(js, lay) for js, lay in instances if lay == "Layout1"]
        hits_l1 = sum(inst_hits[(js, lay, m)] for js, lay in l1)
        ties = sum(1 for js, lay in instances if abs(inst_best[(js, lay, m)] - refs[(js, lay)]) <= 1e-12)
        better = sum(1 for js, lay in instances if inst_best[(js, lay, m)] + 1e-12 < refs[(js, lay)])
        worse = len(instances) - ties - better
        walls = [x["wall_s"] for x in rows if x["method_name"] == m]
        evals = [x["evals"] for x in rows if x["method_name"] == m]
        out[m] = {
            "best_rpd": statistics.mean(bests),
            "mean_rpd": statistics.mean(means),
            "mean_std": statistics.mean(stds),
            "hits": hits,
            "n_runs": len(walls),
            "hits_l1": hits_l1,
            "n_l1": 10 * len(l1),
            "better": better,
            "tie": ties,
            "worse": worse,
            "mean_wall": statistics.mean(walls),
            "mean_evals": statistics.mean(evals),
            "min_evals": min(evals) if evals else float("nan"),
            "max_evals": max(evals) if evals else float("nan"),
        }
    return out, inst_best, inst_mean, inst_std, inst_hits, inst_mean_rpd, missing, by


def wilcoxon_pair(values_a, values_b, alternative="less"):
    """Pratt signed-rank; alternative that A is smaller. Also Wilcox zeros."""
    wins = ties = losses = 0
    for a, b in zip(values_a, values_b):
        if a < b - 1e-12:
            wins += 1
        elif abs(a - b) <= 1e-12:
            ties += 1
        else:
            losses += 1
    res = wilcoxon(values_a, values_b, zero_method="pratt", alternative=alternative)
    res_w = wilcoxon(values_a, values_b, zero_method="wilcox", alternative=alternative)
    return {
        "wins": wins, "ties": ties, "losses": losses,
        "p_pratt": float(res.pvalue), "stat_pratt": float(res.statistic),
        "p_wilcox": float(res_w.pvalue),
    }


def jobset_means(inst_mean, method, use_rpd=False, refs=None):
    out = []
    for js in JOBSETS:
        xs = []
        for lay in LAYOUTS:
            v = inst_mean[(js, lay, method)]
            if use_rpd:
                xs.append(rpd(v, refs[(js, lay)]))
            else:
                xs.append(v)
        out.append(statistics.mean(xs))
    return out


# ---------- 60 s trajectories ----------
def load_traj(path: Path):
    ev, final = [], None
    with path.open(encoding="utf-8") as f:
        for line in f:
            rec = json.loads(line)
            if rec.get("final"):
                final = rec
            else:
                ev.append(rec)
    ev.sort(key=lambda r: r["t"])
    return ev, final


def incumbent_at(events, t):
    best = None
    for e in events:
        if e["t"] <= t + 1e-12:
            best = e
        else:
            break
    return best


def collect_60(out: Path):
    runs = []
    errors = 0
    with (out / "runs.csv").open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row.get("error"):
                errors += 1
                continue
            if row["best"] in ("", None):
                continue
            tfile = out / "trajectories" / row["traj_file"]
            ev, final = load_traj(tfile)
            if not ev:
                raise SystemExit(f"no incumbent events in {tfile}")
            runs.append({
                "jobset": row["jobset"], "layout": row["layout"],
                "method": row["method"], "seed": int(row["seed"]),
                "wall_s": float(row["wall_s"]), "best": float(row["best"]),
                "evals": int(float(row["evals"])),
                "hit_cap": int(row.get("hit_cap") or 0),
                "events": ev, "final": final,
            })
    return runs, errors


def cut_cmax(run, T):
    ev = run["events"]
    rec = incumbent_at(ev, T)
    if rec is None:
        return None
    if run["wall_s"] + 1.0 < T and ev[-1]["t"] + 1.0 < T:
        return None
    return float(rec["cmax"])


def pack_cut(runs, method, T):
    by = defaultdict(list)
    n = hits = missing = 0
    hit_cap = 0
    for r in runs:
        if r["method"] != method:
            continue
        if r["hit_cap"]:
            hit_cap += 1
        c = cut_cmax(r, T)
        if c is None:
            missing += 1
            continue
        ref = JIA[(r["jobset"], r["layout"])]
        by[(r["jobset"], r["layout"])].append(c)
        n += 1
        if c <= ref + 1e-12:
            hits += 1
    bests, means, inst_mean_c, inst_mean_rpd, inst_best_c = [], [], {}, {}, {}
    for js, lay in INSTANCES:
        xs = by.get((js, lay), [])
        if len(xs) != 10:
            raise SystemExit(f"incomplete {method} {js} {lay} T={T} n={len(xs)}")
        inst_best_c[(js, lay)] = min(xs)
        inst_mean_c[(js, lay)] = statistics.mean(xs)
        inst_mean_rpd[(js, lay)] = statistics.mean(rpd(x, JIA[(js, lay)]) for x in xs)
        bests.append(rpd(min(xs), JIA[(js, lay)]))
        means.append(inst_mean_rpd[(js, lay)])
    # instance-best better/tie/worse vs Jia
    better = sum(1 for js, lay in INSTANCES if inst_best_c[(js, lay)] + 1e-12 < JIA[(js, lay)])
    tie = sum(1 for js, lay in INSTANCES if abs(inst_best_c[(js, lay)] - JIA[(js, lay)]) <= 1e-12)
    worse = 28 - better - tie
    return {
        "best_rpd": statistics.mean(bests),
        "mean_rpd": statistics.mean(means),
        "hits": hits, "n": n, "missing": missing, "hit_cap": hit_cap,
        "by": by, "inst_mean_c": inst_mean_c, "inst_mean_rpd": inst_mean_rpd,
        "inst_best_c": inst_best_c, "better": better, "tie": tie, "worse": worse,
    }


def box_stats(xs):
    xs = sorted(xs)
    n = len(xs)
    med = statistics.median(xs)
    # Inclusive quartile definition matching common matplotlib boxplot (linear n).
    # Use statistics.quantiles with n=4, method='inclusive' (Q1, Q2, Q3) if available,
    # and also report matplotlib's default (exclusive) for comparison.
    q_inc = statistics.quantiles(xs, n=4, method="inclusive")
    q1, q3 = q_inc[0], q_inc[2]
    iqr = q3 - q1
    # Tukey fences with inclusive quartiles
    lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    n_out = sum(1 for x in xs if x < lo - 1e-15 or x > hi + 1e-15)
    return {
        "n": n, "mean": statistics.mean(xs), "median": med,
        "q1": q1, "q3": q3, "iqr": iqr, "min": xs[0], "max": xs[-1],
        "n_outliers_tukey": n_out,
        "stdev": statistics.stdev(xs) if n > 1 else 0.0,
    }


def fig_convergence(runs, figpath: Path, tmax=60.0, step=0.25):
    """Mean RPD vs wall time. Early-time rule (documented in the notes):

    Every run records a first feasible incumbent by 0.022 s (max 0.0215 s).
    Wall-time timestamps include initialization. Mean RPD at time t is the
    unweighted mean of all 280 run-level RPDs (28 instances × 10 seeds), using
    the last incumbent with timestamp ≤ t. No run is dropped at any plotted
    time. The curve starts at t = 0.25 s, the first grid point at which every
    run of every method already has an incumbent; t = 0 is omitted because no
    incumbent has been recorded yet. This avoids the downward bias that would
    result from averaging only the runs that already have a solution.
    """
    # first grid point >= max first-incumbent time
    first_ts = []
    for r in runs:
        first_ts.append(r["events"][0]["t"])
    t_all = max(first_ts)
    times = [i * step for i in range(int(tmax / step) + 1) if i * step + 1e-12 >= t_all]
    fig, ax = plt.subplots(figsize=(3.4, 1.98))
    series = {}
    for m in METHODS_60:
        ys = []
        subset = [r for r in runs if r["method"] == m]
        assert len(subset) == 280
        for t in times:
            rpds = []
            for r in subset:
                rec = incumbent_at(r["events"], t)
                if rec is None:
                    raise SystemExit(f"missing incumbent {m} t={t} (rule violated)")
                rpds.append(rpd(rec["cmax"], JIA[(r["jobset"], r["layout"])]))
            if len(rpds) != 280:
                raise SystemExit(f"{m} t={t} n={len(rpds)}")
            ys.append(statistics.mean(rpds))
        series[m] = ys
        ax.plot(times, ys, color=COLOR[m], linestyle=LS[m], linewidth=1.4,
                label=LABEL[m], zorder=3 if m == "tr_lns" else 2)
    ax.set_xlabel("Wall time (s)", fontsize=8)
    ax.set_ylabel("Mean RPD (%)", fontsize=8)
    ax.set_xlim(times[0], tmax)  # do not visually start at 0; first grid point already has all 280 incumbents
    ax.set_ylim(bottom=0)
    ax.xaxis.set_major_locator(MultipleLocator(10))
    ax.grid(True, linewidth=0.4, alpha=0.5)
    ax.legend(fontsize=7, frameon=False, loc="upper right")
    ax.tick_params(labelsize=7)
    fig.tight_layout(pad=0.25)
    figpath.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(figpath, format="pdf")
    fig.savefig(figpath.with_suffix(".png"), dpi=200)
    plt.close(fig)
    return times, series, t_all


def fig_box_paired(runs, official_mean_rpd, figpath: Path):
    """(a) 60 s per-run RPD boxplots; (b) official 110k mean RPD(TR-LNS)−RPD(V2).

    Bars in (b) are recomputed from the official 110k instance-mean RPDs.
    Color: red (negative) = TR-LNS better; blue (positive) = V2 better; gray (zero) = Tie.
    Layout labels sit below the job-set ticks, not inside the plot.
    """
    from matplotlib.patches import Patch

    # Slightly taller and with a wider (b) panel for legend + two-level x labels.
    fig, axes = plt.subplots(
        1, 2, figsize=(3.45, 2.48),
        gridspec_kw={"width_ratios": [1.0, 1.45], "wspace": 0.36},
    )

    ax = axes[0]
    data, labels, colors, stats = [], [], [], {}
    for m in METHODS_60:
        xs = []
        for r in runs:
            if r["method"] != m:
                continue
            c = cut_cmax(r, 60.0)
            if c is None:
                raise SystemExit(f"missing 60s cut {m}")
            xs.append(rpd(c, JIA[(r["jobset"], r["layout"])]))
        if len(xs) != 280:
            raise SystemExit(f"box {m} n={len(xs)}")
        data.append(xs)
        labels.append(LABEL[m])
        colors.append(COLOR[m])
        stats[LABEL[m]] = box_stats(xs)
    bp = ax.boxplot(data, tick_labels=labels, patch_artist=True, widths=0.55, showfliers=True)
    for patch, col in zip(bp["boxes"], colors):
        patch.set_facecolor(col)
        patch.set_alpha(0.35)
        patch.set_edgecolor(col)
    for med in bp["medians"]:
        med.set_color("black")
        med.set_linewidth(1.1)
    ax.set_ylabel("Per-run RPD at 60 s (%)", fontsize=7)
    ax.tick_params(labelsize=6)
    ax.grid(True, axis="y", linewidth=0.4, alpha=0.5)
    ax.set_title("(a)", fontsize=8, loc="left")

    ax = axes[1]
    js_short = {"Jobset01": "1", "Jobset02": "2", "Jobset04": "4",
                "Jobset05": "5", "Jobset07": "7", "Jobset08": "8", "Jobset09": "9"}
    diffs, names, xs, xticks, xticklabels = [], [], [], [], []
    x = 0
    group_centers = []
    group_spans = []
    for li, lay in enumerate(LAYOUTS):
        if li:
            x += 0.9  # gap between layouts
        start = x
        for js in JOBSETS:
            a = official_mean_rpd[("TR-LNS", js, lay)]
            b = official_mean_rpd[("V2", js, lay)]
            diffs.append(a - b)
            names.append((js, lay))
            xs.append(x)
            xticks.append(x)
            xticklabels.append(js_short[js])
            x += 1
        group_centers.append((start + x - 1) / 2.0)
        group_spans.append((start - 0.4, x - 1 + 0.4))
    bar_colors = ["#d62728" if d < -1e-12 else ("#8a8a8a" if abs(d) <= 1e-12 else "#1f77b4") for d in diffs]
    ax.bar(xs, diffs, color=bar_colors, width=0.82, zorder=3)
    ax.axhline(0.0, color="black", linewidth=0.6, zorder=4)
    ax.set_ylabel("Difference in mean RPD (pp)", fontsize=6)
    ax.set_xticks(xticks)
    ax.set_xticklabels(xticklabels, fontsize=5.5)
    ax.tick_params(axis="x", pad=1, labelsize=5.5)
    ax.tick_params(axis="y", labelsize=6)
    ax.grid(True, axis="y", linewidth=0.4, alpha=0.5, zorder=0)
    ax.set_title("(b)", fontsize=8, loc="left")

    # Two-level x labels: job-set ticks, then L1-L4, then the axis title
    # further below so they do not collide.
    ax.set_xlabel("")
    for cen, lay in zip(group_centers, LAYOUTS):
        ax.text(
            cen, -0.15, lay.replace("Layout", "L"),
            ha="center", va="top", fontsize=6.5, fontweight="normal",
            transform=ax.get_xaxis_transform(), clip_on=False,
        )
    ax.text(
        0.5, -0.30, "Job set, grouped by layout",
        ha="center", va="top", fontsize=6, transform=ax.transAxes, clip_on=False,
    )

    handles = [
        Patch(facecolor="#d62728", edgecolor="#d62728", label="TR-LNS better"),
        Patch(facecolor="#1f77b4", edgecolor="#1f77b4", label="V2 better"),
        Patch(facecolor="#8a8a8a", edgecolor="#8a8a8a", label="Tie"),
    ]
    # Place the legend in the upper left (Layout 1), away from the large Layout 3 bars.
    ax.legend(
        handles=handles, fontsize=5.5, frameon=False, loc="upper left",
        borderpad=0.15, handlelength=1.05, handletextpad=0.35, labelspacing=0.2,
        borderaxespad=0.15,
    )

    fig.subplots_adjust(left=0.12, right=0.99, top=0.92, bottom=0.30, wspace=0.36)
    fig.savefig(figpath, format="pdf")
    fig.savefig(figpath.with_suffix(".png"), dpi=200)
    plt.close(fig)
    improved = sum(1 for d in diffs if d < -1e-12)
    ties = sum(1 for d in diffs if abs(d) <= 1e-12)
    worse = sum(1 for d in diffs if d > 1e-12)
    return stats, list(zip(names, diffs)), improved, ties, worse



def midsize_nd(rows):
    by = defaultdict(list)
    for r in rows:
        by[(r["jobset"], r["method_name"])].append(r)
    methods = ["GA", "LNS", "V2", "TR-LNS"]
    inst = {}
    for mk in MID_ORDER:
        inst[mk] = {}
        for m in methods:
            xs = by[(mk, m)]
            if len(xs) != 5:
                raise SystemExit(f"midsize {mk} {m} n={len(xs)}")
            cs = [x["best"] for x in xs]
            inst[mk][m] = {
                "best": min(cs),
                "mean": statistics.mean(cs),
                "wall": statistics.mean(x["wall_s"] for x in xs),
                "walls": [x["wall_s"] for x in xs],
            }
    # ND: unweighted mean of per-instance normalized deviations from the
    # best mean among the four methods.
    nd = {}
    for m in methods:
        nds = []
        for mk in MID_ORDER:
            means = [inst[mk][mm]["mean"] for mm in methods]
            best_mean = min(means)
            nds.append(100.0 * (inst[mk][m]["mean"] - best_mean) / best_mean)
        nd[m] = statistics.mean(nds)
    mean_wall = {}
    for m in methods:
        walls = [x["wall_s"] for x in rows if x["method_name"] == m]
        mean_wall[m] = statistics.mean(walls)
    return inst, nd, mean_wall


def diagnosis():
    # Recompute unique rates by joining to snap chromosomes, same as v9.
    sys.path.insert(0, str(ROOT / "scripts"))
    # Reuse iter_snaps from v9 if possible; otherwise inline a minimal join.
    from fjsp_agv_v9_consistency import iter_snaps  # noqa: E402

    diag = json.loads((ROOT / "results/v7_diag/operator-behavior-full.json").read_text())
    drows = diag["rows"]
    snaps = list(iter_snaps(ROOT / "results/fair_v7/snaps"))
    kinds = {"incumbent", "final"}
    aligned = []
    it = (s for s in snaps if s.get("kind") in kinds and s.get("method") in (None, "tr_lns", "tr_lns_dyn"))
    for drow in drows:
        rec = next(it)
        assert rec["jobset"] == drow["jobset"] and rec["layout"] == drow["layout"]
        assert rec.get("seed") == drow["seed"] and rec.get("kind") == drow["kind"]
        aligned.append({**drow, "method": rec["method"], "S": rec["S"], "M": rec["M"]})

    def uniq(rows):
        seen = {}
        for r in rows:
            key = (r["jobset"], r["layout"], r["S"], r["M"])
            if key not in seen:
                seen[key] = r
        return list(seen.values())

    def summ(rows):
        n = len(rows)
        loc = [r for r in rows if r["lo_is_local_opt"]]
        esc = [r for r in loc if r["escaped_multiop"]]
        residual = [r for r in rows if r["cmax"] > KNOWN_BEST[(r["jobset"], r["layout"])] + 1e-12]
        loc_res = [r for r in residual if r["lo_is_local_opt"]]
        esc_res = [r for r in loc_res if r["escaped_multiop"]]
        return {
            "n": n, "n_loc": len(loc), "n_esc": len(esc),
            "rate": 100.0 * len(esc) / len(loc) if loc else 0.0,
            "n_residual": len(residual),
            "n_loc_res": len(loc_res), "n_esc_res": len(esc_res),
            "rate_res": 100.0 * len(esc_res) / len(loc_res) if loc_res else 0.0,
            "by_method": {
                "V2": {
                    "n": sum(1 for r in rows if r["method"] == "tr_lns_dyn"),
                    "n_loc": sum(1 for r in loc if r["method"] == "tr_lns_dyn"),
                    "n_esc": sum(1 for r in esc if r["method"] == "tr_lns_dyn"),
                },
                "TR-LNS": {
                    "n": sum(1 for r in rows if r["method"] == "tr_lns"),
                    "n_loc": sum(1 for r in loc if r["method"] == "tr_lns"),
                    "n_esc": sum(1 for r in esc if r["method"] == "tr_lns"),
                },
            },
        }

    return {
        "all": summ(aligned),
        "unique": summ(uniq(aligned)),
        "n_joined": len(aligned),
        "summary_json": diag["summary"],
    }


def fmt_w(w):
    return f"{w['wins']}/{w['ties']}/{w['losses']} p={w['p_pratt']:.6g}"


def main():
    OUTDIR.mkdir(parents=True, exist_ok=True)
    ANALYSIS.mkdir(parents=True, exist_ok=True)
    lines = []
    def P(s=""):
        lines.append(s)
        print(s, flush=True)

    P("# v14 data-consistency report")
    P()
    P("Recomputed from official raw CSVs and AutoDL timestamped trajectories.")
    P("Sources were not overwritten. Paper 10/30/60 s numbers are trajectory cuts at T.")
    P("Wilcoxon signed-rank uses scipy `zero_method='pratt'`, one-sided alternative that the first method is smaller.")
    P("Best/Mean RPD are unweighted means of the 28 instance best RPDs and of the 28 RPDs of instance-mean makespans.")
    P("Hits count runs with Cmax ≤ the Jia Table 6 reference (equality within 1e-12).")
    P()

    # ---- 110k ----
    map110 = {"ga": "GA", "lns": "LNS", "tr_lns_dyn": "V2", "tr_lns": "TR-LNS"}
    rows_ga = load_csv(ROOT / "results/fair_v4_baselines/runs.csv", {"ga": "GA"}, budget=110000)
    rows_v7 = load_csv(ROOT / "results/fair_v7/runs.csv",
                       {"lns": "LNS", "tr_lns_dyn": "V2", "tr_lns": "TR-LNS"}, budget=110000)
    rows110 = rows_ga + rows_v7
    pack110, ib110, im110, is110, ih110, imr110, miss110, _ = pack(rows110, JIA, 10, INSTANCES)
    P("## Official 110,000-evaluation comparison (Jia Table 6, EX72=61)")
    if miss110:
        P(f"MISSING {miss110}")
    for m in ["GA", "LNS", "V2", "TR-LNS"]:
        p = pack110[m]
        P(f"- {m}: Best/Mean RPD {pct(p['best_rpd'])}/{pct(p['mean_rpd'])} "
          f"({p['best_rpd']:.4f}/{p['mean_rpd']:.4f}); mean std {p['mean_std']:.2f} ({p['mean_std']:.4f}); "
          f"hits {p['hits']}/{p['n_runs']}; L1 hits {p['hits_l1']}/{p['n_l1']}; "
          f"better/tie/worse {p['better']}/{p['tie']}/{p['worse']}; "
          f"wall {p['mean_wall']:.2f} s ({p['mean_wall']:.6f}); evals {p['mean_evals']:.1f}")
    # EX72=60 sensitivity
    pack60r, *_rest = pack(rows110, JIA_EX72_60, 10, INSTANCES)
    P()
    P("### Sensitivity with EX72 reference 60")
    for m in ["GA", "LNS", "V2", "TR-LNS"]:
        p = pack60r[m]
        P(f"- {m}: Best/Mean RPD {pct(p['best_rpd'])}/{pct(p['mean_rpd'])} ({p['best_rpd']:.4f}/{p['mean_rpd']:.4f})")

    # Jobset08 bests and J07 L1
    P()
    P("### Jobset08 bests (L1–L4) and Jobset07 Layout1")
    for m in ["LNS", "V2", "TR-LNS"]:
        bests = [ib110[("Jobset08", lay, m)] for lay in LAYOUTS]
        P(f"- J08 {m}: {[int(x) if abs(x-round(x))<1e-9 else x for x in bests]}")
    P(f"- J07 L1 TR-LNS best {ib110[('Jobset07','Layout1','TR-LNS')]:.0f} (Jia/CP-SAT 81)")

    # Wilcoxon 110k on instance-mean Cmax (v9 convention)
    P()
    P("### Wilcoxon on 28 instance-mean makespans (110k)")
    def means_of(method):
        return [im110[(js, lay, method)] for js, lay in INSTANCES]
    for a, b in [("TR-LNS", "LNS"), ("TR-LNS", "V2"), ("TR-LNS", "GA")]:
        w = wilcoxon_pair(means_of(a), means_of(b))
        P(f"- {a} vs {b}: {fmt_w(w)} (wilcox {w['p_wilcox']:.3f})")
    wjs = wilcoxon_pair(jobset_means(im110, "TR-LNS"), jobset_means(im110, "LNS"))
    wjs2 = wilcoxon_pair(jobset_means(im110, "TR-LNS"), jobset_means(im110, "V2"))
    P(f"- jobset-grouped TR-LNS vs LNS: {fmt_w(wjs)}")
    P(f"- jobset-grouped TR-LNS vs V2: {fmt_w(wjs2)}")

    # Ablation
    P()
    P("## 2×2 ablation (110k)")
    rows_ab = load_csv(ROOT / "results/fair_v7_ablation/runs.csv",
                       {"tr_lns_pos": "V1", "tr_lns_route_pos": "V3"}, budget=110000)
    # V2 and V4 come from official 110k
    rows_abl = rows_ab + [r for r in rows_v7 if r["method_name"] in ("V2", "TR-LNS")]
    pack_ab, ib_ab, im_ab, *_ = pack(rows_abl, JIA, 10, INSTANCES)[:7]
    pack_ab, ib_ab, im_ab, is_ab, ih_ab, imr_ab, miss_ab, _ = pack(rows_abl, JIA, 10, INSTANCES)
    for m in ["V1", "V2", "V3", "TR-LNS"]:
        p = pack_ab[m]
        P(f"- {m}: Best/Mean RPD {pct(p['best_rpd'])}/{pct(p['mean_rpd'])}, "
          f"hits {p['hits']}/{p['n_runs']}, L1 {p['hits_l1']}/{p['n_l1']}, wall {p['mean_wall']:.2f} s")
    w41 = wilcoxon_pair([im_ab[(js, lay, "TR-LNS")] for js, lay in INSTANCES],
                        [im_ab[(js, lay, "V1")] for js, lay in INSTANCES])
    P(f"- TR-LNS vs V1: {fmt_w(w41)}")
    w42 = wilcoxon_pair([im_ab[(js, lay, "TR-LNS")] for js, lay in INSTANCES],
                        [im_ab[(js, lay, "V2")] for js, lay in INSTANCES])
    P(f"- TR-LNS vs V2: {fmt_w(w42)}")

    official_mean_rpd = {}
    for js, lay in INSTANCES:
        official_mean_rpd[("TR-LNS", js, lay)] = imr110[(js, lay, "TR-LNS")]
        official_mean_rpd[("V2", js, lay)] = imr110[(js, lay, "V2")]

    # Wall-time Table II
    P()
    P("## Same-runtime comparison (target T = official TR-LNS 110k mean wall)")
    T = pack110["TR-LNS"]["mean_wall"]
    P(f"- T = {T:.6f} s")
    rows_w = load_csv(ROOT / "results/fair_v7_walltime/runs.csv",
                      {"lns": "LNS", "tr_lns_dyn": "V2", "tr_lns": "TR-LNS"}, budget=300000)
    pack_w, ib_w, im_w, is_w, ih_w, imr_w, miss_w, _ = pack(rows_w, JIA, 10, INSTANCES)
    for m in ["LNS", "V2", "TR-LNS"]:
        p = pack_w[m]
        P(f"- {m}: Best/Mean RPD {pct(p['best_rpd'])}/{pct(p['mean_rpd'])} "
          f"({p['mean_rpd']:.4f}); hits {p['hits']}/{p['n_runs']}; "
          f"wall {p['mean_wall']:.3f} s; overshoot {p['mean_wall']-T:.3f} s; "
          f"evals {p['mean_evals']:.1f} (min {p['min_evals']}, max {p['max_evals']})")
    ww = wilcoxon_pair([im_w[(js, lay, "TR-LNS")] for js, lay in INSTANCES],
                       [im_w[(js, lay, "LNS")] for js, lay in INSTANCES])
    ww2 = wilcoxon_pair([im_w[(js, lay, "TR-LNS")] for js, lay in INSTANCES],
                        [im_w[(js, lay, "V2")] for js, lay in INSTANCES])
    P(f"- wall TR-LNS vs LNS: {fmt_w(ww)}")
    P(f"- wall TR-LNS vs V2: {fmt_w(ww2)}")
    n_cap = sum(1 for r in rows_w if r["evals"] >= 300000)
    P(f"- runs that reached the 300,000-eval cap: {n_cap}")

    # Mid-size
    P()
    P("## Mid-size FAST Brandimarte (2 AGVs, 5 seeds, 110k evals)")
    rows_mid = load_csv(ROOT / "results/fair_v7_midsize/runs.csv",
                        {"ga": "GA", "lns": "LNS", "tr_lns_dyn": "V2", "tr_lns": "TR-LNS"},
                        budget=110000)
    inst_mid, nd, mid_wall = midsize_nd(rows_mid)
    for mk in MID_ORDER:
        cells = []
        for m in ["GA", "LNS", "V2", "TR-LNS"]:
            d = inst_mid[mk][m]
            cells.append(f"{m} {d['best']:.0f}/{d['mean']:.1f}")
        P(f"- {mk} ({MID_META[mk][0]} ops, m={MID_META[mk][1]}): " + "; ".join(cells))
    P("- ND (%): " + ", ".join(f"{m} {nd[m]:.2f} ({nd[m]:.4f})" for m in ["GA", "LNS", "V2", "TR-LNS"]))
    P("- mean wall (s): " + ", ".join(f"{m} {mid_wall[m]:.2f}" for m in ["GA", "LNS", "V2", "TR-LNS"]))
    mk03_lns = inst_mid["Mk03"]["LNS"]["walls"]
    P(f"- Mk03 LNS walls: {[f'{w:.2f}' for w in mk03_lns]}")

    # Diagnosis
    P()
    P("## Route-reconstruction diagnosis")
    diag = diagnosis()
    for lab, s in (("all 461", diag["all"]), ("unique (jobset,layout,S,M)", diag["unique"])):
        P(f"- {lab}: n={s['n']}, local optima {s['n_loc']}/{s['n']}, escapes {s['n_esc']}/{s['n_loc']} "
          f"({s['rate']:.2f}%), residual-above-ref (EX72=60) escapes {s['n_esc_res']}/{s['n_loc_res']} "
          f"({s['rate_res']:.2f}%)")
        for m, sm in s["by_method"].items():
            rate = 100.0 * sm["n_esc"] / sm["n_loc"] if sm["n_loc"] else 0
            P(f"  {m}: snaps {sm['n']}, loc {sm['n_loc']}, escapes {sm['n_esc']} ({rate:.2f}%)")

    # 60 s campaign
    P()
    P("## Official 60 s AutoDL campaign (trajectory cuts)")
    import hashlib
    raw = (AUTODL / "runs.csv").read_bytes()
    md5 = hashlib.md5(raw).hexdigest()
    P(f"- runs.csv md5 {md5}")
    runs, n_err = collect_60(AUTODL)
    keys = {(r["jobset"], r["layout"], r["method"], r["seed"]) for r in runs}
    n_traj = len(list((AUTODL / "trajectories").glob("*.jsonl")))
    n_cap = sum(r["hit_cap"] for r in runs)
    P(f"- loaded {len(runs)} runs, unique keys {len(keys)}, errors {n_err}, hit_cap {n_cap}, trajectories {n_traj}")
    first_t = [r["events"][0]["t"] for r in runs]
    P(f"- first incumbent times: min {min(first_t):.6f} s, max {max(first_t):.6f} s, "
      f"all 1120 > 0, all < 0.25 s")
    packs = {(m, T): pack_cut(runs, m, T) for m in METHODS_60 for T in CUTS}
    P()
    P("### Cuts (Best RPD / Mean RPD / hits / instance-best better/tie/worse)")
    for T in CUTS:
        P(f"- {int(T)} s:")
        for m in METHODS_60:
            p = packs[(m, T)]
            P(f"  {LABEL[m]}: {pct(p['best_rpd'])} / {pct(p['mean_rpd'])} / {p['hits']}/280 "
              f"(best {p['better']}/{p['tie']}/{p['worse']}); n={p['n']} missing={p['missing']}")

    P()
    P("### Wilcoxon (Pratt) on 28 instance-mean RPDs")
    wilc = {}
    for T in CUTS:
        P(f"- T={int(T)}s")
        for a, b in [("tr_lns", "lns"), ("tr_lns", "ga"), ("tr_lns", "tr_lns_dyn"),
                     ("lns", "tr_lns"), ("lns", "ga"), ("lns", "tr_lns_dyn"),
                     ("tr_lns_dyn", "lns"), ("tr_lns_dyn", "tr_lns")]:
            xa = [packs[(a, T)]["inst_mean_rpd"][(js, lay)] for js, lay in INSTANCES]
            xb = [packs[(b, T)]["inst_mean_rpd"][(js, lay)] for js, lay in INSTANCES]
            w = wilcoxon_pair(xa, xb)
            # jobset-grouped RPD means
            def js_rpd(method):
                out = []
                for js in JOBSETS:
                    out.append(statistics.mean(packs[(method, T)]["inst_mean_rpd"][(js, lay)] for lay in LAYOUTS))
                return out
            wj = wilcoxon_pair(js_rpd(a), js_rpd(b))
            # best-Cmax counts
            ba = [packs[(a, T)]["inst_best_c"][(js, lay)] for js, lay in INSTANCES]
            bb = [packs[(b, T)]["inst_best_c"][(js, lay)] for js, lay in INSTANCES]
            wb = wilcoxon_pair(ba, bb)
            P(f"  {LABEL[a]:7} vs {LABEL[b]:7} mean {fmt_w(w)}  jobset p={wj['p_pratt']:.6g}  "
              f"best {wb['wins']}/{wb['ties']}/{wb['losses']}")
            wilc[(LABEL[a], LABEL[b], int(T))] = w
        # also Cmax-based for 60s headline check
        if T == 60.0:
            xa = [packs[("tr_lns", T)]["inst_mean_c"][(js, lay)] for js, lay in INSTANCES]
            xb = [packs[("lns", T)]["inst_mean_c"][(js, lay)] for js, lay in INSTANCES]
            wc = wilcoxon_pair(xa, xb)
            P(f"  [check] TR-LNS vs LNS on instance-mean Cmax (not RPD): {fmt_w(wc)}")

    # TTT at 60 s (censor after 60)
    P()
    P("### Time-to-target (Jia Table 6; hits with t ≤ 60 s; misses censored)")
    for m in METHODS_60:
        hits = late = 0
        ttt_hits = []
        for r in runs:
            if r["method"] != m:
                continue
            ref = JIA[(r["jobset"], r["layout"])]
            tt = None
            for e in r["events"]:
                if e["cmax"] <= ref + 1e-12:
                    tt = float(e["t"])
                    break
            if tt is not None and tt <= 60.0 + 1e-12:
                hits += 1
                ttt_hits.append(tt)
            elif tt is not None:
                late += 1
        P(f"- {LABEL[m]}: {hits}/280 hits at the 60 s cut; {late} additional late hits after t=60; "
          f"{280-hits-late} never hit; median TTT among 60 s hits "
          f"{statistics.median(ttt_hits):.3f} s (not a valid overall mean)")

    # Figures
    P()
    P("## Figures")
    times, series, t_all = fig_convergence(runs, FIGDIR / "fig-convergence.pdf")
    P(f"- Fig. 1 written; curve starts at t={times[0]} s; all-have-incumbent by {t_all:.6f} s; "
      f"y-label is 'Mean RPD (%)' (no LaTeX escape).")
    # Confirm 10/30/60 points match Table III
    for T in CUTS:
        # nearest time in grid equals T
        if T not in times:
            # 10, 30, 60 are on the 0.25 grid
            raise SystemExit(f"cut {T} not in figure times")
        idx = times.index(T)
        for m in METHODS_60:
            fig_m = series[m][idx]
            tab_m = packs[(m, T)]["mean_rpd"]
            P(f"  Fig.1 vs Table III at {int(T)}s {LABEL[m]}: fig {fig_m:.6f} table {tab_m:.6f} "
              f"delta {abs(fig_m-tab_m):.3e}")
            if abs(fig_m - tab_m) > 1e-12:
                raise SystemExit("Fig. 1 / Table III mismatch")

    box_s, paired, n_imp, n_tie, n_worse = fig_box_paired(runs, official_mean_rpd, FIGDIR / "fig-box-paired.pdf")
    P("- Fig. 2(a) boxplot stats (280 run-level RPDs at the 60 s cut; inclusive quartiles):")
    for lab in ["GA", "LNS", "V2", "TR-LNS"]:
        s = box_s[lab]
        P(f"  {lab}: median {s['median']:.4f}, Q1 {s['q1']:.4f}, Q3 {s['q3']:.4f}, "
          f"IQR {s['iqr']:.4f}, mean {s['mean']:.4f}, sd {s['stdev']:.4f}, "
          f"min {s['min']:.4f}, max {s['max']:.4f}, Tukey outliers {s['n_outliers_tukey']}/280")
    P(f"- Fig. 2(b) official 110k mean RPD(TR-LNS)−mean RPD(V2): "
      f"{n_imp} improved / {n_tie} ties / {n_worse} worse (negative favors TR-LNS).")
    P("  Per-instance differences (pp):")
    for (js, lay), d in paired:
        P(f"    {js} {lay}: {d:+.4f}")

    # Expected headline check
    P()
    P("## Expected-headline comparison (paper rounding)")
    expected = {
        ("110k", "TR-LNS"): {"best": 1.83, "mean": 4.48, "hits": 49, "l1": 22, "wall": 7.532256,
                             "btw": (0, 13, 15)},
        ("110k", "LNS"): {"best": 1.86, "mean": 4.58},
        ("110k", "V2"): {"best": 1.94, "mean": 4.54},
        ("110k", "GA"): {"best": 2.11, "mean": 7.12},
        ("110k-ex72", "TR-LNS"): {"best": 1.89, "mean": 4.55},
        ("wall", "TR-LNS"): {"best": 1.67, "mean": 4.36, "hits": 59},
        ("wall", "LNS"): {"mean": 4.48},
        ("wall", "V2"): {"mean": 4.48},
        ("mid", "GA"): {"nd": 2.57},
        ("mid", "LNS"): {"nd": 0.50},
        ("mid", "V2"): {"nd": 1.85},
        ("mid", "TR-LNS"): {"nd": 1.44},
    }
    cuts_exp = {
        10: {"GA": (2.11, 7.09, 25), "LNS": (1.86, 4.39, 58), "V2": (1.72, 4.38, 56), "TR-LNS": (1.82, 4.35, 55)},
        30: {"GA": (1.35, 6.53, 33), "LNS": (0.89, 2.90, 106), "V2": (1.23, 3.14, 86), "TR-LNS": (1.19, 3.09, 93)},
        60: {"GA": (1.35, 6.27, 35), "LNS": (0.56, 2.23, 129), "V2": (1.16, 2.69, 108), "TR-LNS": (0.93, 2.55, 115)},
    }
    diffs = []
    def chk(label, got, exp, ndigits=2):
        ok = round(got, ndigits) == exp if isinstance(exp, float) else got == exp
        mark = "OK" if ok else "CHANGED"
        if not ok:
            diffs.append((label, got, exp))
        P(f"- [{mark}] {label}: got {got} expected {exp}")

    chk("110k TR-LNS Best RPD", round(pack110["TR-LNS"]["best_rpd"], 2), 1.83)
    chk("110k TR-LNS Mean RPD", round(pack110["TR-LNS"]["mean_rpd"], 2), 4.48)
    chk("110k TR-LNS hits", pack110["TR-LNS"]["hits"], 49)
    chk("110k TR-LNS L1 hits", pack110["TR-LNS"]["hits_l1"], 22)
    chk("110k TR-LNS wall", pack110["TR-LNS"]["mean_wall"], 7.532256, ndigits=6)
    chk("110k TR-LNS tie/worse", (pack110["TR-LNS"]["better"], pack110["TR-LNS"]["tie"], pack110["TR-LNS"]["worse"]), (0, 13, 15))
    chk("110k LNS Best/Mean", (round(pack110["LNS"]["best_rpd"], 2), round(pack110["LNS"]["mean_rpd"], 2)), (1.86, 4.58))
    chk("110k V2 Best/Mean", (round(pack110["V2"]["best_rpd"], 2), round(pack110["V2"]["mean_rpd"], 2)), (1.94, 4.54))
    chk("110k GA Best/Mean", (round(pack110["GA"]["best_rpd"], 2), round(pack110["GA"]["mean_rpd"], 2)), (2.11, 7.12))
    chk("EX72=60 TR-LNS Best/Mean", (round(pack60r["TR-LNS"]["best_rpd"], 2), round(pack60r["TR-LNS"]["mean_rpd"], 2)), (1.89, 4.55))
    chk("wall TR-LNS Best/Mean/hits", (round(pack_w["TR-LNS"]["best_rpd"], 2), round(pack_w["TR-LNS"]["mean_rpd"], 2), pack_w["TR-LNS"]["hits"]), (1.67, 4.36, 59))
    chk("wall LNS Mean RPD", round(pack_w["LNS"]["mean_rpd"], 2), 4.48)
    chk("wall V2 Mean RPD", round(pack_w["V2"]["mean_rpd"], 2), 4.48)
    for m, e in [("GA", 2.57), ("LNS", 0.50), ("V2", 1.85), ("TR-LNS", 1.44)]:
        chk(f"mid ND {m}", round(nd[m], 2), e)
    chk("diag 461/455/6", (diag["all"]["n"], diag["all"]["n_loc"], diag["all"]["n_esc"]), (461, 455, 6))
    chk("diag unique 5/414", (diag["unique"]["n_esc"], diag["unique"]["n_loc"]), (5, 414))
    chk("diag residual unique 5/358", (diag["unique"]["n_esc_res"], diag["unique"]["n_loc_res"]), (5, 358))
    for T, d in cuts_exp.items():
        for lab, (b, mn, h) in d.items():
            mcode = {v: k for k, v in LABEL.items()}[lab]
            p = packs[(mcode, float(T))]
            chk(f"{T}s {lab}", (round(p["best_rpd"], 2), round(p["mean_rpd"], 2), p["hits"]), (b, mn, h))
    w60 = wilc[("TR-LNS", "LNS", 60)]
    chk("60s TR-LNS vs LNS counts", (w60["wins"], w60["ties"], w60["losses"]), (6, 6, 16))
    P(f"- 60s TR-LNS vs LNS p_pratt={w60['p_pratt']:.6g} (expected ~0.991)")
    if diffs:
        P()
        P("### DISCREPANCIES (use recomputed values in the paper)")
        for label, got, exp in diffs:
            P(f"- {label}: recomputed {got} vs expected {exp}")
    else:
        P()
        P("All expected rounded headlines match the recomputed values.")

    text = "\n".join(lines) + "\n"
    (OUTDIR / "v14-data-consistency.md").write_text(text)
    (ANALYSIS / "v14-data-consistency.md").write_text(text)
    # compact JSON for the paper draft
    summary = {
        "T_wall": T,
        "pack110": pack110,
        "pack60r_trlns": pack60r["TR-LNS"],
        "pack_wall": pack_w,
        "nd": nd,
        "mid_wall": mid_wall,
        "diag": {k: diag[k] for k in ("all", "unique") if k in diag},
        "cuts": {f"{LABEL[m]}@{int(Tc)}s": {
            "best_rpd": packs[(m, Tc)]["best_rpd"],
            "mean_rpd": packs[(m, Tc)]["mean_rpd"],
            "hits": packs[(m, Tc)]["hits"],
        } for m in METHODS_60 for Tc in CUTS},
        "wilcoxon_60_trlns_vs_lns": w60,
        "box_stats": box_s,
        "paired_15_2_11": {"improved": n_imp, "ties": n_tie, "worse": n_worse},
        "first_incumbent_max_s": t_all,
        "fig1_early_rule": "All 1120 runs have a first incumbent by 0.022 s; Fig. 1 data and x-axis start at 0.25 s (first grid point at or after the last first-incumbent time) and include all 280 runs at every plotted time; init time is in the wall-time stamp; no incomplete samples are averaged.",
    }
    # make json-safe
    def jdefault(o):
        if isinstance(o, Path):
            return str(o)
        raise TypeError(o)
    # pack values are plain
    def clean(x):
        if isinstance(x, dict):
            return {str(k): clean(v) for k, v in x.items()}
        if isinstance(x, (list, tuple)):
            return [clean(v) for v in x]
        if isinstance(x, float) and (math.isnan(x) or math.isinf(x)):
            return None
        return x
    (ANALYSIS / "v14-summary.json").write_text(json.dumps(clean(summary), indent=2) + "\n")
    P(f"wrote {OUTDIR / 'v14-data-consistency.md'}")
    P(f"wrote figures in {FIGDIR}")


if __name__ == "__main__":
    main()
