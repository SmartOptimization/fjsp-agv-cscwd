#!/usr/bin/env python3
"""Longer Jobset07 CP-SAT push v4 (workers=8). Mk01 DONE. Toward OPTIMAL or LB>64."""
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
OUT_MD = ROOT / "results" / "fjsp-agv-exact-j07-push-v4.md"
OUT_JSON = ROOT / "results" / "fjsp-agv-exact-j07-push-v4.json"
LOG = ROOT / "results" / "_j07_cpsat_push_v4.log"

WORKERS = 8
TIME_FREE = 1500.0   # ~25 min
TIME_UB80 = 900.0    # ~15 min; total ~40 min wall
PRIOR_OBJ = 81.0
PRIOR_LB = 64.0  # best paper-cited LB (exact-bilge-v1 @900s)


def main():
    tz = ZoneInfo("Asia/Shanghai")
    stamp0 = datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S %Z")
    inst = load_nsga_instance(BILGE, "Jobset07", "Layout1")
    lines = []

    def log(msg):
        print(msg, flush=True)
        lines.append(msg)

    log(f"J07 Exact push v4 start {stamp0}")
    log(f"n_ops={inst.n_ops} workers={WORKERS} free={TIME_FREE}s ub80={TIME_UB80}s")
    log(f"prior FEASIBLE {PRIOR_OBJ} / paper LB cite {PRIOR_LB}")
    log("Mk01 DONE; no J08/Mk01 meta thrash")

    t0 = time.perf_counter()
    log("--- FREE minimize ---")
    r_free = solve_cpsat(inst, time_limit_s=TIME_FREE, cmax_ub=None, workers=WORKERS)
    log(f"FREE {r_free}")

    log("--- hint Cmax <= 80 ---")
    r_80 = solve_cpsat(inst, time_limit_s=TIME_UB80, cmax_ub=80, workers=WORKERS)
    log(f"UB80 {r_80}")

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

    optimal = bool(r_free.get("optimal")) or bool(r_80.get("optimal"))
    if r_80.get("infeasible") and best_obj <= PRIOR_OBJ + 1e-9:
        # ≤80 infeasible → OPTIMAL at 81 (or whatever best_obj if ==81)
        if abs(best_obj - 81.0) < 1e-9 or best_obj >= 81.0 - 1e-9:
            optimal = True
            best_obj = 81.0
            best_lb = 81.0

    # If free found better and 80-pass found it with optimal
    if r_80.get("optimal") and r_80.get("obj") is not None:
        optimal = True
        best_obj = float(r_80["obj"])
        best_lb = float(r_80.get("lb") or best_obj)

    status = "OPTIMAL" if optimal else "FEASIBLE"
    improved_obj = best_obj < PRIOR_OBJ - 1e-9
    improved_lb = best_lb > PRIOR_LB + 1e-9

    payload = {
        "generated": stamp,
        "workers": WORKERS,
        "time_free_s": TIME_FREE,
        "time_ub80_s": TIME_UB80,
        "wall_s": wall,
        "free": r_free,
        "ub80": r_80,
        "prior": {"status": "FEASIBLE", "obj": PRIOR_OBJ, "lb": PRIOR_LB},
        "best_status": status,
        "best_obj": best_obj,
        "best_lb": best_lb,
        "improved_obj": improved_obj,
        "improved_optimal": optimal and status == "OPTIMAL",
        "improved_lb_vs_prior64": improved_lb,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n")

    md = [
        "# Jobset07 Exact CP-SAT push v4",
        "",
        f"- Generated: **{stamp}** (Asia/Shanghai)",
        f"- Solver: OR-Tools CP-SAT (`solve_cpsat`); **workers={WORKERS}**",
        f"- Budgets: free **{TIME_FREE:.0f}s**; hint ≤80 **{TIME_UB80:.0f}s** (wall **{wall:.1f}s**)",
        "- Mk01 long CP **DONE**; no J08/Mk01 meta thrash; no EasyChair; no PR merge",
        f"- Prior best certificate: **FEASIBLE {PRIOR_OBJ:g}** (paper LB cite **{PRIOR_LB:g}** @ exact-bilge-v1)",
        "- Soft-v3 (workers=1): FEASIBLE 81 / LB 46 (no improve); 1200-v2: FEASIBLE 81 / LB 54",
        f"- Script: `scripts/fjsp_agv_exact_j07_push_v4.py`; log: `{LOG.name}`",
        "",
        "## Results",
        "",
        "| pass | status | Cmax | LB | wall_s | optimal | infeasible |",
        "|---|---|---:|---:|---:|---|---|",
        f"| FREE {TIME_FREE:.0f}s | {r_free.get('status')} | {r_free.get('obj')} | {r_free.get('lb')} | {r_free.get('wall_s')} | {r_free.get('optimal')} | {r_free.get('infeasible')} |",
        f"| UB≤80 {TIME_UB80:.0f}s | {r_80.get('status')} | {r_80.get('obj')} | {r_80.get('lb')} | {r_80.get('wall_s')} | {r_80.get('optimal')} | {r_80.get('infeasible')} |",
        f"| **best (v4)** | **{status}** | **{best_obj:g}** | **{best_lb:g}** | {wall:.1f} | {optimal} | — |",
        "",
        "## Honesty",
        "",
    ]
    if optimal:
        md.append(f"- **NEW OPTIMAL** certificate: Cmax=**{best_obj:g}**.")
    elif improved_obj:
        md.append(f"- Improved FEASIBLE Cmax: **{best_obj:g}** (was {PRIOR_OBJ:g}); still not OPTIMAL.")
    else:
        md.append(f"- **No Cmax improvement** vs prior FEASIBLE **{PRIOR_OBJ:g}** (not OPTIMAL).")
    if improved_lb:
        md.append(f"- LB tightened vs prior paper cite {PRIOR_LB:g}: now **{best_lb:g}**.")
    else:
        md.append(
            f"- LB vs prior paper cite {PRIOR_LB:g}: best across passes = **{best_lb:g}** "
            f"(free LB={r_free.get('lb')}; ub80 LB={r_80.get('lb')}); no tighter certified LB than prior {PRIOR_LB:g}."
        )
    if r_80.get("infeasible"):
        md.append("- UB≤80 proved **infeasible** → OPTIMAL at 81 (if no better feasible).")
    else:
        md.append("- ≤80 remains unresolved (not proven infeasible). † wording stands unless OPTIMAL certified.")
    md.append("")
    OUT_MD.write_text("\n".join(md) + "\n")
    LOG.write_text("\n".join(lines) + "\n")
    log(f"DONE wrote {OUT_MD.name} best={status} {best_obj} LB={best_lb}")
    print(json.dumps({
        "status": status,
        "obj": best_obj,
        "lb": best_lb,
        "optimal": optimal,
        "improved_obj": improved_obj,
        "improved_lb": improved_lb,
        "ub80_status": r_80.get("status"),
    }, indent=2), flush=True)


if __name__ == "__main__":
    main()
