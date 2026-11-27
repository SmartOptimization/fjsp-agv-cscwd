#!/usr/bin/env python3
"""Longer Exact prove on closest Deroussi Layout8 gaps (v4).

Targets: fjsp3 (prior FEASIBLE 321/LB201), fjsp4 (prior FEASIBLE 323/LB206).
Budgets: workers=8; free 1800s + tighten ≤best−1 1200s each.
If one hits OPTIMAL early, remaining stem still gets full budgets (push).
Not Han official. No published-table equality. No EasyChair/PR/J08/Mk01.
PDF rebuild only if NEW OPTIMAL (parent decides fold); this script writes results only.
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
OUT_MD = ROOT / "results" / "fjsp-agv-exact-deroussi-prove-v4.md"
OUT_JSON = ROOT / "results" / "fjsp-agv-exact-deroussi-prove-v4.json"
LOG = ROOT / "results" / "_exact_deroussi_prove_v4_run.log"
PID_FILE = ROOT / "results" / "_exact_deroussi_prove_v4.pid"

# Closest gaps from deroussi-v3; smaller ops first.
TARGETS = [
    {
        "stem": "fjsp3",
        "ops": 16,
        "heur_ub": 355.0,
        "prior_obj": 321.0,
        "prior_lb": 201.0,
    },
    {
        "stem": "fjsp4",
        "ops": 19,
        "heur_ub": 351.0,
        "prior_obj": 323.0,
        "prior_lb": 206.0,
    },
]

WORKERS = 8
TIME_FREE = 1800.0
TIME_TIGHTEN = 1200.0


def main():
    tz = ZoneInfo("Asia/Shanghai")
    stamp0 = datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S %Z")
    PID_FILE.write_text(str(__import__("os").getpid()) + "\n")
    lines: list[str] = []

    def log(msg: str) -> None:
        print(msg, flush=True)
        lines.append(msg)
        try:
            LOG.write_text("\n".join(lines) + "\n", encoding="utf-8")
        except Exception:
            pass

    log(f"Deroussi Exact prove v4 start {stamp0}")
    log(f"workers={WORKERS} free={TIME_FREE:g}s tighten={TIME_TIGHTEN:g}s")
    log(f"stems={[t['stem'] for t in TARGETS]} (closest Layout8 gaps)")
    log("No published-table equality; no EasyChair/PR; no J08/Mk01 thrash; results-md only")

    results = []
    new_opt_count = 0

    for t in TARGETS:
        stem = t["stem"]
        heur = float(t["heur_ub"])
        prior_obj = float(t["prior_obj"])
        prior_lb = float(t["prior_lb"])
        inst = load_deroussi_instance(DN / f"{stem}.txt", LAYOUT, name=stem)
        name = f"{stem}+Layout8"
        log(f"\n=== {name} ops={inst.n_ops} heur={heur} prior={prior_obj}/LB{prior_lb} ===")

        best_obj = prior_obj
        best_lb = prior_lb
        optimal = False
        passes = []
        t0 = time.perf_counter()

        # Pass A: long free minimize (may improve Cmax / raise LB)
        log(f"  [FREE] time={TIME_FREE:g}s ub=None workers={WORKERS}")
        rA = solve_cpsat(inst, time_limit_s=TIME_FREE, cmax_ub=None, workers=WORKERS)
        log(f"  [FREE] -> {rA}")
        passes.append({"pass": "FREE", **rA})
        if rA.get("obj") is not None:
            best_obj = min(best_obj, float(rA["obj"]))
        if rA.get("lb") is not None:
            best_lb = max(best_lb, float(rA["lb"]))
        if rA.get("optimal"):
            optimal = True
            best_obj = float(rA["obj"])
            best_lb = float(rA.get("lb") or best_obj)

        # Pass B: tighten ≤best−1 to prove OPTIMAL / improve further
        if not optimal:
            ub_b = best_obj - 1.0
            log(f"  [TIGHTEN<={ub_b:g}] time={TIME_TIGHTEN:g}s ub={ub_b:g} workers={WORKERS}")
            rB = solve_cpsat(inst, time_limit_s=TIME_TIGHTEN, cmax_ub=ub_b, workers=WORKERS)
            log(f"  [TIGHTEN<={ub_b:g}] -> {rB}")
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
                elif not optimal:
                    # improved feasible but not certified: one more short tighten if improved
                    if float(rB["obj"]) < prior_obj - 1e-9:
                        ub_c = best_obj - 1.0
                        # leftover push using same tighten budget fraction already spent;
                        # skip extra — keep within declared budgets
                        pass
            elif rB.get("lb") is not None:
                best_lb = max(best_lb, float(rB["lb"]))

        wall = time.perf_counter() - t0
        if optimal and best_obj is not None:
            best_lb = best_obj
        status = "OPTIMAL" if optimal else "FEASIBLE"
        vs = best_obj - heur
        improved = best_obj < prior_obj - 1e-9
        if optimal:
            new_opt_count += 1

        row = {
            "name": name,
            "stem": stem,
            "ops": inst.n_ops,
            "heur_ub": heur,
            "prior_obj": prior_obj,
            "prior_lb": prior_lb,
            "status": status,
            "obj": best_obj,
            "lb": best_lb,
            "vs_heur": vs,
            "improved_vs_prior": improved,
            "wall_s": wall,
            "note": (
                f"workers={WORKERS}; free={TIME_FREE:g}s+tighten={TIME_TIGHTEN:g}s; "
                f"prior={prior_obj:g}/LB{prior_lb:g}"
            ),
            "passes": passes,
        }
        results.append(row)
        log(
            f"  => {status} Cmax={best_obj} LB={best_lb} vs_heur={vs} "
            f"improved_vs_prior={improved} wall={wall:.1f}s"
        )

        # Checkpoint md/json after each stem so a kill still leaves partials
        _write_outputs(results, stamp_partial=True, tz=tz, lines=lines, log=log)

    stamp = datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S %Z")
    payload_paths = _write_outputs(results, stamp_partial=False, tz=tz, lines=lines, log=log, stamp=stamp)
    log(f"\nDone {stamp}; new_OPTIMAL={new_opt_count}")
    log(f"Wrote {OUT_MD}")
    print(
        json.dumps(
            {
                "new_optimal": [
                    {"name": r["name"], "obj": r["obj"]}
                    for r in results
                    if r["status"] == "OPTIMAL"
                ],
                "summary": [
                    {
                        "name": r["name"],
                        "status": r["status"],
                        "obj": r["obj"],
                        "lb": r["lb"],
                        "improved_vs_prior": r["improved_vs_prior"],
                    }
                    for r in results
                ],
                "paths": payload_paths,
            },
            indent=2,
        ),
        flush=True,
    )
    try:
        PID_FILE.unlink(missing_ok=True)
    except Exception:
        pass


def _write_outputs(results, stamp_partial, tz, lines, log, stamp=None):
    if stamp is None:
        stamp = datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S %Z")
        if stamp_partial:
            stamp = stamp + " (partial checkpoint)"
    payload = {
        "generated": stamp,
        "workers": WORKERS,
        "time_free_s": TIME_FREE,
        "time_tighten_s": TIME_TIGHTEN,
        "results": results,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    md = [
        "# Exact CP-SAT — DeroussiNorre + Layout8 prove (v4 longer)",
        "",
        f"- Generated: **{stamp}** (Asia/Shanghai)",
        "- Solver: OR-Tools CP-SAT (`solve_cpsat` from exact-bilge-v0); travel-aware decoder contract",
        f"- Budgets: free **{TIME_FREE:.0f}s** + tighten ≤best−1 **{TIME_TIGHTEN:.0f}s**; **workers={WORKERS}**",
        "- Stems: **fjsp3**, **fjsp4** (closest Layout8 gaps from deroussi-v3)",
        "- Prior: fjsp3 FEASIBLE **321**/LB**201**; fjsp4 FEASIBLE **323**/LB**206** (`results/fjsp-agv-exact-deroussi-v3.md`)",
        "- Heuristic UBs: fjsp3 **355**, fjsp4 **351** (`results/fjsp-agv-fjspt-expand-v0.md`)",
        "- Layout: Berterottiere Layout8 (9×9); **not** claiming equality to published Deroussi tables",
        "- Not Han official; self reimplementation",
        "- No J08/Mk01 meta thrash; no EasyChair submit; no PR merge",
        f"- Script: `scripts/fjsp_agv_exact_deroussi_prove_v4.py`; log: `{LOG.name}`",
        "",
        "## Results",
        "",
        "| instance | ops | heur UB | prior | status | Exact Cmax | LB | vs heur | vs prior | wall_s | note |",
        "|---|---:|---:|---:|---|---:|---:|---|---|---:|---|",
    ]
    for r in results:
        obj_s = "—" if r["obj"] is None else (
            f"**{r['obj']:g}**" if r["status"] == "OPTIMAL" else f"{r['obj']:g}"
        )
        lb_s = f"{r['lb']:g}" if r["lb"] is not None else "—"
        vs_s = "—" if r["vs_heur"] is None else f"{r['vs_heur']:g}"
        prior_s = f"{r['prior_obj']:g}/LB{r['prior_lb']:g}"
        vs_p = "improved" if r.get("improved_vs_prior") else "same/worse"
        wall_s = f"{r['wall_s']:.1f}"
        md.append(
            f"| {r['name']} | {r['ops']} | {r['heur_ub']:g} | {prior_s} | **{r['status']}** | "
            f"{obj_s} | {lb_s} | {vs_s} | {vs_p} | {wall_s} | {r.get('note','')} |"
        )

    new_opt = [r for r in results if r["status"] == "OPTIMAL"]
    feasible = [r for r in results if r["status"] == "FEASIBLE"]
    beat_prior = [r for r in results if r.get("improved_vs_prior")]

    md += ["", "## Honesty", ""]
    if new_opt:
        md.append(
            "- **NEW OPTIMAL**: "
            + ", ".join(f"{r['name']} Cmax={r['obj']:g}" for r in new_opt)
            + "."
        )
    else:
        md.append("- New Exact **OPTIMAL** certificates in v4: **none**.")
    md.append(f"- FEASIBLE: {len(feasible)}.")
    if beat_prior:
        md.append(
            "- Improved vs v3 prior: "
            + ", ".join(f"{r['name']} {r['prior_obj']:g}→{r['obj']:g}" for r in beat_prior)
            + "."
        )
    else:
        md.append("- No Cmax improvement vs v3 prior on completed stems.")
    md.append("- **No published-table equality** claims for Deroussi.")
    if new_opt:
        md.append(
            "- PDF rebuild: **candidate** (parent may fold one-line supplementary note if ≤5 pages); "
            "this pass still prefers results md + ledger + STATUS."
        )
    else:
        md.append("- PDF rebuild: **no** (results-md / ledger / STATUS only).")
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
    return {
        "md": str(OUT_MD),
        "json": str(OUT_JSON),
        "log": str(LOG),
    }


if __name__ == "__main__":
    main()
