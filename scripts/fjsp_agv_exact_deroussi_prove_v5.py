#!/usr/bin/env python3
"""Longer Exact prove on Deroussi Layout8 fjsp2 (+ optional light fjsp9) — v5.

Primary: fjsp2 prior FEASIBLE 335 / LB 264 (heur 346).
Budgets: workers=8; free 2400s + tighten ≤334 (best−1) 1800s.
Optional: if fjsp2 finishes with ≥45min wall budget left relative to
expected max (~4200s), light-push fjsp9 (prior 320/LB275) with free 1200s
+ tighten ≤best−1 900s (≤45min extra).
Not Han official. No published-table equality. No EasyChair/PR/J08/Mk01.
PDF rebuild ONLY if fjsp2 becomes OPTIMAL (parent decides); this script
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
OUT_MD = ROOT / "results" / "fjsp-agv-exact-deroussi-prove-v5.md"
OUT_JSON = ROOT / "results" / "fjsp-agv-exact-deroussi-prove-v5.json"
LOG = ROOT / "results" / "_exact_deroussi_prove_v5_run.log"
PID_FILE = ROOT / "results" / "_exact_deroussi_prove_v5.pid"

# Primary target
F2 = {
    "stem": "fjsp2",
    "ops": 15,
    "heur_ub": 346.0,
    "prior_obj": 335.0,
    "prior_lb": 264.0,
    "time_free": 2400.0,
    "time_tighten": 1800.0,
}

# Optional light push if fjsp2 finishes early
F9 = {
    "stem": "fjsp9",
    "ops": 17,
    "heur_ub": 335.0,
    "prior_obj": 320.0,
    "prior_lb": 275.0,
    "time_free": 1200.0,
    "time_tighten": 900.0,
}

WORKERS = 8
# Expected max wall for fjsp2 alone; leftover ≥ this → run fjsp9 light
F2_EXPECTED_MAX_S = F2["time_free"] + F2["time_tighten"]  # 4200
F9_EXTRA_BUDGET_S = 45 * 60  # 45 min gate from brief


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


def _write_outputs(results, stamp_partial, tz, lines, log, stamp=None, f9_ran=False):
    if stamp is None:
        stamp = datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S %Z")
        if stamp_partial:
            stamp = stamp + " (partial checkpoint)"
    payload = {
        "generated": stamp,
        "workers": WORKERS,
        "primary": "fjsp2",
        "optional_fjsp9": f9_ran,
        "results": results,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    stems = ", ".join(f"**{r['stem']}**" for r in results) or "**fjsp2**"
    md = [
        "# Exact CP-SAT — DeroussiNorre + Layout8 prove (v5 longer fjsp2)",
        "",
        f"- Generated: **{stamp}** (Asia/Shanghai)",
        "- Solver: OR-Tools CP-SAT (`solve_cpsat` from exact-bilge-v0); travel-aware decoder contract",
        f"- Primary budgets: free **{F2['time_free']:.0f}s** + tighten ≤best−1 **{F2['time_tighten']:.0f}s**; **workers={WORKERS}**",
        f"- Stems: {stems} (primary **fjsp2**; optional light **fjsp9** if early)",
        "- Prior: fjsp2 FEASIBLE **335**/LB**264**; fjsp9 FEASIBLE **320**/LB**275** (`results/fjsp-agv-exact-deroussi-v2.md`)",
        "- Heuristic UBs: fjsp2 **346**, fjsp9 **335** (`results/fjsp-agv-fjspt-expand-v0.md`)",
        "- Layout: Berterottiere Layout8 (9×9); **not** claiming equality to published Deroussi tables",
        "- Not Han official; self reimplementation",
        "- No J08/Mk01 meta thrash; no EasyChair submit; no PR merge",
        f"- Script: `scripts/fjsp_agv_exact_deroussi_prove_v5.py`; log: `{LOG.name}`",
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
    f2_opt = any(r["stem"] == "fjsp2" and r["status"] == "OPTIMAL" for r in results)

    md += ["", "## Honesty", ""]
    if new_opt:
        md.append(
            "- **NEW OPTIMAL**: "
            + ", ".join(f"{r['name']} Cmax={r['obj']:g}" for r in new_opt)
            + "."
        )
    else:
        md.append("- New Exact **OPTIMAL** certificates in v5: **none**.")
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
    if f2_opt:
        md.append(
            "- PDF rebuild: **yes candidate** (fjsp2 OPTIMAL → one-line Limitations Deroussi OPTIMALs list; keep ≤5p + refresh zips)."
        )
    else:
        md.append("- PDF rebuild: **no** (results-md / ledger / STATUS only; fjsp2 not OPTIMAL).")
    if f9_ran:
        md.append("- Optional fjsp9 light push: **ran** (fjsp2 finished early enough).")
    else:
        md.append("- Optional fjsp9 light push: **skipped** or not yet decided.")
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

    log(f"Deroussi Exact prove v5 start {stamp0}")
    log(
        f"workers={WORKERS} fjsp2 free={F2['time_free']:g}s "
        f"tighten={F2['time_tighten']:g}s; optional fjsp9 if early"
    )
    log("No published-table equality; no EasyChair/PR; no J08/Mk01 thrash; results-md only")
    log("PDF rebuild ONLY if fjsp2 OPTIMAL")

    results = []
    f9_ran = False

    row2 = run_stem(F2, log)
    results.append(row2)
    _write_outputs(results, stamp_partial=True, tz=tz, lines=lines, log=log, f9_ran=False)

    # Gate optional fjsp9: fjsp2 wall leftover vs expected max, and extra ≤45min
    leftover = F2_EXPECTED_MAX_S - row2["wall_s"]
    f9_needed = F9["time_free"] + F9["time_tighten"]  # 2100s ≈ 35min
    log(
        f"\n[gate] fjsp2 wall={row2['wall_s']:.1f}s expected_max={F2_EXPECTED_MAX_S:g}s "
        f"leftover={leftover:.1f}s; fjsp9 budget={f9_needed:g}s; gate_extra={F9_EXTRA_BUDGET_S:g}s"
    )
    if leftover >= min(f9_needed, F9_EXTRA_BUDGET_S) and f9_needed <= F9_EXTRA_BUDGET_S + 60:
        # Run if we finished early enough that fjsp9 light budgets fit in ≤45min extra
        # Prefer: leftover from fjsp2 OR just always allow if fjsp2 early (wall << expected)
        # Brief: "if fjsp2 finishes early with time left (<45 min extra)"
        if row2["wall_s"] + f9_needed <= F2_EXPECTED_MAX_S + F9_EXTRA_BUDGET_S:
            # More precisely: only if total extra beyond fjsp2 expected is <45min
            # i.e. if fjsp2 used full budget, don't add; if early, add up to 45min
            if leftover >= f9_needed * 0.5 or row2["wall_s"] < F2_EXPECTED_MAX_S - 600:
                log("[gate] running optional light fjsp9")
                row9 = run_stem(F9, log)
                results.append(row9)
                f9_ran = True
                _write_outputs(
                    results, stamp_partial=True, tz=tz, lines=lines, log=log, f9_ran=True
                )
            else:
                log("[gate] skip fjsp9 (leftover not comfortable for light budgets)")
        else:
            log("[gate] skip fjsp9 (would exceed 45min extra gate)")
    else:
        log("[gate] skip fjsp9 (fjsp2 used most of budget / leftover insufficient)")

    stamp = datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S %Z")
    payload_paths = _write_outputs(
        results, stamp_partial=False, tz=tz, lines=lines, log=log, stamp=stamp, f9_ran=f9_ran
    )
    new_opt = [r for r in results if r["status"] == "OPTIMAL"]
    log(f"\nDone {stamp}; new_OPTIMAL={len(new_opt)}; f9_ran={f9_ran}")
    log(f"Wrote {OUT_MD}")
    print(
        json.dumps(
            {
                "new_optimal": [
                    {"name": r["name"], "obj": r["obj"]} for r in new_opt
                ],
                "fjsp2_optimal": any(
                    r["stem"] == "fjsp2" and r["status"] == "OPTIMAL" for r in results
                ),
                "f9_ran": f9_ran,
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
