#!/usr/bin/env python3
"""Jobset07 CP-SAT prove v5 (workers=8). Prefer ≤80 infeasible; then free search.
Budgets: UB≤80 3600s + free 3600s. No J08/Mk01 meta thrash."""
from __future__ import annotations

import importlib.util
import json
import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))

from fjsp_agv.instance import load_nsga_instance

_spec = importlib.util.spec_from_file_location(
    "exact_v0", ROOT / "scripts" / "fjsp_agv_exact_bilge_v0.py"
)
_v0 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_v0)
solve_cpsat = _v0.solve_cpsat

BILGE = ROOT / "data/instances/Bilge"
OUT_MD = ROOT / "results" / "fjsp-agv-exact-j07-prove-v5.md"
OUT_JSON = ROOT / "results" / "fjsp-agv-exact-j07-prove-v5.json"
LOG = ROOT / "results" / "_j07_cpsat_prove_v5.log"

WORKERS = 8
TIME_UB80 = 3600.0   # dedicated infeasibility prove first
TIME_FREE = 3600.0   # then free minimize / LB raise
PRIOR_OBJ = 81.0
PRIOR_LB = 64.0  # best certified LB (bilge-v1 / push-v4)


def main():
    tz = ZoneInfo("Asia/Shanghai")
    stamp0 = datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S %Z")
    inst = load_nsga_instance(BILGE, "Jobset07", "Layout1")
    lines = []

    def log(msg):
        print(msg, flush=True)
        lines.append(msg)
        try:
            LOG.write_text("\n".join(lines) + "\n")
        except Exception:
            pass

    log(f"J07 Exact prove v5 start {stamp0}")
    log(f"n_ops={inst.n_ops} workers={WORKERS} ub80={TIME_UB80}s free={TIME_FREE}s")
    log(f"prior FEASIBLE {PRIOR_OBJ} / paper LB cite {PRIOR_LB}")
    log("Prefer ≤80 infeasible first; then free. No J08/Mk01 meta thrash")

    t0 = time.perf_counter()

    log("--- UB≤80 dedicated infeasibility prove ---")
    r_80 = solve_cpsat(inst, time_limit_s=TIME_UB80, cmax_ub=80, workers=WORKERS)
    log(f"UB80 {r_80}")

    log("--- FREE minimize ---")
    r_free = solve_cpsat(inst, time_limit_s=TIME_FREE, cmax_ub=None, workers=WORKERS)
    log(f"FREE {r_free}")

    wall = time.perf_counter() - t0
    stamp = datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S %Z")

    best_obj = PRIOR_OBJ
    if r_free.get("obj") is not None:
        best_obj = min(best_obj, float(r_free["obj"]))
    if r_80.get("obj") is not None:
        best_obj = min(best_obj, float(r_80["obj"]))

    best_lb = PRIOR_LB
    for r in (r_free, r_80):
        if r.get("lb") is not None:
            best_lb = max(best_lb, float(r["lb"]))

    ub80_infeasible = bool(r_80.get("infeasible"))
    optimal = bool(r_free.get("optimal")) or bool(r_80.get("optimal"))
    # ≤80 infeasible + known feasible 81 → OPTIMAL at 81
    if ub80_infeasible and best_obj >= 81.0 - 1e-9:
        optimal = True
        best_obj = 81.0
        best_lb = 81.0

    if r_80.get("optimal") and r_80.get("obj") is not None:
        optimal = True
        best_obj = float(r_80["obj"])
        best_lb = float(r_80.get("lb") or best_obj)

    if r_free.get("optimal") and r_free.get("obj") is not None:
        optimal = True
        best_obj = float(r_free["obj"])
        best_lb = float(r_free.get("lb") or best_obj)

    status = "OPTIMAL" if optimal else "FEASIBLE"
    improved_obj = best_obj < PRIOR_OBJ - 1e-9
    improved_lb = best_lb > PRIOR_LB + 1e-9

    payload = {
        "generated": stamp,
        "workers": WORKERS,
        "time_ub80_s": TIME_UB80,
        "time_free_s": TIME_FREE,
        "wall_s": wall,
        "order": ["ub80", "free"],
        "ub80": r_80,
        "free": r_free,
        "prior": {"status": "FEASIBLE", "obj": PRIOR_OBJ, "lb": PRIOR_LB},
        "best_status": status,
        "best_obj": best_obj,
        "best_lb": best_lb,
        "ub80_infeasible": ub80_infeasible,
        "improved_obj": improved_obj,
        "improved_optimal": optimal and status == "OPTIMAL",
        "improved_lb_vs_prior64": improved_lb,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n")

    md = [
        "# Jobset07 Exact CP-SAT prove v5",
        "",
        f"- Generated: **{stamp}** (Asia/Shanghai)",
        f"- Solver: OR-Tools CP-SAT (`solve_cpsat`); **workers={WORKERS}**",
        f"- Budgets: UB≤80 **{TIME_UB80:.0f}s** first; free **{TIME_FREE:.0f}s** (wall **{wall:.1f}s**)",
        "- Prefer ≤80 infeasible (would certify OPTIMAL at 81); then free for <81 / LB raise",
        "- No J08/Mk01 meta thrash; no EasyChair; no PR merge",
        f"- Prior best certificate: **FEASIBLE {PRIOR_OBJ:g}** (paper LB cite **{PRIOR_LB:g}**)",
        "- History: soft-v3 FEASIBLE 81/LB46; 1200-v2 FEASIBLE 81/LB54; push-v4 FEASIBLE 81/LB64 (≤80 UNKNOWN)",
        f"- Script: `scripts/fjsp_agv_exact_j07_prove_v5.py`; log: `{LOG.name}`",
        "",
        "## Results",
        "",
        "| pass | status | Cmax | LB | wall_s | optimal | infeasible |",
        "|---|---|---:|---:|---:|---|---|",
        f"| UB≤80 {TIME_UB80:.0f}s | {r_80.get('status')} | {r_80.get('obj')} | {r_80.get('lb')} | {r_80.get('wall_s')} | {r_80.get('optimal')} | {r_80.get('infeasible')} |",
        f"| FREE {TIME_FREE:.0f}s | {r_free.get('status')} | {r_free.get('obj')} | {r_free.get('lb')} | {r_free.get('wall_s')} | {r_free.get('optimal')} | {r_free.get('infeasible')} |",
        f"| **best (v5)** | **{status}** | **{best_obj:g}** | **{best_lb:g}** | {wall:.1f} | {optimal} | — |",
        "",
        "## Honesty",
        "",
    ]
    if optimal:
        md.append(f"- **NEW OPTIMAL** certificate: Cmax=**{best_obj:g}**.")
        if ub80_infeasible:
            md.append("- UB≤80 proved **infeasible** → OPTIMAL at 81.")
    elif improved_obj:
        md.append(f"- Improved FEASIBLE Cmax: **{best_obj:g}** (was {PRIOR_OBJ:g}); still not OPTIMAL.")
    else:
        md.append(f"- **No Cmax improvement** vs prior FEASIBLE **{PRIOR_OBJ:g}** (not OPTIMAL).")
    if improved_lb:
        md.append(f"- LB tightened vs prior paper cite {PRIOR_LB:g}: now **{best_lb:g}**.")
    else:
        md.append(
            f"- LB vs prior paper cite {PRIOR_LB:g}: best across passes = **{best_lb:g}** "
            f"(ub80 LB={r_80.get('lb')}; free LB={r_free.get('lb')})."
        )
    if ub80_infeasible:
        md.append("- ≤80 proved **infeasible**.")
    else:
        md.append("- ≤80 remains unresolved (not proven infeasible). † wording stands unless OPTIMAL certified.")
    md.append("")
    OUT_MD.write_text("\n".join(md) + "\n")
    LOG.write_text("\n".join(lines) + "\n")
    log(f"DONE wrote {OUT_MD.name} best={status} {best_obj} LB={best_lb} ub80_infeas={ub80_infeasible}")
    print(json.dumps({
        "status": status,
        "obj": best_obj,
        "lb": best_lb,
        "optimal": optimal,
        "ub80_infeasible": ub80_infeasible,
        "improved_obj": improved_obj,
        "improved_lb": improved_lb,
        "ub80_status": r_80.get("status"),
        "free_status": r_free.get("status"),
    }, indent=2), flush=True)


if __name__ == "__main__":
    main()
