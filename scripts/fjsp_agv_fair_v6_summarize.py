#!/usr/bin/env python3
"""Summarize a fair_v6 runs.csv. Mid-size uses per-instance normalized deviation."""
from __future__ import annotations

import argparse
import csv
import math
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path("/workspace/fjsp-agv-cscwd")

JIA = {
    ("Jobset01", "Layout1"): 70, ("Jobset01", "Layout2"): 56, ("Jobset01", "Layout3"): 62, ("Jobset01", "Layout4"): 78,
    ("Jobset02", "Layout1"): 74, ("Jobset02", "Layout2"): 61, ("Jobset02", "Layout3"): 67, ("Jobset02", "Layout4"): 84,
    ("Jobset04", "Layout1"): 72, ("Jobset04", "Layout2"): 56, ("Jobset04", "Layout3"): 61, ("Jobset04", "Layout4"): 80,
    ("Jobset05", "Layout1"): 59, ("Jobset05", "Layout2"): 47, ("Jobset05", "Layout3"): 52, ("Jobset05", "Layout4"): 64,
    ("Jobset07", "Layout1"): 81, ("Jobset07", "Layout2"): 61, ("Jobset07", "Layout3"): 66, ("Jobset07", "Layout4"): 94,
    ("Jobset08", "Layout1"): 91, ("Jobset08", "Layout2"): 80, ("Jobset08", "Layout3"): 84, ("Jobset08", "Layout4"): 101,
    ("Jobset09", "Layout1"): 82, ("Jobset09", "Layout2"): 69, ("Jobset09", "Layout3"): 73, ("Jobset09", "Layout4"): 87,
}


def wilcoxon_smaller(a, b):
    # exact sign-rank via scipy if available
    d = [x - y for x, y in zip(a, b)]
    nz = [x for x in d if abs(x) > 1e-12]
    n_imp = sum(1 for x, y in zip(a, b) if x + 1e-12 < y)
    n_tie = sum(1 for x, y in zip(a, b) if abs(x - y) <= 1e-12)
    n_wor = sum(1 for x, y in zip(a, b) if x > y + 1e-12)
    p = None
    try:
        from scipy.stats import wilcoxon
        if len(nz) >= 1:
            res = wilcoxon(a, b, alternative="less", zero_method="wilcox")
            p = float(res.pvalue)
    except Exception:
        p = None
    return n_imp, n_tie, n_wor, p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True)
    ap.add_argument("--out", default="")
    ap.add_argument("--mode", default="ex", choices=["ex", "midsize"])
    args = ap.parse_args()
    rows = list(csv.DictReader(open(args.csv)))
    rows = [r for r in rows if r.get("feasible", "1") in ("1", "1.0", "true", "True") and r.get("best")]
    cells = defaultdict(list)
    for r in rows:
        key = (r["jobset"], r["layout"], r["method"])
        cells[key].append((float(r["best"]), float(r["wall_s"]), int(float(r.get("evals") or 0))))
    methods = sorted({k[2] for k in cells})
    instances = sorted({(k[0], k[1]) for k in cells})
    lines = [f"# v6 summary of `{args.csv}`", "", f"rows={len(rows)} instances={len(instances)} methods={methods}", ""]
    lines.append("| Instance | " + " | ".join(methods) + " |")
    lines.append("|---|" + "|".join(["---:" for _ in methods]) + "|")
    inst_means = {m: [] for m in methods}
    inst_bests = {m: [] for m in methods}
    inst_rpd_best = {m: [] for m in methods}
    inst_rpd_mean = {m: [] for m in methods}
    inst_ndev = {m: [] for m in methods}  # mid-size: vs best mean among methods
    # first pass means for mid-size Cref
    mean_by = {}
    for inst in instances:
        for m in methods:
            vs = cells.get((inst[0], inst[1], m), [])
            if vs:
                mean_by[(inst, m)] = sum(v[0] for v in vs) / len(vs)
    for inst in instances:
        cref_jia = JIA.get(inst)
        if args.mode == "midsize":
            cref = min(mean_by[(inst, m)] for m in methods if (inst, m) in mean_by)
        else:
            cref = cref_jia
        bits = [f"{inst[0]}/{inst[1]}"]
        for m in methods:
            vs = cells.get((inst[0], inst[1], m), [])
            if not vs:
                bits.append("—")
                continue
            best = min(v[0] for v in vs)
            mean = sum(v[0] for v in vs) / len(vs)
            wall = sum(v[1] for v in vs) / len(vs)
            inst_means[m].append(mean)
            inst_bests[m].append(best)
            if cref:
                inst_rpd_best[m].append((best - cref) / cref * 100)
                inst_rpd_mean[m].append((mean - cref) / cref * 100)
            if args.mode == "midsize":
                inst_ndev[m].append((mean - cref) / cref * 100)
            bits.append(f"{best:g}/{mean:.2f} ({wall:.1f}s)")
        if cref_jia and args.mode == "ex":
            bits[0] += f" (Jia {cref_jia})"
        lines.append("| " + " | ".join(bits) + " |")
    lines.append("")
    lines.append("Unweighted average of instance means (and bests):")
    for m in methods:
        if not inst_means[m]:
            continue
        msg = f"- {m}: mean of means {sum(inst_means[m])/len(inst_means[m]):.3f}, mean of bests {sum(inst_bests[m])/len(inst_bests[m]):.3f}"
        if inst_rpd_mean[m]:
            msg += f", Mean RPD {sum(inst_rpd_mean[m])/len(inst_rpd_mean[m]):.3f}%, Best RPD {sum(inst_rpd_best[m])/len(inst_rpd_best[m]):.3f}%"
        lines.append(msg)
    lines.append("")
    lines.append("Wilcoxon on per-instance means (first smaller):")
    for a, b in (("tr_lns_joint", "tr_lns"), ("tr_lns_joint", "tr_lns_dyn"), ("tr_lns", "tr_lns_dyn")):
        if a in inst_means and b in inst_means and len(inst_means[a]) == len(inst_means[b]) and inst_means[a]:
            i, t, w, p = wilcoxon_smaller(inst_means[a], inst_means[b])
            lines.append(f"- {a} vs {b}: {i}/{t}/{w} (improve/tie/worse), p={p}")
    text = "\n".join(lines) + "\n"
    out = Path(args.out) if args.out else Path(args.csv).with_name("summary.md")
    out.write_text(text)
    print(text)
    print("wrote", out)


if __name__ == "__main__":
    raise SystemExit(main())
