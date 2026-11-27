#!/usr/bin/env python3
"""CP-SAT exact pipeline on all available Bilge Layout1 jobsets (+ optional Deroussi).

Reuses solve_cpsat from fjsp_agv_exact_bilge_v0.py. Not Han official.
"""
from __future__ import annotations

import importlib.util
import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))

from fjsp_agv.instance import load_nsga_instance
from fjsp_agv.deroussi_loader import load_deroussi_instance

# load solve_cpsat from v0 script
_spec = importlib.util.spec_from_file_location(
    "exact_v0", ROOT / "scripts" / "fjsp_agv_exact_bilge_v0.py"
)
_v0 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_v0)
solve_cpsat = _v0.solve_cpsat

BILGE = ROOT / "data/instances/Bilge"
DN = ROOT / "data/instances/DeroussiNorre"

# LNS-v3 / dual-pop bests from freeze / prior results
LNS_BEST = {
    "Jobset01": 70.0,
    "Jobset02": 74.0,
    "Jobset04": 72.0,
    "Jobset05": 61.0,
    "Jobset07": 82.0,
    "Jobset08": 95.0,
    "Jobset09": 82.0,
}

JOBSETS = ["Jobset01", "Jobset02", "Jobset04", "Jobset05", "Jobset07", "Jobset08", "Jobset09"]
TIME_FREE = 180.0
TIME_HINT = 90.0


def classify(r_free, r_ub, lns_ub):
    """Return status label + gap info."""
    if r_free.get("optimal"):
        obj = r_free["obj"]
        gap = obj - lns_ub
        match = abs(obj - lns_ub) < 1e-9
        return "OPTIMAL", obj, r_free["lb"], match, gap
    if r_ub.get("infeasible") and lns_ub is not None:
        # if LNS-1 infeasible and we have feasible at LNS from free or elsewhere
        pass
    if r_free.get("obj") is not None:
        # FEASIBLE with dual bound
        obj = r_free["obj"]
        lb = r_free["lb"]
        if lb is not None and abs(lb - obj) < 1e-9:
            return "OPTIMAL", obj, lb, abs(obj - lns_ub) < 1e-9, obj - lns_ub
        return "FEASIBLE", obj, lb, False, (obj - lns_ub) if obj is not None else None
    # no feasible found
    if r_free.get("status") in ("UNKNOWN", "UNKNOWN_STATUS"):
        return "TIMEOUT", None, r_free.get("lb"), False, None
    st = r_free.get("status", "TIMEOUT")
    if st == "INFEASIBLE":
        return "INFEASIBLE", None, None, False, None
    return st, r_free.get("obj"), r_free.get("lb"), False, None


def run_one(name, inst, lns_ub, time_free=TIME_FREE):
    print(f"\n=== {name} ops={inst.n_ops} LNS_UB={lns_ub} ===", flush=True)
    t0 = time.perf_counter()
    r_free = solve_cpsat(inst, time_limit_s=time_free, cmax_ub=None)
    print(f"  free: {r_free}", flush=True)
    # Prove LNS-1 infeasible when free looks optimal at LNS or we want tight cert
    r_m1 = None
    if lns_ub is not None:
        r_m1 = solve_cpsat(inst, time_limit_s=TIME_HINT, cmax_ub=lns_ub - 1)
        print(f"  hint<={lns_ub-1:g}: {r_m1}", flush=True)
    status, obj, lb, match, gap = classify(r_free, r_m1 or {}, lns_ub)
    # Upgrade to OPTIMAL if <=LNS-1 infeasible and free/feasible at LNS
    if (
        r_m1
        and r_m1.get("infeasible")
        and (
            (r_free.get("obj") is not None and abs(r_free["obj"] - lns_ub) < 1e-9)
            or r_free.get("optimal")
        )
    ):
        status = "OPTIMAL"
        obj = float(lns_ub) if r_free.get("obj") is None else float(r_free["obj"])
        lb = obj
        match = abs(obj - lns_ub) < 1e-9
        gap = obj - lns_ub
    # If free optimal below LNS — LNS not optimal
    if r_free.get("optimal") and r_free.get("obj") is not None:
        status = "OPTIMAL"
        obj = float(r_free["obj"])
        lb = float(r_free["lb"])
        match = abs(obj - lns_ub) < 1e-9
        gap = obj - lns_ub
    wall = time.perf_counter() - t0
    return {
        "name": name,
        "n_ops": inst.n_ops,
        "n_jobs": inst.n_jobs,
        "lns_ub": lns_ub,
        "status": status,
        "exact_obj": obj,
        "exact_lb": lb,
        "match_lns": match,
        "gap_exact_minus_lns": gap,
        "free_status": r_free["status"],
        "free_wall": r_free["wall_s"],
        "m1_status": (r_m1 or {}).get("status"),
        "m1_wall": (r_m1 or {}).get("wall_s"),
        "total_wall": wall,
    }


