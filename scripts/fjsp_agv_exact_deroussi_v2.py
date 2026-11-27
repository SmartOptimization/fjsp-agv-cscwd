#!/usr/bin/env python3
"""Longer CP-SAT Exact on DeroussiNorre fjsp2/fjsp9 + Layout8 (v2).

Mk01 long CP is DONE; workers=8 OK. Not Han official. No published-table equality.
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
OUT_MD = ROOT / "results" / "fjsp-agv-exact-deroussi-v2.md"
OUT_JSON = ROOT / "results" / "fjsp-agv-exact-deroussi-v2.json"
LOG = ROOT / "results" / "_exact_deroussi_v2_run.log"

# Heuristic UBs: fjspt-expand-v0 dual/overall best
# Prior Exact v1 bests carried as warm start targets
TARGETS = [
    {
        "stem": "fjsp2",
        "ops": 15,
        "heur_ub": 346.0,
        "prior_exact": 335.0,
        "prior_lb": 150.0,
        "prior_status": "FEASIBLE",
    },
    {
        "stem": "fjsp9",
        "ops": 17,
        "heur_ub": 335.0,
        "prior_exact": 320.0,
        "prior_lb": 179.0,
        "prior_status": "FEASIBLE",
    },
]
# fjsp5 carried (not re-run)
Fjsp5 = {
    "stem": "fjsp5",
    "ops": 13,
    "heur_ub": 275.0,
    "status": "OPTIMAL",
    "obj": 275.0,
    "lb": 275.0,
    "note": "prior: exact-bilge-v1 / deroussi-v1 (not re-run)",
}

WORKERS = 8
TIME_FREE = 900.0
TIME_TIGHTEN = 600.0  # search / prove under best-1
TIME_PROVE = 600.0    # extra prove if needed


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
    lines = [f"Deroussi Exact v2 start {stamp0}", f"workers={WORKERS} free={TIME_FREE}s tighten={TIME_TIGHTEN}s prove={TIME_PROVE}s"]
    results = []

    # Carry fjsp5
    results.append({
        "name": "fjsp5+Layout8",
        **{k: Fjsp5[k] for k in ("ops", "heur_ub", "status", "obj", "lb")},
        "vs_heur": 0.0,
        "wall_s": None,
        "note": Fjsp5["note"],
        "passes": [],
    })

    for t in TARGETS:
        stem = t["stem"]
        inst = load_deroussi_instance(DN / f"{stem}.txt", LAYOUT, name=stem)
        name = f"{stem}+Layout8"
        log(f"\n=== {name} ops={inst.n_ops} heur={t['heur_ub']} prior_exact={t['prior_exact']} ===", lines)

        best_obj = float(t["prior_exact"])
        best_lb = float(t["prior_lb"])
        optimal = False
        passes = []
        t0 = time.perf_counter()

        # Pass A: free minimize
        rA = run_pass(inst, "FREE", TIME_FREE, None, lines)
        passes.append({"pass": "FREE", **rA})
        if rA.get("obj") is not None:
            best_obj = min(best_obj, float(rA["obj"]))
        if rA.get("lb") is not None:
            best_lb = max(best_lb, float(rA["lb"]))
        if rA.get("optimal"):
            optimal = True
            best_obj = float(rA["obj"])
            best_lb = float(rA.get("lb") or best_obj)

        # Pass B: search under prior/best − 1 (improve or prove)
        if not optimal:
            ub_b = best_obj - 1.0
            rB = run_pass(inst, f"TIGHTEN<={ub_b:g}", TIME_TIGHTEN, ub_b, lines)
            passes.append({"pass": f"TIGHTEN<={ub_b:g}", **rB})
            if rB.get("infeasible"):
                optimal = True
                best_lb = best_obj
            elif rB.get("obj") is not None:
                best_obj = min(best_obj, float(rB["obj"]))
                if rB.get("lb") is not None:
                    best_lb = max(best_lb, float(rB["lb"]))
                if rB.get("optimal"):
                    optimal = True
                    best_lb = float(rB.get("lb") or best_obj)
            elif rB.get("lb") is not None:
                best_lb = max(best_lb, float(rB["lb"]))

        # Pass C: if improved in B, re-prove under new best−1; else extra free@UB=best for LB
        if not optimal:
            ub_c = best_obj - 1.0
            # Only re-prove if B did not already prove at this ub, or obj improved after B start
            need_prove = True
            for p in passes:
                if p.get("infeasible") and "TIGHTEN" in p.get("pass", ""):
                    # check if same ub
                    if p["pass"].endswith(f"<={ub_c:g}"):
                        need_prove = False
            if need_prove and any(
                p.get("obj") is not None and float(p["obj"]) < float(t["prior_exact"]) - 1e-9
                for p in passes
            ):
                rC = run_pass(inst, f"PROVE<={ub_c:g}", TIME_PROVE, ub_c, lines)
                passes.append({"pass": f"PROVE<={ub_c:g}", **rC})
                if rC.get("infeasible"):
                    optimal = True
                    best_lb = best_obj
                elif rC.get("obj") is not None:
                    best_obj = min(best_obj, float(rC["obj"]))
                    if rC.get("lb") is not None:
                        best_lb = max(best_lb, float(rC["lb"]))
                    if rC.get("optimal"):
                        optimal = True
                        best_lb = float(rC.get("lb") or best_obj)
                elif rC.get("lb") is not None:
                    best_lb = max(best_lb, float(rC["lb"]))
            else:
                # Extra focused free under known best (LB pressure)
                rC = run_pass(inst, f"FREE@UB{best_obj:g}", TIME_PROVE, best_obj, lines)
                passes.append({"pass": f"FREE@UB{best_obj:g}", **rC})
                if rC.get("optimal"):
                    optimal = True
                    best_obj = float(rC["obj"])
                    best_lb = float(rC.get("lb") or best_obj)
                elif rC.get("obj") is not None:
                    best_obj = min(best_obj, float(rC["obj"]))
                    if rC.get("lb") is not None:
                        best_lb = max(best_lb, float(rC["lb"]))
                elif rC.get("lb") is not None:
                    best_lb = max(best_lb, float(rC["lb"]))

        wall = time.perf_counter() - t0
        if optimal and best_lb is not None and abs(best_lb - best_obj) > 1e-6:
            best_lb = best_obj
        status = "OPTIMAL" if optimal else "FEASIBLE"
        vs = best_obj - float(t["heur_ub"])
        row = {
            "name": name,
            "ops": inst.n_ops,
            "heur_ub": t["heur_ub"],
            "prior_exact": t["prior_exact"],
            "prior_lb": t["prior_lb"],
            "status": status,
            "obj": best_obj,
            "lb": best_lb,
            "vs_heur": vs,
            "wall_s": wall,
            "note": f"workers={WORKERS}; free={TIME_FREE:g}s+tighten/prove",
            "passes": passes,
        }
        results.append(row)
        log(f"  => {status} Cmax={best_obj} LB={best_lb} vs_heur={vs:g} wall={wall:.1f}s", lines)

    stamp = datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S %Z")
    payload = {
        "generated": stamp,
        "workers": WORKERS,
        "time_free_s": TIME_FREE,
        "time_tighten_s": TIME_TIGHTEN,
        "time_prove_s": TIME_PROVE,
        "results": results,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n")

    md = [
        "# Exact CP-SAT — DeroussiNorre + Layout8 (v2)",
        "",
        f"- Generated: **{stamp}** (Asia/Shanghai)",
        "- Solver: OR-Tools CP-SAT (`solve_cpsat` from exact-bilge-v0); travel-aware decoder contract",
        f"- Budgets: free **{TIME_FREE:.0f}s** + tighten ≤best−1 **{TIME_TIGHTEN:.0f}s** + prove/free@UB **{TIME_PROVE:.0f}s**; **workers={WORKERS}**",
        "- Heuristic UBs: `results/fjsp-agv-fjspt-expand-v0.md` (dual/overall best)",
        "- Prior Exact: `results/fjsp-agv-exact-deroussi-v1.md` (fjsp2 FEASIBLE 335; fjsp9 FEASIBLE 320; fjsp5 OPTIMAL 275)",
        "- Layout: Berterottiere Layout8 (9×9); **not** claiming equality to published Deroussi tables",
        "- Not Han official; self reimplementation",
        "- Mk01 long CP DONE; no J08/Mk01 meta thrash; no EasyChair submit; no PR merge",
        f"- Script: `scripts/fjsp_agv_exact_deroussi_v2.py`; log: `{LOG.name}`",
        "",
        "## Results (best across v2 passes; v1 prior carried as floor)",
        "",
        "| instance | ops | heur UB | prior Exact | status | Exact Cmax | LB | vs heur | wall_s | note |",
        "|---|---:|---:|---:|---|---:|---:|---|---:|---|",
    ]
    for r in results:
        obj_s = f"**{r['obj']:g}**" if r["status"] == "OPTIMAL" else f"{r['obj']:g}"
        lb_s = f"{r['lb']:g}" if r["lb"] is not None else "—"
        wall_s = "—" if r["wall_s"] is None else f"{r['wall_s']:.1f}"
        prior_s = "—" if "prior_exact" not in r else f"{r['prior_exact']:g}"
        vs_s = f"{r['vs_heur']:g}" if r.get("vs_heur") is not None else "—"
        md.append(
            f"| {r['name']} | {r['ops']} | {r['heur_ub']:g} | {prior_s} | **{r['status']}** | {obj_s} | {lb_s} | {vs_s} | {wall_s} | {r.get('note','')} |"
        )

    new_opt = [r for r in results if r["status"] == "OPTIMAL" and r["name"] != "fjsp5+Layout8"]
    improved = [
        r for r in results
        if "prior_exact" in r and r["obj"] is not None and float(r["obj"]) < float(r["prior_exact"]) - 1e-9
    ]
    tighter_lb = [
        r for r in results
        if "prior_lb" in r and r["lb"] is not None and float(r["lb"]) > float(r["prior_lb"]) + 1e-9
    ]

    md += [
        "",
        "## Honesty",
        "",
    ]
    if new_opt:
        md.append(
            "- **NEW OPTIMAL** beyond fjsp5: "
            + ", ".join(f"{r['name']} Cmax={r['obj']:g}" for r in new_opt)
            + "."
        )
    else:
        md.append("- New Exact **OPTIMAL** certificates beyond fjsp5: **none** in this longer pass.")
    if improved:
        md.append(
            "- Improved FEASIBLE Cmax vs v1: "
            + ", ".join(f"{r['name']} {r['prior_exact']:g}→{r['obj']:g}" for r in improved)
            + "."
        )
    else:
        md.append("- No FEASIBLE Cmax improvement vs v1 (fjsp2=335 / fjsp9=320 floors held or matched).")
    if tighter_lb:
        md.append(
            "- LB tightened vs v1: "
            + ", ".join(f"{r['name']} {r['prior_lb']:g}→{r['lb']:g}" for r in tighter_lb)
            + "."
        )
    else:
        md.append("- No LB tightening beyond v1 priors (fjsp2 LB≥150 / fjsp9 LB≥179).")
    md.append("- **No published-table equality** claims for Deroussi.")
    md.append("")
    md.append("## Per-pass solver dumps")
    md.append("")
    for r in results:
        if not r.get("passes"):
            md.append(f"- **{r['name']}**: {r.get('note')}")
            continue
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
    print(json.dumps({
        "new_optimal": [{"name": r["name"], "obj": r["obj"]} for r in new_opt],
        "improved": [{"name": r["name"], "obj": r["obj"]} for r in improved],
        "summary": [
            {"name": r["name"], "status": r["status"], "obj": r["obj"], "lb": r["lb"]}
            for r in results
        ],
    }, indent=2), flush=True)


if __name__ == "__main__":
    main()
