#!/usr/bin/env python3
"""Summarize v5 mid-size or screen CSVs. No literature BKS is assumed."""
from __future__ import annotations

import argparse
import csv
import math
import statistics
from collections import defaultdict
from pathlib import Path

try:
    from scipy.stats import wilcoxon
except Exception:
    wilcoxon = None


def load(path: Path):
    rows = []
    with path.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r.get("error"):
                continue
            try:
                r["best"] = float(r["best"])
                r["wall_s"] = float(r["wall_s"])
                r["evals"] = int(r["evals"])
                r["seed"] = int(r["seed"])
            except (TypeError, ValueError):
                continue
            rows.append(r)
    return rows


def inst_stats(rows, method, inst_key=("jobset", "layout")):
    by = defaultdict(list)
    walls = defaultdict(list)
    for r in rows:
        if r["method"] != method:
            continue
        key = tuple(r[k] for k in inst_key)
        by[key].append(r["best"])
        walls[key].append(r["wall_s"])
    out = {}
    for k, vals in by.items():
        out[k] = {
            "best": min(vals),
            "mean": statistics.mean(vals),
            "n": len(vals),
            "wall": statistics.mean(walls[k]),
        }
    return out


def wilcox(a, b, alternative="less"):
    if wilcoxon is None or len(a) < 3:
        return None
    try:
        return float(wilcoxon(a, b, alternative=alternative, zero_method="wilcox").pvalue)
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--methods", default="")
    args = ap.parse_args()
    rows = load(Path(args.csv))
    methods = [m for m in args.methods.split(",") if m] or sorted({r["method"] for r in rows})
    insts = sorted({(r["jobset"], r["layout"]) for r in rows})
    print(f"rows={len(rows)} instances={len(insts)} methods={methods}")
    stats = {m: inst_stats(rows, m) for m in methods}
    # per instance table
    hdr = "inst".ljust(16) + "".join(f"{m:>22}" for m in methods)
    print(hdr)
    for inst in insts:
        line = f"{inst[0]}-{inst[1]}".ljust(16)
        for m in methods:
            s = stats[m].get(inst)
            if not s:
                line += f"{'—':>22}"
            else:
                line += f"{s['best']:7.1f}/{s['mean']:7.1f} n={s['n']}"
                line += " " * max(0, 22 - 18)
        print(line)
    print("\nMean over instances of (best, mean, wall):")
    for m in methods:
        st = [stats[m][i] for i in insts if i in stats[m]]
        if not st:
            continue
        print(
            f"  {m}: best_avg={statistics.mean(s['best'] for s in st):.2f} "
            f"mean_avg={statistics.mean(s['mean'] for s in st):.2f} "
            f"wall={statistics.mean(s['wall'] for s in st):.2f}s "
            f"n_inst={len(st)} n_per={st[0]['n']}"
        )
    # pairwise better/tie/worse on per-instance means
    print("\nPairwise on per-instance means (better/tie/worse for first):")
    for i, a in enumerate(methods):
        for b in methods[i + 1 :]:
            pa, pb, keys = [], [], []
            for inst in insts:
                if inst in stats[a] and inst in stats[b]:
                    pa.append(stats[a][inst]["mean"])
                    pb.append(stats[b][inst]["mean"])
                    keys.append(inst)
            if not pa:
                continue
            bt = tw = wo = 0
            for x, y in zip(pa, pb):
                if x + 1e-12 < y:
                    bt += 1
                elif y + 1e-12 < x:
                    wo += 1
                else:
                    tw += 1
            p = wilcox(pa, pb, "less")
            p2 = wilcox(pb, pa, "less")
            print(f"  {a} vs {b}: {bt}/{tw}/{wo}  p({a}<{b})={p}  p({b}<{a})={p2}")
    # operator stats if present
    if any(r.get("route_calls") not in ("", None) for r in rows):
        print("\nRoute-operator stats (means over runs with calls recorded):")
        for m in methods:
            sub = [r for r in rows if r["method"] == m and str(r.get("route_calls", "")).strip() != ""]
            if not sub:
                continue
            def num(k):
                xs = []
                for r in sub:
                    try:
                        xs.append(float(r[k]))
                    except (TypeError, ValueError, KeyError):
                        pass
                return xs
            calls = num("route_calls")
            evs = num("route_evals")
            imp = num("route_improve")
            sm = num("route_sum_impr")
            mo = num("route_multiop")
            if not calls:
                continue
            evshare = [e / r["evals"] for e, r in zip(evs, sub)] if evs else []
            rate = [i / c if c else 0 for i, c in zip(imp, calls)]
            print(
                f"  {m}: calls={statistics.mean(calls):.1f} "
                f"eval_share={statistics.mean(evshare)*100 if evshare else 0:.2f}% "
                f"improve_rate={statistics.mean(rate)*100 if rate else 0:.1f}% "
                f"sum_impr={statistics.mean(sm) if sm else 0:.2f} "
                f"multiop={statistics.mean(mo) if mo else 0:.2f}"
            )


if __name__ == "__main__":
    main()
