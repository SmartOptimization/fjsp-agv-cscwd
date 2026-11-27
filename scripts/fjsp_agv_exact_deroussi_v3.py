#!/usr/bin/env python3
"""Soft CP-SAT Exact on remaining DeroussiNorre+Layout8 stems (v3).

Stems: fjsp1,3,4,6,7,8,10 (skip 2/5/9 already covered). Soft budgets.
Not Han official. No published-table equality. No PDF/EasyChair/PR.
"""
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

from fjsp_agv.deroussi_loader import load_deroussi_instance

_spec = importlib.util.spec_from_file_location(
    "exact_v0", ROOT / "scripts" / "fjsp_agv_exact_bilge_v0.py"
)
_v0 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_v0)
solve_cpsat = _v0.solve_cpsat

DN = ROOT / "data/instances/DeroussiNorre"
LAYOUT = DN / "Layout8.txt"
OUT_MD = ROOT / "results" / "fjsp-agv-exact-deroussi-v3.md"
OUT_JSON = ROOT / "results" / "fjsp-agv-exact-deroussi-v3.json"
LOG = ROOT / "results" / "_exact_deroussi_v3_run.log"

# Heur UBs: fjspt-expand-v0 dual/overall best. Prefer smaller ops first.
TARGETS = [
    {"stem": "fjsp3", "ops": 16, "heur_ub": 355.0},
    {"stem": "fjsp6", "ops": 18, "heur_ub": 413.0},
    {"stem": "fjsp4", "ops": 19, "heur_ub": 351.0},
    {"stem": "fjsp1", "ops": 19, "heur_ub": 404.0},
    {"stem": "fjsp7", "ops": 19, "heur_ub": 418.0},
    {"stem": "fjsp8", "ops": 20, "heur_ub": 405.0},
    {"stem": "fjsp10", "ops": 21, "heur_ub": 461.0},
]

WORKERS = 6
TIME_FREE = 450.0
TIME_TIGHTEN = 240.0  # optional: under best−1 or FREE@heur if no obj


def log(msg, lines):
    print(msg, flush=True)
    lines.append(msg)


def run_pass(inst, label, time_s, cmax_ub, lines):
    log(f"  [{label}] time={time_s:g}s ub={cmax_ub} workers={WORKERS}", lines)
    r = solve_cpsat(inst, time_limit_s=time_s, cmax_ub=cmax_ub, workers=WORKERS)
    log(f"  [{label}] -> {r}", lines)
    return r


