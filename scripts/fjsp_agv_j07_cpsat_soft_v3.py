#!/usr/bin/env python3
"""Soft Jobset07 CP-SAT push (workers=1). Leave Mk01 PID 282144 alone. Not Han official."""
from __future__ import annotations

import importlib.util
import json
import sys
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
OUT_MD = ROOT / "results" / "fjsp-agv-exact-j07-soft-v3.md"
OUT_JSON = ROOT / "results" / "fjsp-agv-exact-j07-soft-v3.json"
LOG = ROOT / "results" / "_j07_cpsat_soft_v3.log"
WORKERS = 1
TIME_FREE = 600.0
TIME_UB80 = 300.0  # total ~900s


def main():
    tz = ZoneInfo("Asia/Shanghai")
    stamp = datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S %Z")
    inst = load_nsga_instance(BILGE, "Jobset07", "Layout1")
    lines = []

    def log(msg):
        print(msg, flush=True)
        lines.append(msg)

    log(f"J07 soft CP-SAT v3 start {stamp}")
    log(f"n_ops={inst.n_ops} workers={WORKERS} free={TIME_FREE}s ub80={TIME_UB80}s")
    log("Mk01 long CP left alone (do not kill PID 282144)")

    log("--- FREE minimize ---")
    r_free = solve_cpsat(inst, time_limit_s=TIME_FREE, cmax_ub=None, workers=WORKERS)
    log(f"FREE {r_free}")

    log("--- hint Cmax <= 80 ---")
    r_80 = solve_cpsat(inst, time_limit_s=TIME_UB80, cmax_ub=80, workers=WORKERS)
    log(f"UB80 {r_80}")

    stamp2 = datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S %Z")
    improved_obj = (
        r_free.get("obj") is not None
        and float(r_free["obj"]) < 81.0 - 1e-9
    )
    improved_opt = bool(r_free.get("optimal"))
    improved_lb = (
        r_free.get("lb") is not None
        and float(r_free["lb"]) > 64.0 + 1e-9
    )
    status = r_free.get("status")
    obj = r_free.get("obj")
    lb = r_free.get("lb")

    payload = {
        "generated": stamp2,
        "workers": WORKERS,
        "time_free_s": TIME_FREE,
        "time_ub80_s": TIME_UB80,
        "free": r_free,
        "ub80": r_80,
        "prior": {"status": "FEASIBLE", "obj": 81.0, "lb": 64.0},
        "improved_obj": improved_obj,
        "improved_optimal": improved_opt,
        "improved_lb_vs_prior64": improved_lb,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n")

    md = [
        "# Jobset07 Exact CP-SAT soft push v3",
        "",
        f"- Generated: **{stamp2}** (Asia/Shanghai)",
        f"- Solver: OR-Tools CP-SAT (`solve_cpsat`); **workers={WORKERS}**",
        f"- Budgets: free **{TIME_FREE:.0f}s**; hint ≤80 **{TIME_UB80:.0f}s** (total ≤900s)",
        "- Mk01 long CP PID 282144 left alone; no J08/Mk01 meta thrash",
        "- Prior best certificate: **FEASIBLE 81** (LB 64 @900s; exact-bilge-v1)",
        "- Script: `scripts/fjsp_agv_j07_cpsat_soft_v3.py`; log: `results/_j07_cpsat_soft_v3.log`",
        "",
        "## Results",
        "",
        f"| pass | status | Cmax | LB | wall_s | optimal |",
        f"|---|---|---:|---:|---:|---|",
        f"| FREE {TIME_FREE:.0f}s | {r_free.get('status')} | {r_free.get('obj')} | {r_free.get('lb')} | {r_free.get('wall_s')} | {r_free.get('optimal')} |",
        f"| UB≤80 {TIME_UB80:.0f}s | {r_80.get('status')} | {r_80.get('obj')} | {r_80.get('lb')} | {r_80.get('wall_s')} | {r_80.get('optimal')} |",
        "",
        "## Honesty",
        "",
    ]
    if improved_opt:
        md.append(f"- **NEW OPTIMAL** certificate: Cmax={obj}.")
    elif improved_obj:
        md.append(f"- Improved FEASIBLE Cmax: {obj} (was 81); still not OPTIMAL.")
    else:
        md.append("- **No improvement** vs prior FEASIBLE **81** (not OPTIMAL).")
    if improved_lb:
        md.append(f"- LB tightened vs prior 64: now **{lb}**.")
    else:
        md.append(f"- LB vs prior 64: reported free LB={lb} (no tighter certified LB than prior 64).")
    if r_80.get("infeasible"):
        md.append("- UB≤80 proved **infeasible** → OPTIMAL at 81.")
    else:
        md.append("- ≤80 remains unresolved (not proven infeasible). † wording stands.")
    md.append("")
    OUT_MD.write_text("\n".join(md) + "\n")
    LOG.write_text("\n".join(lines) + "\n")
    log(f"DONE wrote {OUT_MD.name}")
    print(json.dumps({"status": status, "obj": obj, "lb": lb, "optimal": r_free.get("optimal"), "ub80": r_80.get("status")}, indent=2), flush=True)


if __name__ == "__main__":
    main()
