#!/usr/bin/env python3
"""Longer Exact prove on Deroussi Layout8 fjsp9 — v6.

Primary: fjsp9 prior FEASIBLE 320 / LB 275 (heur 335). prove-v5 skipped fjsp9.
Budgets: workers=8; free 2400s + tighten ≤319 (best−1) 1800s
  (brief range free 1800–2400s + tighten 1200–1800s; use upper end).
Not Han official. No published-table equality. No EasyChair/PR/J08/Mk01.
PDF rebuild ONLY if fjsp9 becomes OPTIMAL (parent decides); this script
writes results md/json only.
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
OUT_MD = ROOT / "results" / "fjsp-agv-exact-deroussi-prove-v6.md"
OUT_JSON = ROOT / "results" / "fjsp-agv-exact-deroussi-prove-v6.json"
LOG = ROOT / "results" / "_exact_deroussi_prove_v6_run.log"
PID_FILE = ROOT / "results" / "_exact_deroussi_prove_v6.pid"

F9 = {
    "stem": "fjsp9",
    "ops": 17,
    "heur_ub": 335.0,
    "prior_obj": 320.0,
    "prior_lb": 275.0,
    "time_free": 2400.0,
    "time_tighten": 1800.0,
}

WORKERS = 8


def run_stem(t: dict, log) -> dict:
    stem = t["stem"]
    heur = float(t["heur_ub"])
    prior_obj = float(t["prior_obj"])
    prior_lb = float(t["prior_lb"])
    time_free = float(t["time_free"])
    time_tighten = float(t["time_tighten"])
    inst = load_deroussi_instance(DN / f"{stem}.txt", LAYOUT, name=stem)
    name = f"{stem}+Layout8"
    log(f"\n=== {name} ops={inst.n_ops} heur={heur} prior={prior_obj}/LB{prior_lb} ===")
    log(f"  budgets free={time_free:g}s tighten={time_tighten:g}s workers={WORKERS}")

    best_obj = prior_obj
    best_lb = prior_lb
    optimal = False
    passes = []
    t0 = time.perf_counter()

    log(f"  [FREE] time={time_free:g}s ub=None workers={WORKERS}")
    rA = solve_cpsat(inst, time_limit_s=time_free, cmax_ub=None, workers=WORKERS)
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

    if not optimal:
        ub_b = best_obj - 1.0
        log(f"  [TIGHTEN<={ub_b:g}] time={time_tighten:g}s ub={ub_b:g} workers={WORKERS}")
        rB = solve_cpsat(inst, time_limit_s=time_tighten, cmax_ub=ub_b, workers=WORKERS)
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
        elif rB.get("lb") is not None:
            best_lb = max(best_lb, float(rB["lb"]))

    wall = time.perf_counter() - t0
    if optimal and best_obj is not None:
        best_lb = best_obj
    status = "OPTIMAL" if optimal else "FEASIBLE"
    vs = best_obj - heur
    improved = best_obj < prior_obj - 1e-9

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
        "time_free_s": time_free,
        "time_tighten_s": time_tighten,
        "note": (
            f"workers={WORKERS}; free={time_free:g}s+tighten={time_tighten:g}s; "
            f"prior={prior_obj:g}/LB{prior_lb:g}"
        ),
        "passes": passes,
    }
    log(
        f"  => {status} Cmax={best_obj} LB={best_lb} vs_heur={vs} "
        f"improved_vs_prior={improved} wall={wall:.1f}s"
    )
    return row


def _write_outputs(results, stamp_partial, tz, lines, stamp=None):
    if stamp is None:
        stamp = datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S %Z")
        if stamp_partial:
            stamp = stamp + " (partial checkpoint)"
    payload = {
        "generated": stamp,
        "workers": WORKERS,
        "primary": "fjsp9",
        "results": results,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    md = [
        "# Exact CP-SAT — DeroussiNorre + Layout8 prove (v6 longer fjsp9)",
        "",
        f"- Generated: **{stamp}** (Asia/Shanghai)",
        "- Solver: OR-Tools CP-SAT (`solve_cpsat` from exact-bilge-v0); travel-aware decoder contract",
        f"- Budgets: free **{F9['time_free']:.0f}s** + tighten ≤best−1 **{F9['time_tighten']:.0f}s**; **workers={WORKERS}**",
        "- Stem: **fjsp9+Layout8** (prove-v5 skipped fjsp9; prior FEASIBLE **320**/LB**275**)",
        "- Prior: fjsp9 FEASIBLE **320**/LB**275** (`results/fjsp-agv-exact-deroussi-v2.md`)",
        "- Heuristic UB: fjsp9 **335** (`results/fjsp-agv-fjspt-expand-v0.md`)",
        "- Known Deroussi OPTIMALs (pre-v6): fjsp5=275, fjsp3=321",
        "- Layout: Berterottiere Layout8 (9×9); **not** claiming equality to published Deroussi tables",
        "- Not Han official; self reimplementation",
        "- No J08/Mk01 meta thrash; no EasyChair submit; no PR merge",
        f"- Script: `scripts/fjsp_agv_exact_deroussi_prove_v6.py`; log: `{LOG.name}`",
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
    f9_opt = any(r["stem"] == "fjsp9" and r["status"] == "OPTIMAL" for r in results)

    md += ["", "## Honesty", ""]
    if new_opt:
        md.append(
            "- **NEW OPTIMAL**: "
            + ", ".join(f"{r['name']} Cmax={r['obj']:g}" for r in new_opt)
            + "."
        )
    else:
        md.append("- New Exact **OPTIMAL** certificates in v6: **none**.")
    md.append(f"- FEASIBLE: {len(feasible)}.")
    if beat_prior:
        md.append(
            "- Improved vs prior: "
            + ", ".join(f"{r['name']} {r['prior_obj']:g}→{r['obj']:g}" for r in beat_prior)
            + "."
        )
    else:
        md.append("- No Cmax improvement vs prior on completed stems.")
    md.append("- **No published-table equality** claims for Deroussi.")
    if f9_opt:
        md.append(
            "- PDF rebuild: **yes candidate** (fjsp9 OPTIMAL → one-line Limitations "
            "add fjsp9 to OPTIMAL list with fjsp5=275 fjsp3=321; keep ≤5p + refresh zips)."
        )
    else:
        md.append(
            "- PDF rebuild: **no** (results-md / ledger / STATUS only; fjsp9 not OPTIMAL)."
        )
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

    log(f"Deroussi Exact prove v6 start {stamp0}")
    log(
        f"workers={WORKERS} fjsp9 free={F9['time_free']:g}s "
        f"tighten={F9['time_tighten']:g}s (≤best−1)"
    )
    log("No published-table equality; no EasyChair/PR; no J08/Mk01 thrash; results-md only")
    log("PDF rebuild ONLY if fjsp9 OPTIMAL")

    results = []
    row9 = run_stem(F9, log)
    results.append(row9)
    # checkpoint after FREE+TIGHTEN (single stem)
    stamp = datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S %Z")
    payload_paths = _write_outputs(
        results, stamp_partial=False, tz=tz, lines=lines, stamp=stamp
    )
    new_opt = [r for r in results if r["status"] == "OPTIMAL"]
    log(f"\nDone {stamp}; new_OPTIMAL={len(new_opt)}")
    log(f"Wrote {OUT_MD}")
    print(
        json.dumps(
            {
                "new_optimal": [
                    {"name": r["name"], "obj": r["obj"]} for r in new_opt
                ],
                "fjsp9_optimal": any(
                    r["stem"] == "fjsp9" and r["status"] == "OPTIMAL" for r in results
                ),
                "summary": [
                    {
                        "name": r["name"],
                        "status": r["status"],
                        "obj": r["obj"],
                        "lb": r["lb"],
                        "improved_vs_prior": r["improved_vs_prior"],
                        "wall_s": r["wall_s"],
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


if __name__ == "__main__":
    main()