def main():
    tz = ZoneInfo("Asia/Shanghai")
    stamp0 = datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S %Z")
    lines = [
        f"Deroussi Exact v3 start {stamp0}",
        f"workers={WORKERS} free={TIME_FREE}s tighten={TIME_TIGHTEN}s",
        f"stems={[t['stem'] for t in TARGETS]}",
    ]
    results = []

    for t in TARGETS:
        stem = t["stem"]
        heur = float(t["heur_ub"])
        inst = load_deroussi_instance(DN / f"{stem}.txt", LAYOUT, name=stem)
        name = f"{stem}+Layout8"
        log(f"\n=== {name} ops={inst.n_ops} heur={heur} ===", lines)

        best_obj = None
        best_lb = None
        optimal = False
        passes = []
        t0 = time.perf_counter()

        # Pass A: free minimize
        rA = run_pass(inst, "FREE", TIME_FREE, None, lines)
        passes.append({"pass": "FREE", **rA})
        if rA.get("obj") is not None:
            best_obj = float(rA["obj"])
        if rA.get("lb") is not None:
            best_lb = float(rA["lb"])
        if rA.get("optimal"):
            optimal = True
            best_obj = float(rA["obj"])
            best_lb = float(rA.get("lb") or best_obj)

        # Pass B: if no obj yet, FREE under heur UB; else TIGHTEN ≤best−1
        if not optimal:
            if best_obj is None:
                rB = run_pass(inst, f"FREE@heur{heur:g}", TIME_TIGHTEN, heur, lines)
                passes.append({"pass": f"FREE@heur{heur:g}", **rB})
                if rB.get("obj") is not None:
                    best_obj = float(rB["obj"])
                if rB.get("lb") is not None:
                    best_lb = float(rB["lb"]) if best_lb is None else max(best_lb, float(rB["lb"]))
                if rB.get("optimal"):
                    optimal = True
                    best_obj = float(rB["obj"])
                    best_lb = float(rB.get("lb") or best_obj)
            else:
                ub_b = best_obj - 1.0
                rB = run_pass(inst, f"TIGHTEN<={ub_b:g}", TIME_TIGHTEN, ub_b, lines)
                passes.append({"pass": f"TIGHTEN<={ub_b:g}", **rB})
                if rB.get("infeasible"):
                    optimal = True
                    best_lb = best_obj
                elif rB.get("obj") is not None:
                    best_obj = min(best_obj, float(rB["obj"]))
                    if rB.get("lb") is not None:
                        best_lb = max(best_lb or 0.0, float(rB["lb"]))
                    if rB.get("optimal"):
                        optimal = True
                        best_lb = float(rB.get("lb") or best_obj)
                elif rB.get("lb") is not None:
                    best_lb = max(best_lb or 0.0, float(rB["lb"]))

        wall = time.perf_counter() - t0
        if optimal and best_obj is not None:
            best_lb = best_obj
        if best_obj is not None:
            status = "OPTIMAL" if optimal else "FEASIBLE"
            vs = best_obj - heur
        else:
            status = "UNKNOWN"
            vs = None

        row = {
            "name": name,
            "stem": stem,
            "ops": inst.n_ops,
            "heur_ub": heur,
            "status": status,
            "obj": best_obj,
            "lb": best_lb,
            "vs_heur": vs,
            "wall_s": wall,
            "note": f"workers={WORKERS}; free={TIME_FREE:g}s+tighten={TIME_TIGHTEN:g}s",
            "passes": passes,
        }
        results.append(row)
        log(
            f"  => {status} Cmax={best_obj} LB={best_lb} vs_heur={vs} wall={wall:.1f}s",
            lines,
        )

    stamp = datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S %Z")
    payload = {
        "generated": stamp,
        "workers": WORKERS,
        "time_free_s": TIME_FREE,
        "time_tighten_s": TIME_TIGHTEN,
        "results": results,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n")

    md = [
        "# Exact CP-SAT — DeroussiNorre + Layout8 (v3 soft)",
        "",
        f"- Generated: **{stamp}** (Asia/Shanghai)",
        "- Solver: OR-Tools CP-SAT (`solve_cpsat` from exact-bilge-v0); travel-aware decoder contract",
        f"- Budgets: free **{TIME_FREE:.0f}s** + tighten/FREE@heur **{TIME_TIGHTEN:.0f}s**; **workers={WORKERS}**",
        "- Stems: fjsp1,3,4,6,7,8,10 (skip 2/5/9 — already in deroussi-v1/v2)",
        "- Order: smaller ops first (fjsp3→6→4→1→7→8→10)",
        "- Heuristic UBs: `results/fjsp-agv-fjspt-expand-v0.md` (dual/overall best)",
        "- Layout: Berterottiere Layout8 (9×9); **not** claiming equality to published Deroussi tables",
        "- Not Han official; self reimplementation",
        "- No J08/Mk01 meta thrash; no EasyChair submit; no PR merge; **no PDF rebuild** (results md only)",
        f"- Script: `scripts/fjsp_agv_exact_deroussi_v3.py`; log: `{LOG.name}`",
        "",
        "## Results",
        "",
        "| instance | ops | heur UB | status | Exact Cmax | LB | vs heur | wall_s | note |",
        "|---|---:|---:|---|---:|---:|---|---:|---|",
    ]
    for r in results:
        obj_s = "—" if r["obj"] is None else (
            f"**{r['obj']:g}**" if r["status"] == "OPTIMAL" else f"{r['obj']:g}"
        )
        lb_s = f"{r['lb']:g}" if r["lb"] is not None else "—"
        vs_s = "—" if r["vs_heur"] is None else f"{r['vs_heur']:g}"
        wall_s = f"{r['wall_s']:.1f}"
        md.append(
            f"| {r['name']} | {r['ops']} | {r['heur_ub']:g} | **{r['status']}** | {obj_s} | {lb_s} | {vs_s} | {wall_s} | {r.get('note','')} |"
        )

    new_opt = [r for r in results if r["status"] == "OPTIMAL"]
    feasible = [r for r in results if r["status"] == "FEASIBLE"]
    unknown = [r for r in results if r["status"] == "UNKNOWN"]
    beat_heur = [
        r for r in feasible + new_opt
        if r["obj"] is not None and float(r["obj"]) < float(r["heur_ub"]) - 1e-9
    ]

    md += ["", "## Honesty", ""]
    if new_opt:
        md.append(
            "- **NEW OPTIMAL**: "
            + ", ".join(f"{r['name']} Cmax={r['obj']:g}" for r in new_opt)
            + "."
        )
    else:
        md.append("- New Exact **OPTIMAL** certificates in v3: **none**.")
    md.append(
        f"- FEASIBLE: {len(feasible)}; UNKNOWN: {len(unknown)}."
    )
    if beat_heur:
        md.append(
            "- Beat heur UB: "
            + ", ".join(f"{r['name']} {r['heur_ub']:g}→{r['obj']:g}" for r in beat_heur)
            + "."
        )
    else:
        md.append("- No Cmax strictly below heur dual/overall best in this soft pass.")
    md.append("- **No published-table equality** claims for Deroussi.")
    md.append("- PDF rebuild: **no** (default results-md / ledger / STATUS only).")
    md.append("")
    md.append("## Per-pass solver dumps")
    md.append("")
    for r in results:
        md.append(f"- **{r['name']}** ({r['status']} Cmax={r['obj']} LB={r['lb']}):")
        for p in r["passes"]:
            md.append(
                f"  - {p['pass']}: status={p.get('status')} obj={p.get('obj')} lb={p.get('lb')} "
                f"wall={p.get('wall_s')} optimal={p.get('optimal')} infeasible={p.get('infeasible')}"
            )
    md.append("")
    OUT_MD.write_text("\n".join(md) + "\n", encoding="utf-8")
    LOG.write_text("\n".join(lines) + "\n", encoding="utf-8")
    log(f"\nWrote {OUT_MD}", lines)
    LOG.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "new_optimal": [{"name": r["name"], "obj": r["obj"]} for r in new_opt],
                "summary": [
                    {
                        "name": r["name"],
                        "status": r["status"],
                        "obj": r["obj"],
                        "lb": r["lb"],
                    }
                    for r in results
                ],
            },
            indent=2,
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
