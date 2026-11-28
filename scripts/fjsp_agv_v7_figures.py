#!/usr/bin/env python3
"""Compact IEEE comparison figures from official CSVs. Never invents numbers."""
from __future__ import annotations

import argparse
import csv
import statistics
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "scripts"))
from fjsp_agv_fair_v4_tables import JIA, INSTANCES, BUDGET, ingest, rpd_pack  # type: ignore

OUT = ROOT / "docs/ieee-build/figures"


def load_mid(path: Path):
    by = defaultdict(list)
    wall = defaultdict(list)
    if not path.exists():
        return by, wall
    with path.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r.get("error") or r.get("best") in ("", None):
                continue
            if r.get("layout") not in ("FAST", "") and not str(r.get("layout", "")).startswith("FAST"):
                # mid-size runner uses layout FAST
                if r.get("jobset", "").startswith("Mk"):
                    pass
                else:
                    continue
            key = (r["jobset"], r["method"])
            by[key].append(float(r["best"]))
            if r.get("wall_s"):
                wall[key].append(float(r["wall_s"]))
    return by, wall


def mid_nd(by, methods, instances):
    means = {}
    for inst in instances:
        for m in methods:
            xs = by.get((inst, m), [])
            if xs:
                means[(inst, m)] = statistics.mean(xs)
    nd = {m: [] for m in methods}
    per = {inst: {} for inst in instances}
    for inst in instances:
        vals = [means[(inst, m)] for m in methods if (inst, m) in means]
        if not vals:
            continue
        best = min(vals)
        for m in methods:
            if (inst, m) not in means:
                continue
            d = 100.0 * (means[(inst, m)] - best) / best
            nd[m].append(d)
            per[inst][m] = d
    return per, {m: (statistics.mean(v) if v else None) for m, v in nd.items()}


def style():
    plt.rcParams.update({
        "font.family": "serif",
        "font.size": 8,
        "axes.labelsize": 8,
        "xtick.labelsize": 7.5,
        "ytick.labelsize": 7.5,
        "legend.fontsize": 7,
        "axes.linewidth": 0.6,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
    })


COLORS = {
    "ga": "#7a7a7a",
    "lns": "#4c78a8",
    "V2": "#f58518",
    "V4": "#54a24b",
    "V1": "#b279a2",
    "V3": "#eeca3b",
}
LABELS = {
    "ga": "GA",
    "lns": "Conv. LNS",
    "V2": "V2",
    "V4": "TR-LNS",
    "V1": "V1",
    "V3": "V3",
}


