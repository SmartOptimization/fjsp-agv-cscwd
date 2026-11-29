#!/usr/bin/env python3
"""Vector figures for the v9 paper, generated only from existing logs."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
from matplotlib.colors import LinearSegmentedColormap, Normalize
import numpy as np

ROOT = Path("/workspace/fjsp-agv-cscwd")
OUT = ROOT / "docs/ieee-build/wip-v9/figures"
OUT.mkdir(parents=True, exist_ok=True)

# IEEE-ish typography (Nimbus Roman is the Times clone available here)
mpl.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Nimbus Roman", "Times New Roman", "Times", "DejaVu Serif"],
    "font.size": 8,
    "axes.labelsize": 8,
    "axes.titlesize": 8,
    "xtick.labelsize": 7.5,
    "ytick.labelsize": 7.5,
    "legend.fontsize": 7,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "axes.linewidth": 0.5,
    "xtick.major.width": 0.5,
    "ytick.major.width": 0.5,
    "figure.dpi": 300,
    "mathtext.fontset": "stix",
    "text.usetex": False,
})

JOBSETS = ["Jobset01", "Jobset02", "Jobset04", "Jobset05", "Jobset07", "Jobset08", "Jobset09"]
LAYOUTS = ["Layout1", "Layout2", "Layout3", "Layout4"]
JS_LAB = ["J01", "J02", "J04", "J05", "J07", "J08", "J09"]
LAY_LAB = ["L1", "L2", "L3", "L4"]

# Colour-blind-safe
INCUMBENT = "#F0C05A"  # gold
IMPROVED = "#4C9A70"   # green
WORSE = "#DCE6F2"      # pale blue
SINGLE = "#E07A5F"     # muted coral for single-op neighbours of job 5
GRID = "#444444"


def fig1_matrix_and_gantt():
    data = json.loads((ROOT / "results/literature/fig1-dynamic-verified.json").read_text())
    matrix = data["job5_route_matrix"]
    rows = matrix["rows"]
    row_ms = [r["first_machine"] for r in rows]
    col_ms = [c["second_machine"] for c in rows[0]["cells"]]
    cmax = np.array([[cell["cmax"] for cell in r["cells"]] for r in rows], dtype=float)
    inc_route = tuple(data["incumbent_route"])  # (2,2)
    imp_route = tuple(data["improved_route"])   # (4,4)

    fig = plt.figure(figsize=(7.16, 3.25))  # two-column IEEE width ~7.16 in
    # left: matrix; right: two stacked gantts
    gs = fig.add_gridspec(2, 2, width_ratios=[1.05, 1.55], height_ratios=[1, 1],
                          wspace=0.28, hspace=0.42,
                          left=0.07, right=0.99, top=0.90, bottom=0.20)
    axm = fig.add_subplot(gs[:, 0])
    axb = fig.add_subplot(gs[0, 1])
    axa = fig.add_subplot(gs[1, 1])

    # --- matrix ---
    # colour by delta from incumbent, but paint special cells solid
    vmax = float(cmax.max())
    vmin = float(cmax.min())
    cmap = LinearSegmentedColormap.from_list(
        "rpd", ["#2166ac", "#67a9cf", "#d1e5f0", "#f7f7f7", "#fddbc7", "#ef8a62", "#b2182b"]
    )
    for i, rm in enumerate(row_ms):
        for j, cm in enumerate(col_ms):
            val = cmax[i, j]
            route = (rm, cm)
            if route == inc_route:
                facecol, edge, lw = INCUMBENT, GRID, 1.4
            elif route == imp_route:
                facecol, edge, lw = IMPROVED, GRID, 1.4
            elif (rm == inc_route[0] and cm != inc_route[1]) or (cm == inc_route[1] and rm != inc_route[0]):
                # single-operation neighbours of the incumbent route
                facecol, edge, lw = SINGLE, GRID, 0.7
            else:
                # scale remaining
                t = (val - vmin) / (vmax - vmin + 1e-12)
                facecol, edge, lw = cmap(0.2 + 0.7 * t), GRID, 0.5
            axm.add_patch(Rectangle((j, i), 1, 1, facecolor=facecol, edgecolor=edge, linewidth=lw))
            weight = "bold" if route in (inc_route, imp_route) else "normal"
            axm.text(j + 0.5, i + 0.5, f"{int(val)}", ha="center", va="center",
                     fontsize=8, fontweight=weight, color="#1a1a1a")

    axm.set_xlim(0, 3)
    axm.set_ylim(3, 0)
    axm.set_xticks([0.5, 1.5, 2.5])
    axm.set_yticks([0.5, 1.5, 2.5])
    axm.set_xticklabels([f"$M{m}$" for m in col_ms])
    axm.set_yticklabels([f"$M{m}$" for m in row_ms])
    axm.set_xlabel(r"Machine of $O_{5,2}$")
    axm.set_ylabel(r"Machine of $O_{5,1}$")
    axm.set_title(r"(a) Job-5 route matrix (EX52)", loc="left", pad=3)
    axm.set_aspect("equal")
    axm.tick_params(length=0)
    for s in axm.spines.values():
        s.set_visible(False)
    # legend
    from matplotlib.patches import Patch
    axm.legend(
        handles=[
            Patch(facecolor=INCUMBENT, edgecolor=GRID, label=r"incumbent $(M2,M2)=57$"),
            Patch(facecolor=SINGLE, edgecolor=GRID, label="single-op. neigh."),
            Patch(facecolor=IMPROVED, edgecolor=GRID, label=r"route $(M4,M4)=56$"),
        ],
        loc="upper center", bbox_to_anchor=(0.5, -0.14), frameon=False, ncol=1,
        handlelength=0.9, fontsize=6.5, labelspacing=0.25,
    )

    def draw_gantt(ax, sched, title, highlight_job=5):
        events = sched["events"]
        # resources: M1..M4, A1, A2
        rows = [f"M{i}" for i in range(1, 5)] + ["A1", "A2"]
        ypos = {r: i for i, r in enumerate(rows[::-1])}
        job_colors = {1: "#4C78A8", 2: "#F58518", 3: "#54A24B", 4: "#B279A2", 5: "#E45756"}
        # processing
        for e in events:
            y = ypos[f"M{e['machine']}"]
            ax.barh(y, e["finish"] - e["start"], left=e["start"], height=0.62,
                    color=job_colors[e["job_id"]], edgecolor="white", linewidth=0.3,
                    alpha=1.0 if e["job_id"] == highlight_job else 0.75)
            # AGV empty + loaded
            if e.get("agv"):
                ya = ypos[f"A{int(e['agv'])}"]
                tf = e["transport_finish"]
                loaded = e["loaded_travel"]
                empty = e["empty_travel"]
                load_start = tf - loaded
                empty_start = load_start - empty
                if empty > 1e-9:
                    ax.barh(ya, empty, left=empty_start, height=0.42,
                            color="#bbbbbb", edgecolor="white", linewidth=0.2, hatch="///")
                if loaded > 1e-9:
                    ax.barh(ya, loaded, left=load_start, height=0.42,
                            color=job_colors[e["job_id"]], edgecolor="white", linewidth=0.2, alpha=0.85)
        cmax = sched["cmax"]
        ax.axvline(cmax, color="#333333", lw=0.6, ls="--")
        ax.set_yticks([ypos[r] for r in rows])
        ax.set_yticklabels(rows)
        ax.set_xlim(0, 60)
        ax.set_ylim(-0.7, 5.7)
        ax.set_title(title, loc="left", pad=2)
        ax.tick_params(length=2)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)

    draw_gantt(axb, data["incumbent_schedule"], r"(b) Incumbent, $C_{\max}=57$ (job 5 on $M2,M2$)")
    draw_gantt(axa, data["improved_schedule"], r"(c) After job-5 route $(M4,M4)$, $C_{\max}=56$")
    axa.set_xlabel("Time")
    # shared legend for jobs
    from matplotlib.patches import Patch
    handles = [Patch(facecolor=c, edgecolor="none", label=f"J{j}") for j, c in
               {1: "#4C78A8", 2: "#F58518", 3: "#54A24B", 4: "#B279A2", 5: "#E45756"}.items()]
    handles += [Patch(facecolor="#bbbbbb", hatch="///", edgecolor="white", label="empty travel")]
    axb.legend(handles=handles, loc="upper right", frameon=False, ncol=3, bbox_to_anchor=(1.0, 1.22),
               borderaxespad=0, columnspacing=0.8, handlelength=1.0)

    fig.savefig(OUT / "fig-route-matrix-gantt.pdf")
    fig.savefig(OUT / "fig-route-matrix-gantt.png")
    plt.close(fig)
    print("wrote", OUT / "fig-route-matrix-gantt.pdf")


def fig_heatmap():
    meta = json.loads((ROOT / "docs/v9-notes/table-iv-cells.json").read_text())
    rpd = np.full((7, 4), np.nan)
    best = np.full((7, 4), np.nan)
    jia = np.full((7, 4), np.nan)
    for cell in meta["cells"]:
        i = JOBSETS.index(cell["jobset"])
        j = LAYOUTS.index(cell["layout"])
        rpd[i, j] = cell["best_rpd"]
        best[i, j] = cell["best"]
        jia[i, j] = cell["jia"]

    fig, ax = plt.subplots(figsize=(3.4, 2.45))  # single column
    cmap = LinearSegmentedColormap.from_list(
        "heat", ["#2166ac", "#67a9cf", "#d1e5f0", "#ffffbf", "#fddbc7", "#ef8a62", "#b2182b"]
    )
    # map 0 to mid-blue, 6.59 max to deep red; 0 is special
    norm = Normalize(vmin=0, vmax=7)
    im = ax.imshow(rpd, cmap=cmap, norm=norm, aspect="auto")
    ax.set_xticks(range(4), LAY_LAB)
    ax.set_yticks(range(7), JS_LAB)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    for i in range(7):
        for j in range(4):
            val = rpd[i, j]
            txt = f"{val:.2f}" if val >= 0.005 else "0"
            # contrast
            color = "white" if val >= 5.0 else "#1a1a1a"
            ax.text(j, i, txt + "%", ha="center", va="center", fontsize=7, color=color, fontweight="medium")
    cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cbar.set_label("Best RPD vs. IVNDGA (%)")
    cbar.ax.tick_params(length=2, labelsize=7)
    ax.set_xlabel("Layout")
    ax.set_ylabel("Jobset")
    fig.tight_layout()
    fig.savefig(OUT / "fig-best-rpd-heatmap.pdf")
    fig.savefig(OUT / "fig-best-rpd-heatmap.png")
    plt.close(fig)
    print("wrote", OUT / "fig-best-rpd-heatmap.pdf")
    # also a slightly wider version if we place it as a single-column or 0.9 column
    return rpd


if __name__ == "__main__":
    fig1_matrix_and_gantt()
    fig_heatmap()
