#!/usr/bin/env python3
"""Summarize the same-wall-time LNS / V2 / TR-LNS study. Diagnostic of official T, not folded into official eval-budget tables."""
from __future__ import annotations
import csv, json, statistics
from collections import defaultdict
from pathlib import Path

ROOT = Path("/workspace/fjsp-agv-cscwd")
CSV = ROOT / "results/fair_v7_walltime/runs.csv"
OUT = ROOT / "results/fair_v7_walltime/summary.md"
JSONOUT = ROOT / "results/fair_v7_walltime/summary.json"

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
CP = {
    ("Jobset01", "Layout1"): 70, ("Jobset02", "Layout1"): 74, ("Jobset04", "Layout1"): 72,
    ("Jobset05", "Layout1"): 59, ("Jobset07", "Layout1"): 81, ("Jobset08", "Layout1"): 91,
    ("Jobset09", "Layout1"): 82,
}
METHODS = ["lns", "tr_lns_dyn", "tr_lns"]
LAB = {"lns": "LNS", "tr_lns_dyn": "V2", "tr_lns": "TR-LNS"}
T_OFFICIAL = 7.532255714285714


def main() -> None:
    rows = list(csv.DictReader(CSV.open()))
    n_err = sum(1 for r in rows if r.get("error"))
    n_feas = sum(1 for r in rows if r.get("feasible") in ("True", "true", "1"))
    by: dict[str, list] = defaultdict(list)
    inst = defaultdict(list)  # (method, js, lay) -> bests
    for r in rows:
        by[r["method"]].append(r)
        inst[(r["method"], r["jobset"], r["layout"])].append(int(float(r["best"])))

    def pack(method: str) -> dict:
        recs = by[method]
        walls = [float(r["wall_s"]) for r in recs]
        evs = [int(float(r["evals"] or 0)) for r in recs]
        best_rpds, mean_rpds = [], []
        hits = 0
        l1_hits = 0
        l1_reach = 0
        n_inst = 0
        for js_lay, ref in JIA.items():
            js, lay = js_lay
            vals = inst[(method, js, lay)]
            if not vals:
                continue
            n_inst += 1
            b, mu = min(vals), sum(vals) / len(vals)
            best_rpds.append(100 * (b - ref) / ref)
            mean_rpds.append(100 * (mu - ref) / ref)
            hits += sum(1 for v in vals if v == ref)
            if lay == "Layout1" and js_lay in CP:
                opt = CP[js_lay]
                l1_hits += sum(1 for v in vals if v == opt)
                if b == opt:
                    l1_reach += 1
        return {
            "n": len(recs),
            "best_rpd": sum(best_rpds) / len(best_rpds) if best_rpds else None,
            "mean_rpd": sum(mean_rpds) / len(mean_rpds) if mean_rpds else None,
            "hits": hits,
            "n_runs_jia": sum(len(inst[(method, js, lay)]) for js, lay in JIA),
            "l1_hits": l1_hits,
            "l1_reach": l1_reach,
            "n_inst": n_inst,
            "wall_mean": sum(walls) / len(walls) if walls else None,
            "wall_min": min(walls) if walls else None,
            "wall_max": max(walls) if walls else None,
            "wall_std": statistics.pstdev(walls) if len(walls) > 1 else 0,
            "evals_mean": sum(evs) / len(evs) if evs else None,
            "evals_min": min(evs) if evs else None,
            "evals_max": max(evs) if evs else None,
        }

    packs = {m: pack(m) for m in METHODS}

    # Wilcoxon on 28 instance means
    wilc = {}
    try:
        from scipy.stats import wilcoxon
        def inst_means(m):
            return [sum(inst[(m, js, lay)]) / len(inst[(m, js, lay)]) for js, lay in JIA if inst[(m, js, lay)]]
        for a, b in [("tr_lns", "lns"), ("tr_lns", "tr_lns_dyn"), ("lns", "tr_lns_dyn")]:
            xa, xb = inst_means(a), inst_means(b)
            if len(xa) != 28 or len(xb) != 28:
                wilc[f"{a}-vs-{b}"] = {"n": len(xa)}
                continue
            bt = sum(1 for x, y in zip(xa, xb) if x < y - 1e-12)
            ti = sum(1 for x, y in zip(xa, xb) if abs(x - y) <= 1e-12)
            wo = sum(1 for x, y in zip(xa, xb) if x > y + 1e-12)
            p = wilcoxon(xa, xb, alternative="less", zero_method="pratt").pvalue
            wilc[f"{a}-vs-{b}"] = {"better": bt, "tie": ti, "worse": wo, "p": p}
    except Exception as e:
        wilc["error"] = str(e)

    lines = [
        "# Same-wall-time comparison (v7)",
        "",
        f"T = official TR-LNS mean wall on the 28 EX evaluation-budget set = {T_OFFICIAL:.6f} s.",
        f"Rows: {len(rows)}, feasible {n_feas}, n_errors={n_err}.",
        "This study is labelled separately from the official 110,000-evaluation tables.",
        "",
        "| Method | Best RPD | Mean RPD | Hits | L1 hits | Wall mean (s) | Wall min--max | Evals mean |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for m in METHODS:
        p = packs[m]
        if not p["n"]:
            continue
        lines.append(
            f"| {LAB[m]} | {p['best_rpd']:.2f}% | {p['mean_rpd']:.2f}% | {p['hits']}/{p['n_runs_jia']} | "
            f"{p['l1_hits']}/70 ({p['l1_reach']}/7) | {p['wall_mean']:.3f} | "
            f"{p['wall_min']:.3f}--{p['wall_max']:.3f} | {p['evals_mean']:.0f} |"
        )
    lines.append("")
    lines.append("## Wilcoxon (one-sided, 28 instance means, alternative smaller)")
    for k, v in wilc.items():
        lines.append(f"- {k}: {v}")
    OUT.write_text("\n".join(lines) + "\n")
    JSONOUT.write_text(json.dumps({"n": len(rows), "n_feas": n_feas, "n_errors": n_err, "packs": packs, "wilcoxon": wilc}, indent=2) + "\n")
    print(OUT.read_text())


if __name__ == "__main__":
    main()