def grouped_bars(ax, series, metric_names, methods, ylabel, title=None):
    """series[metric][method] -> float."""
    n_m = len(methods)
    n_g = len(metric_names)
    width = 0.18 if n_m <= 4 else 0.14
    x = list(range(n_g))
    for i, m in enumerate(methods):
        xs = [xi + (i - (n_m - 1) / 2) * width for xi in x]
        ys = [series[met][m] for met in metric_names]
        ax.bar(xs, ys, width=width * 0.95, color=COLORS[m], label=LABELS[m], edgecolor="none")
        ymax = max(ys) if ys else 1
        for xx, yy in zip(xs, ys):
            off = (0.12 if (i % 2) else 0.03) * max(1.0, ymax / 8)
            ax.text(xx, yy + off, f"{yy:.2f}", ha="center", va="bottom", fontsize=5)
    ax.set_xticks(x)
    ax.set_xticklabels(metric_names)
    ax.set_ylabel(ylabel)
    if title:
        ax.set_title(title, fontsize=8, pad=2)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis="y", linewidth=0.3, color="#dddddd")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ex-csv", action="append", default=[], help="jobset,layout,method mapped CSVs")
    ap.add_argument("--mid-csv", default="", help="mid-size runs.csv")
    ap.add_argument("--ablation-csv", default="", help="optional V1/V3 runs.csv")
    ap.add_argument("--out", default=str(OUT / "v7-comparison.pdf"))
    ap.add_argument("--ga-csv", default="", help="GA CSV if not in --ex-csv")
    args = ap.parse_args()

    # Default v4/v5 paths for a layout dry-run; official v7 figures must pass v7 CSVs.
    ex_paths = [Path(p) for p in args.ex_csv] or [
        ROOT / "results/fair_v4_baselines/runs.csv",
        ROOT / "results/fair_v4/runs.csv",
    ]
    mid_path = Path(args.mid_csv) if args.mid_csv else ROOT / "results/fair_v5_midsize/runs.csv"
    abl_path = Path(args.ablation_csv) if args.ablation_csv else ROOT / "results/fair_p1_ablation/runs.csv"
    v1_path = ROOT / "results/fair_p0/runs.csv"

    by, wall = defaultdict(list), defaultdict(list)
    maps = [
        (ROOT / "results/fair_v4_baselines/runs.csv", {"ga": "ga", "lns": "lns"}),
        (ROOT / "results/fair_v4/runs.csv", {"tr_lns_dyn": "V2", "tr_lns": "V4"}),
        (ROOT / "results/fair_p1_ablation/runs.csv", {"tr_lns_route_pos": "V3"}),
        (ROOT / "results/fair_p0/runs.csv", {"tj_lns": "V1"}),
    ]
    # If user passed CSVs, prefer method names from those files with a standard map.
    if args.ex_csv:
        maps = []
        for p in ex_paths:
            maps.append((Path(p), {
                "ga": "ga", "lns": "lns",
                "tr_lns_dyn": "V2", "tr_lns": "V4",
                "tr_lns_route_pos": "V3", "tr_lns_pos": "V1", "tj_lns": "V1",
            }))
        if args.ga_csv:
            maps.append((Path(args.ga_csv), {"ga": "ga"}))
        if args.ablation_csv:
            maps.append((abl_path, {"tr_lns_route_pos": "V3", "tr_lns_pos": "V1", "tj_lns": "V1"}))

    for path, mmap in maps:
        if not path.exists():
            continue
        b, w = ingest(path, mmap)
        for k, v in b.items():
            by[k].extend(v)
        for k, v in w.items():
            wall[k].extend(v)

    packs = {}
    for m in ("ga", "lns", "V1", "V2", "V3", "V4"):
        try:
            packs[m] = rpd_pack(by, m, JIA)
        except Exception:
            continue

    mid_by, mid_wall = load_mid(mid_path)
    mid_methods_raw = ["ga", "lns", "tr_lns_dyn", "tr_lns"]
    mid_instances = ["Mk01", "Mk02", "Mk04", "Mk05", "Mk07", "Mk03"]
    mid_per, mid_avg = mid_nd(mid_by, mid_methods_raw, mid_instances)
    mid_map = {"ga": "ga", "lns": "lns", "tr_lns_dyn": "V2", "tr_lns": "V4"}

    style()
    fig, axes = plt.subplots(1, 3, figsize=(7.16, 1.28))

    # (a) 28-instance RPD
    ax = axes[0]
    methods_a = [m for m in ("ga", "lns", "V2", "V4") if m in packs]
    series = {
        "Mean RPD": {m: packs[m]["mean_rpd"] for m in methods_a},
        "Best RPD": {m: packs[m]["best_rpd"] for m in methods_a},
    }
    grouped_bars(ax, series, ["Mean RPD", "Best RPD"], methods_a, "RPD (%)")
    ax.legend(frameon=False, ncol=2, loc="upper right", borderpad=0.15, handlelength=1.0, labelspacing=0.2)
    ax.set_ylim(0, max(series["Mean RPD"].values()) * 1.22)
    ax.set_title("(a) 28 EX instances", fontsize=8, pad=3)

    # (b) 2x2 ablation mean/best
    ax = axes[1]
    methods_b = [m for m in ("V1", "V2", "V3", "V4") if m in packs]
    series = {
        "Mean RPD": {m: packs[m]["mean_rpd"] for m in methods_b},
        "Best RPD": {m: packs[m]["best_rpd"] for m in methods_b},
    }
    grouped_bars(ax, series, ["Mean RPD", "Best RPD"], methods_b, "RPD (%)")
    ax.legend(frameon=False, ncol=2, loc="upper right", borderpad=0.15, handlelength=1.0, labelspacing=0.2)
    ax.set_ylim(0, max(series["Mean RPD"].values()) * 1.22)
    ax.set_title("(b) Assignment / route ablation", fontsize=8, pad=3)

    # (c) mid-size ND
    ax = axes[2]
    if any(mid_per[i] for i in mid_instances):
        methods_c = ["lns", "V2", "V4", "ga"]
        raw = ["lns", "tr_lns_dyn", "tr_lns", "ga"]
        import numpy as np
        x = list(range(len(mid_instances)))
        width = 0.18
        for i, (rm, m) in enumerate(zip(raw, methods_c)):
            xs = [xi + (i - 1.5) * width for xi in x]
            ys = [mid_per[inst].get(rm, 0.0) for inst in mid_instances]
            ax.bar(xs, ys, width=width * 0.95, color=COLORS[m], label=LABELS[m], edgecolor="none")
        ax.set_xticks(x)
        ax.set_xticklabels(mid_instances, fontsize=7)
        ax.set_ylabel("ND (%)")
        ax.legend(frameon=False, ncol=2, loc="upper left", borderpad=0.15, handlelength=1.0, labelspacing=0.2, fontsize=6)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(axis="y", linewidth=0.3, color="#dddddd")
        ax.set_title("(c) Mid-size per-instance ND", fontsize=8, pad=3)
    else:
        ax.set_axis_off()
        ax.set_title("(c) Mid-size ND (no CSV)", fontsize=8)

    fig.tight_layout(pad=0.35, w_pad=0.55)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=300, bbox_inches="tight", pad_inches=0.02)
    fig.savefig(out.with_suffix(".png"), dpi=200, bbox_inches="tight", pad_inches=0.02)
    print("wrote", out)
    print("EX packs:", {m: (round(p["best_rpd"], 2), round(p["mean_rpd"], 2), p.get("hits")) for m, p in packs.items()})
    print("mid ND means:", mid_avg)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