def main():
    now = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    rows = []
    for js in JOBSETS:
        inst = load_nsga_instance(BILGE, js, "Layout1")
        rows.append(run_one(js + "+Layout1", inst, LNS_BEST[js]))

    # Optional Deroussi fjsp5 (smallest ops=13)
    der_row = None
    try:
        dinst = load_deroussi_instance(
            DN / "fjsp5.txt", DN / "Layout8.txt", name="fjsp5"
        )
        # use expand best 275 as UB
        der_row = run_one("DeroussiNorre/fjsp5+Layout8", dinst, 275.0, time_free=120.0)
    except Exception as e:
        der_row = {"name": "DeroussiNorre/fjsp5+Layout8", "error": str(e)}

    md = ROOT / "results" / "fjsp-agv-exact-bilge-v1.md"
    lines = [
        "# Exact Bilge v1 — CP-SAT on all Layout1 jobsets",
        "",
        f"- Generated: **{now}** (Asia/Shanghai)",
        f"- Script: `scripts/fjsp_agv_exact_bilge_v1.py`",
        f"- Solver: OR-Tools CP-SAT (`solve_cpsat` from exact-bilge-v0)",
        f"- Free timeout: {TIME_FREE:g}s; prove LNS−1: {TIME_HINT:g}s",
        f"- LNS UBs from prior LNS-v3 / dual-pop bests",
        "",
        "## Bilge Layout1",
        "",
        "| instance | ops | LNS best | exact status | exact obj | LB | match LNS? | gap (exact−LNS) | free wall(s) |",
        "|---|---:|---:|---|---:|---:|---|---:|---:|",
    ]
    for r in rows:
        lines.append(
            f"| {r['name']} | {r['n_ops']} | {r['lns_ub']:g} | **{r['status']}** | "
            f"{r['exact_obj'] if r['exact_obj'] is not None else '—'} | "
            f"{r['exact_lb'] if r['exact_lb'] is not None else '—'} | "
            f"{'yes' if r['match_lns'] else 'no'} | "
            f"{r['gap_exact_minus_lns'] if r['gap_exact_minus_lns'] is not None else '—'} | "
            f"{r['free_wall']:.2f} |"
        )

    n_opt = sum(1 for r in rows if r["status"] == "OPTIMAL")
    n_match = sum(1 for r in rows if r["match_lns"] and r["status"] == "OPTIMAL")
    lines += [
        "",
        f"- **OPTIMAL count:** {n_opt}/{len(rows)}",
        f"- **OPTIMAL and equal to LNS:** {n_match}/{len(rows)}",
        "",
        "## Optional Deroussi",
        "",
    ]
    if der_row and "error" in der_row:
        lines.append(f"- Failed: `{der_row['error']}`")
    elif der_row:
        lines += [
            "| instance | ops | LNS/heur UB | status | obj | LB | wall(s) |",
            "|---|---:|---:|---|---:|---:|---:|",
            f"| {der_row['name']} | {der_row['n_ops']} | {der_row['lns_ub']:g} | "
            f"**{der_row['status']}** | {der_row['exact_obj']} | {der_row['exact_lb']} | "
            f"{der_row['free_wall']:.2f} |",
        ]

    lines += [
        "",
        "## Notes",
        "",
        "- OPTIMAL = free model OPTIMAL, or (Cmax ≤ LNS−1 INFEASIBLE ∧ feasible at LNS).",
        "- gap < 0 means exact improved on LNS; gap = 0 and OPTIMAL means LNS hit optimum.",
        "- Model matches travel-aware decoder (empty+loaded, depot, skip same-loc).",
        "",
    ]
    md.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nWrote {md}", flush=True)
    # also CSV
    import csv

    csv_path = ROOT / "results" / "fjsp-agv-exact-bilge-v1.csv"
    keys = [
        "name",
        "n_ops",
        "n_jobs",
        "lns_ub",
        "status",
        "exact_obj",
        "exact_lb",
        "match_lns",
        "gap_exact_minus_lns",
        "free_status",
        "free_wall",
        "m1_status",
        "m1_wall",
        "total_wall",
    ]
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k) for k in keys})
        if der_row and "error" not in der_row:
            w.writerow({k: der_row.get(k) for k in keys})
    print(f"Wrote {csv_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
