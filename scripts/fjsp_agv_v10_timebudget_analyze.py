#!/usr/bin/env python3
"""Summarise v10 60 s trajectories and write vector figures / cut tables.

Reads results/fair_v10_timebudget/ only. Does not overwrite official fair_v7* CSVs.
Missed Time-to-Target runs are censored and never averaged only over hits.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator

# IEEE-friendly fonts: Times/Nimbus, TrueType (Type 42), no Type 3 bitmaps.
matplotlib.rcParams.update({
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "font.family": "serif",
    "font.serif": ["Nimbus Roman", "Times New Roman", "Times", "DejaVu Serif"],
    "mathtext.fontset": "stix",
    "axes.unicode_minus": False,
})

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "scripts"))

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

METHODS = ["ga", "lns", "tr_lns_dyn", "tr_lns"]
LABEL = {
    "ga": "GA",
    "lns": "LNS",
    "tr_lns_dyn": "V2",
    "tr_lns": "TR-LNS",
}
COLOR = {
    "ga": "#7a7a7a",
    "lns": "#1f77b4",
    "tr_lns_dyn": "#ff7f0e",
    "tr_lns": "#d62728",
}
LS = {"ga": ":", "lns": "--", "tr_lns_dyn": "-.", "tr_lns": "-"}
CUTS = (10.0, 30.0, 60.0)
SEEDS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 42]
JOBSETS = ["Jobset01", "Jobset02", "Jobset04", "Jobset05", "Jobset07", "Jobset08", "Jobset09"]
LAYOUTS = ["Layout1", "Layout2", "Layout3", "Layout4"]
INSTANCES = [(js, lay) for js in JOBSETS for lay in LAYOUTS]


def rpd(c, ref):
    return 100.0 * (c - ref) / ref


def load_traj(path: Path):
    ev = []
    final = None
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
    """Last improving incumbent with time <= t, or None if none yet."""
    best = None
    for e in events:
        if e["t"] <= t + 1e-12:
            best = e
        else:
            break
    return best


def collect(out: Path):
    csv_path = out / "runs.csv"
    traj_dir = out / "trajectories"
    runs = []
    with csv_path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row.get("error"):
                continue
            if row["best"] in ("", None):
                continue
            js, lay, method = row["jobset"], row["layout"], row["method"]
            seed = int(row["seed"])
            tfile = traj_dir / row["traj_file"]
            if not tfile.exists():
                raise SystemExit(f"missing trajectory {tfile}")
            ev, final = load_traj(tfile)
            # include the first event; if finalize added a later same cmax, ignore for steps
            if not ev:
                raise SystemExit(f"no incumbent events in {tfile}")
            wall = float(row["wall_s"])
            best = float(row["best"])
            evals = int(float(row["evals"]))
            hit_cap = int(row.get("hit_cap") or 0)
            runs.append({
                "jobset": js, "layout": lay, "method": method, "seed": seed,
                "wall_s": wall, "best": best, "evals": evals, "hit_cap": hit_cap,
                "events": ev, "final": final,
            })
    return runs


def cut_cmax(run, T):
    ev = run["events"]
    rec = incumbent_at(ev, T)
    if rec is None:
        return None
    # If the run finished well before T, do not invent a value at T.
    # Allow a small undershoot relative to the horizon (iteration-boundary stop).
    if run["wall_s"] + 1.0 < T and ev[-1]["t"] + 1.0 < T:
        return None
    return float(rec["cmax"])


def pack_at(runs, method, T):
    """Best/mean RPD and hits at cut T over 28 instances x 10 seeds."""
    by = defaultdict(list)
    walls = []
    evals = []
    hits = 0
    n = 0
    missing = 0
    for r in runs:
        if r["method"] != method:
            continue
        c = cut_cmax(r, T)
        if c is None:
            missing += 1
            continue
        ref = JIA[(r["jobset"], r["layout"])]
        by[(r["jobset"], r["layout"])].append(c)
        walls.append(r["wall_s"])
        evals.append(r["evals"])
        n += 1
        if abs(c - ref) <= 1e-12 or c <= ref + 1e-12:
            hits += 1
    if missing:
        print(f"WARN {method} T={T}: {missing} runs without a cut", flush=True)
    bests, means = [], []
    for js, lay in INSTANCES:
        xs = by.get((js, lay), [])
        if len(xs) != 10:
            print(f"WARN incomplete {method} {js} {lay} T={T} n={len(xs)}", flush=True)
            if not xs:
                continue
        bests.append(rpd(min(xs), JIA[(js, lay)]))
        means.append(statistics.mean(rpd(x, JIA[(js, lay)]) for x in xs))
    return {
        "best_rpd": statistics.mean(bests) if bests else float("nan"),
        "mean_rpd": statistics.mean(means) if means else float("nan"),
        "hits": hits,
        "n": n,
        "mean_wall": statistics.mean(walls) if walls else float("nan"),
        "mean_evals": statistics.mean(evals) if evals else float("nan"),
        "hit_cap": sum(1 for r in runs if r["method"] == method and r["hit_cap"]),
        "by": by,
    }


def ttt(run):
    """First time to published Jia reference; None if censored."""
    ref = JIA[(run["jobset"], run["layout"])]
    for e in run["events"]:
        if e["cmax"] <= ref + 1e-12:
            return float(e["t"])
    return None


def write_tables(packs, out: Path):
    lines = []
    lines.append("% Auto-generated from results/fair_v10_timebudget; do not edit by hand.\n")
    lines.append("\\begin{table}[!t]\n\\centering\n")
    lines.append(
        "\\caption{Unified time-budget cuts from one $60$\\,s trajectory per run "
        "(safety cap $10{,}000{,}000$ evaluations). RPD is versus the 28 IVNDGA values. "
        "Hits are out of 280. The short $T=7.53$\\,s study in Table~\\ref{tab:wall} is not this experiment.}\n"
    )
    lines.append("\\label{tab:cuts}\n\\scriptsize\n\\setlength{\\tabcolsep}{2.2pt}\n")
    lines.append("\\begin{tabular}{llcccc}\n\\toprule\n")
    lines.append("Cut & Algorithm & Best RPD & Mean RPD & Hits & Mean evals \\\\\n\\midrule\n")
    for T in CUTS:
        first = True
        for m in METHODS:
            p = packs[(m, T)]
            lab = LABEL[m]
            cut = f"${int(T)}$\\,s" if first else ""
            first = False
            lines.append(
                f"{cut} & {lab} & {p['best_rpd']:.2f}\\% & {p['mean_rpd']:.2f}\\% & "
                f"{p['hits']}/280 & {p['mean_evals']:,.0f} \\\\\n"
            )
        if T != CUTS[-1]:
            lines.append("\\midrule\n")
    lines.append("\\bottomrule\n\\end{tabular}\n\\end{table}\n")
    (out / "fair-v10-cuts.tex").write_text("".join(lines))


def fig_convergence(runs, figpath: Path, tmax=60.0, step=0.25):
    times = [i * step for i in range(int(tmax / step) + 1)]
    fig, ax = plt.subplots(figsize=(3.4, 2.12))
    for m in METHODS:
        ys = []
        subset = [r for r in runs if r["method"] == m]
        for t in times:
            rpds = []
            for r in subset:
                rec = incumbent_at(r["events"], t)
                if rec is None:
                    continue
                if r["wall_s"] + 1.0 < t and r["events"][-1]["t"] + 1.0 < t:
                    continue
                rpds.append(rpd(rec["cmax"], JIA[(r["jobset"], r["layout"])]))
            ys.append(statistics.mean(rpds) if rpds else float("nan"))
        ax.plot(
            times, ys, color=COLOR[m], linestyle=LS[m], linewidth=1.4,
            label=LABEL[m], zorder=3 if m == "tr_lns" else 2,
        )
    ax.set_xlabel("Wall time (s)", fontsize=8)
    ax.set_ylabel("Mean RPD (\\%)", fontsize=8)
    ax.set_xlim(0, tmax)
    ax.set_ylim(bottom=0)
    ax.xaxis.set_major_locator(MultipleLocator(10))
    ax.grid(True, linewidth=0.4, alpha=0.5)
    ax.legend(fontsize=7, frameon=False, loc="upper right")
    ax.tick_params(labelsize=7)
    fig.tight_layout(pad=0.25)
    figpath.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(figpath, format="pdf")
    fig.savefig(figpath.with_suffix(".png"), dpi=160)
    plt.close(fig)


def fig_box_paired(runs, packs60, official_means, figpath: Path):
    """(a) 60 s per-run RPD boxplots; (b) official 110k instance-mean RPD(TR-LNS)-RPD(V2)."""
    fig, axes = plt.subplots(1, 2, figsize=(3.4, 2.12), gridspec_kw={"width_ratios": [1.05, 1]})

    ax = axes[0]
    data, labels, colors = [], [], []
    for m in METHODS:
        xs = []
        for r in runs:
            if r["method"] != m:
                continue
            c = cut_cmax(r, 60.0)
            if c is None:
                continue
            xs.append(rpd(c, JIA[(r["jobset"], r["layout"])]))
        data.append(xs)
        labels.append(LABEL[m])
        colors.append(COLOR[m])
    try:
        bp = ax.boxplot(data, tick_labels=labels, patch_artist=True, widths=0.55, showfliers=True)
    except TypeError:
        bp = ax.boxplot(data, labels=labels, patch_artist=True, widths=0.55, showfliers=True)
    for patch, col in zip(bp["boxes"], colors):
        patch.set_facecolor(col)
        patch.set_alpha(0.35)
        patch.set_edgecolor(col)
    for med in bp["medians"]:
        med.set_color("black")
        med.set_linewidth(1.1)
    ax.set_ylabel("Per-run RPD at 60 s (\\%)", fontsize=7)
    ax.tick_params(labelsize=6)
    ax.grid(True, axis="y", linewidth=0.4, alpha=0.5)
    ax.set_title("(a)", fontsize=8, loc="left")

    ax = axes[1]
    diffs = []
    names = []
    for js, lay in INSTANCES:
        # prefer official 110k means if provided, else 60 s instance means
        if official_means is not None:
            a = official_means[("tr_lns", js, lay)]
            b = official_means[("tr_lns_dyn", js, lay)]
        else:
            a = statistics.mean(
                rpd(x, JIA[(js, lay)]) for x in packs60[("tr_lns", 60.0)]["by"][(js, lay)]
            )
            b = statistics.mean(
                rpd(x, JIA[(js, lay)]) for x in packs60[("tr_lns_dyn", 60.0)]["by"][(js, lay)]
            )
        diffs.append(a - b)
        names.append(js[-2:] + lay[-1])
    colors = ["#d62728" if d < 0 else "#1f77b4" for d in diffs]
    ax.bar(range(len(diffs)), diffs, color=colors, width=0.8)
    ax.axhline(0.0, color="black", linewidth=0.6)
    ax.set_ylabel("Mean RPD(TR-LNS)$-$Mean RPD(V2)", fontsize=6.5)
    ax.set_xticks([])
    ax.tick_params(labelsize=6)
    ax.grid(True, axis="y", linewidth=0.4, alpha=0.5)
    ax.set_title("(b)", fontsize=8, loc="left")
    fig.tight_layout(pad=0.25)
    fig.savefig(figpath, format="pdf")
    fig.savefig(figpath.with_suffix(".png"), dpi=160)
    plt.close(fig)


def official_instance_means():
    """Mean RPD per instance from official 110k CSVs (route-operator panel)."""
    import csv as csvlib
    files = {
        "tr_lns": ROOT / "results/fair_v7/runs.csv",
        "tr_lns_dyn": ROOT / "results/fair_v7/runs.csv",
    }
    raw = defaultdict(list)
    path = ROOT / "results/fair_v7/runs.csv"
    with path.open(newline="", encoding="utf-8") as f:
        for r in csvlib.DictReader(f):
            if r.get("error") or r["best"] in ("", None):
                continue
            if int(float(r["budget"])) != 110000:
                continue
            m = r["method"]
            if m not in ("tr_lns", "tr_lns_dyn"):
                continue
            raw[(m, r["jobset"], r["layout"])].append(float(r["best"]))
    out = {}
    for m, js, lay in list(raw):
        ref = JIA[(js, lay)]
        xs = raw[(m, js, lay)]
        if len(xs) != 10:
            continue
        out[(m, js, lay)] = statistics.mean(rpd(x, ref) for x in xs)
    return out


def ttt_report(runs, out: Path):
    rows = []
    lines = ["# Time-to-target (Jia Table 6). Misses are censored; do not average only over hits.\n"]
    for m in METHODS:
        times = []
        hits = 0
        n = 0
        for r in runs:
            if r["method"] != m:
                continue
            n += 1
            tt = ttt(r)
            if tt is None:
                rows.append({**{k: r[k] for k in ("jobset", "layout", "method", "seed", "wall_s", "best")},
                             "ttt_s": "", "hit": 0})
            else:
                hits += 1
                times.append(tt)
                rows.append({**{k: r[k] for k in ("jobset", "layout", "method", "seed", "wall_s", "best")},
                             "ttt_s": f"{tt:.4f}", "hit": 1})
        lines.append(
            f"- {LABEL[m]}: {hits}/{n} hits within the 60 s horizon"
            + (f"; median TTT among hits = {statistics.median(times):.3f} s (not a valid overall mean)"
               if times else "")
            + f"; {n-hits} censored misses.\n"
        )
    (out / "time-to-target.md").write_text("".join(lines))
    with (out / "time-to-target.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["jobset", "layout", "method", "seed", "wall_s", "best", "ttt_s", "hit"])
        w.writeheader()
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "results" / "fair_v10_timebudget"))
    ap.add_argument("--figdir", default=str(ROOT / "docs/ieee-build/wip-v10/figures"))
    args = ap.parse_args()
    out = Path(args.out)
    runs = collect(out)
    print(f"loaded {len(runs)} completed runs from {out}", flush=True)
    packs = {(m, T): pack_at(runs, m, T) for m in METHODS for T in CUTS}
    for m, T in packs:
        p = packs[(m, T)]
        print(
            f"  {LABEL[m]:7} T={int(T):2}s  best={p['best_rpd']:.2f}% mean={p['mean_rpd']:.2f}% "
            f"hits={p['hits']}/280 n={p['n']} hit_cap={p['hit_cap']} mean_evals={p['mean_evals']:.0f}",
            flush=True,
        )
    write_tables(packs, out)
    ttt_report(runs, out)
    figdir = Path(args.figdir)
    fig_convergence(runs, figdir / "fig-convergence.pdf")
    official = official_instance_means()
    fig_box_paired(runs, packs, official, figdir / "fig-box-paired.pdf")
    # JSON summary
    summary = {
        f"{m}@{int(T)}s": {
            k: packs[(m, T)][k]
            for k in ("best_rpd", "mean_rpd", "hits", "n", "mean_wall", "mean_evals", "hit_cap")
        }
        for m in METHODS for T in CUTS
    }
    (out / "cuts-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print("wrote figures, cuts table, TTT report", flush=True)


if __name__ == "__main__":
    main()
