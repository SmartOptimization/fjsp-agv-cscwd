#!/usr/bin/env python3
"""Cheap CP-SAT Exact on 1–2 DeroussiNorre instances (Layout8). Not Han official.

Avoid thrashing Mk01 long CP: few workers, short free timeout.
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

from fjsp_agv.deroussi_loader import load_deroussi_instance

_spec = importlib.util.spec_from_file_location(
    "exact_v0", ROOT / "scripts" / "fjsp_agv_exact_bilge_v0.py"
)
_v0 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_v0)
solve_cpsat = _v0.solve_cpsat

DN = ROOT / "data/instances/DeroussiNorre"
LAYOUT = DN / "Layout8.txt"
OUT = ROOT / "results" / "fjsp-agv-exact-deroussi-v1.md"

# Heuristic UBs from results/fjsp-agv-fjspt-expand-v0.md (dual/overall best)
TARGETS = [
    # fjsp5 already OPTIMAL 275 in exact-bilge-v1 — skip; certify two more
    ("fjsp2", 346.0),
    ("fjsp9", 335.0),
]
TIME_FREE = 150.0
TIME_HINT = 60.0
WORKERS = 2  # leave headroom for Mk01 PID 282144


def classify(r_free, r_m1, heur_ub):
    if r_free.get("optimal") and r_free.get("obj") is not None:
        obj = float(r_free["obj"])
        return "OPTIMAL", obj, float(r_free.get("lb") or obj), abs(obj - heur_ub) < 1e-9, obj - heur_ub
    if (
        r_m1
        and r_m1.get("infeasible")
        and r_free.get("obj") is not None
        and abs(float(r_free["obj"]) - heur_ub) < 1e-9
    ):
        return "OPTIMAL", float(heur_ub), float(heur_ub), True, 0.0
    if r_free.get("obj") is not None:
        obj = float(r_free["obj"])
        lb = r_free.get("lb")
        lb = float(lb) if lb is not None else None
        if lb is not None and abs(lb - obj) < 1e-9:
            return "OPTIMAL", obj, lb, abs(obj - heur_ub) < 1e-9, obj - heur_ub
        return "FEASIBLE", obj, lb, False, obj - heur_ub
    return r_free.get("status", "TIMEOUT"), None, r_free.get("lb"), False, None


def main():
    tz = ZoneInfo("Asia/Shanghai")
    stamp = datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S %Z")
    rows = []
    # Record prior fjsp5 cert for continuity
    prior = {
        "name": "fjsp5+Layout8",
        "ops": 13,
        "heur_ub": 275.0,
        "status": "OPTIMAL",
        "obj": 275.0,
        "lb": 275.0,
        "match_heur": True,
        "gap": 0.0,
        "wall_s": None,
        "note": "prior: results/fjsp-agv-exact-bilge-v1.md (not re-run)",
    }
    rows.append(prior)

    for stem, ub in TARGETS:
        inst = load_deroussi_instance(DN / f"{stem}.txt", LAYOUT, name=stem)
        name = f"{stem}+Layout8"
        print(f"\n=== {name} ops={inst.n_ops} heur_UB={ub} workers={WORKERS} ===", flush=True)
        t0 = time.perf_counter()
        r_free = solve_cpsat(inst, time_limit_s=TIME_FREE, cmax_ub=None, workers=WORKERS)
        print(f"  free: {r_free}", flush=True)
        r_m1 = solve_cpsat(inst, time_limit_s=TIME_HINT, cmax_ub=ub - 1, workers=WORKERS)
        print(f"  hint<={ub-1:g}: {r_m1}", flush=True)
        status, obj, lb, match, gap = classify(r_free, r_m1, ub)
        if r_free.get("optimal") and r_free.get("obj") is not None:
            status, obj = "OPTIMAL", float(r_free["obj"])
            lb = float(r_free.get("lb") or obj)
            match = abs(obj - ub) < 1e-9
            gap = obj - ub
        wall = time.perf_counter() - t0
        rows.append({
            "name": name,
            "ops": inst.n_ops,
            "heur_ub": ub,
            "status": status,
            "obj": obj,
            "lb": lb,
            "match_heur": match,
            "gap": gap,
            "wall_s": wall,
            "note": f"free={TIME_FREE:g}s hint={TIME_HINT:g}s workers={WORKERS}",
            "r_free": r_free,
            "r_m1": r_m1,
        })
        print(f"  => {status} obj={obj} lb={lb} wall={wall:.1f}s", flush=True)

    lines = [
        "# Exact CP-SAT — DeroussiNorre + Layout8 (v1)",
        "",
        f"- Generated: **{stamp}** (Asia/Shanghai)",
        "- Solver: OR-Tools CP-SAT (`solve_cpsat` from exact-bilge-v0); travel-aware decoder contract",
        f"- Free timeout: {TIME_FREE:g}s; prove heur−1: {TIME_HINT:g}s; workers={WORKERS} (Mk01 long CP left alone)",
        "- Heuristic UBs: `results/fjsp-agv-fjspt-expand-v0.md` (dual/overall best)",
        "- Layout: Berterottiere Layout8 (9×9); **not** claiming equality to published Deroussi tables",
        "- Not Han official; self reimplementation",
        "",
        "## Results",
        "",
        "| instance | ops | heur UB | status | Exact Cmax | LB | match heur | gap | wall_s |",
        "|---|---:|---:|---|---:|---:|---|---:|---:|",
    ]
    for r in rows:
        obj_s = f"**{r['obj']}**" if r["status"] == "OPTIMAL" and r["obj"] is not None else ("" if r["obj"] is None else str(r["obj"]))
        if r["status"] == "OPTIMAL" and r["obj"] is not None:
            obj_s = f"**{r['obj']:g}**"
        elif r["obj"] is not None:
            obj_s = f"{r['obj']:g}"
        else:
            obj_s = "—"
        lb_s = "—" if r["lb"] is None else f"{r['lb']:g}"
        wall_s = "—" if r["wall_s"] is None else f"{r['wall_s']:.1f}"
        gap_s = "—" if r["gap"] is None else f"{r['gap']:g}"
        lines.append(
            f"| {r['name']} | {r['ops']} | {r['heur_ub']:g} | **{r['status']}** | {obj_s} | {lb_s} | "
            f"{'yes' if r['match_heur'] else 'no'} | {gap_s} | {wall_s} |"
        )
    lines += [
        "",
        "## Notes",
        "",
        "- OPTIMAL = free model OPTIMAL, or (Cmax ≤ heur−1 INFEASIBLE ∧ feasible at heur).",
        "- fjsp5 OPTIMAL 275 carried from `results/fjsp-agv-exact-bilge-v1.md` (optional Deroussi row).",
        "- Cheap pass: only two new instances beyond fjsp5; larger fjsp* left for later.",
        "",
        "## Per-run solver dumps",
        "",
    ]
    for r in rows:
        if "r_free" not in r:
            lines.append(f"- **{r['name']}**: {r.get('note')}")
            continue
        lines.append(f"- **{r['name']}**: free=`{r['r_free']}`; hint=`{r['r_m1']}`; {r['note']}")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nWrote {OUT}", flush=True)


if __name__ == "__main__":
    main()
