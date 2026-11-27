#!/usr/bin/env python3
"""Mk01 ONE long joint AGV–machine CP-SAT (UB=heuristic 165.5). No meta thrash."""
from __future__ import annotations
import json, sys, time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))
from fjsp_agv.instance import load_nsga_instance
import importlib.util
spec = importlib.util.spec_from_file_location("close", ROOT / "scripts/fjsp_agv_close_exact_gaps_v0.py")
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)

HEUR = 165.5
# Prior constructive/relaxation LBs from results/fjsp-agv-mk01-lb.md ≈93
PRIOR_LB_NOTE = "prior relaxation LBs ≈93 (AGV loaded-travel/2; machine-load 70; job-path 59; machine+travel CP opt 59)"

def main():
    now = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    inst = load_nsga_instance(Path("data/instances/Brandimarte"), "Mk01", "Layout")
    log = ROOT / "results/_mk01_cpsat_long_v0.log"
    md = ROOT / "results/fjsp-agv-mk01-cpsat-long-v0.md"
    js = ROOT / "results/fjsp-agv-mk01-cpsat-long-v0.json"

    def w(msg):
        line = msg if msg.endswith("\n") else msg + "\n"
        with log.open("a", encoding="utf-8") as f:
            f.write(line)
        print(msg, flush=True)

    log.write_text(f"Mk01 long CP-SAT start {now}\n", encoding="utf-8")
    w(f"n_ops={inst.n_ops} n_jobs={inst.n_jobs} n_m={inst.n_machines} n_a={inst.n_agvs}")
    w(f"heuristic_best={HEUR}; {PRIOR_LB_NOTE}")
    w("Phase A: free minimize 3600s workers=8")
    t0 = time.perf_counter()
    r_free = mod.solve_cpsat_extract(inst, time_limit_s=3600.0, cmax_ub=None, workers=8)
    w(f"FREE status={r_free.get('status')} obj={r_free.get('obj')} lb={r_free.get('lb')} "
      f"optimal={r_free.get('optimal')} wall={r_free.get('wall_s')}")

    w("Phase B: UB=165.5 (match heuristic) 7200s workers=8 — prove ≤165.5 or improve LB")
    r_ub = mod.solve_cpsat_extract(inst, time_limit_s=7200.0, cmax_ub=165.5, workers=8)
    w(f"UB165.5 status={r_ub.get('status')} obj={r_ub.get('obj')} lb={r_ub.get('lb')} "
      f"infeasible={r_ub.get('infeasible')} optimal={r_ub.get('optimal')} wall={r_ub.get('wall_s')}")

    # Optional tighter if FEASIBLE below heur
    r_tight = None
    if r_ub.get("obj") is not None and r_ub["obj"] < HEUR - 1e-9 and not r_ub.get("infeasible"):
        w("Phase C: tighten UB=obj-eps 1800s")
        r_tight = mod.solve_cpsat_extract(inst, time_limit_s=1800.0, cmax_ub=r_ub["obj"] - 0.5, workers=8)
        w(f"TIGHT status={r_tight.get('status')} obj={r_tight.get('obj')} lb={r_tight.get('lb')} "
          f"infeasible={r_tight.get('infeasible')} wall={r_tight.get('wall_s')}")

    wall = time.perf_counter() - t0
    end = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    out = {
        "generated_start": now,
        "generated_end": end,
        "heuristic_best": HEUR,
        "prior_lb_note": PRIOR_LB_NOTE,
        "free": {k: r_free.get(k) for k in ("status", "obj", "lb", "optimal", "wall_s", "infeasible")},
        "ub_165_5": {k: r_ub.get(k) for k in ("status", "obj", "lb", "optimal", "wall_s", "infeasible")},
        "tight": None if r_tight is None else {k: r_tight.get(k) for k in ("status", "obj", "lb", "optimal", "wall_s", "infeasible")},
        "wall_total_s": round(wall, 2),
        "note": "Single long joint AGV–machine CP-SAT; no LNS thrash at 165.5.",
    }
    js.write_text(json.dumps(out, indent=2), encoding="utf-8")

    best_cp = r_free.get("obj")
    if r_ub.get("obj") is not None:
        best_cp = min(x for x in (best_cp, r_ub.get("obj")) if x is not None)
    best_lb = max(x for x in (r_free.get("lb"), r_ub.get("lb")) if x is not None) if (r_free.get("lb") is not None or r_ub.get("lb") is not None) else None
    md.write_text(
        f"""# Mk01 long joint AGV–machine CP-SAT

- Start: **{now}** · End: **{end}** (Asia/Shanghai)
- Script: `scripts/fjsp_agv_mk01_cpsat_long_v0.py`
- Log: `results/_mk01_cpsat_long_v0.log`
- Heuristic plateau: **{HEUR}** (do not thrash LNS)
- {PRIOR_LB_NOTE}

## Runs

| phase | limit | status | obj | LB | notes |
|---|---:|---|---:|---:|---|
| Free minimize | 3600s / 8 workers | {r_free.get('status')} | {r_free.get('obj')} | {r_free.get('lb')} | optimal={r_free.get('optimal')} |
| UB = 165.5 | 7200s / 8 workers | {r_ub.get('status')} | {r_ub.get('obj')} | {r_ub.get('lb')} | infeasible={r_ub.get('infeasible')} |

## Honest gap (camera-ready)

- Best CP feasible this run: **{best_cp}**
- Best CP LB this run: **{best_lb}**
- Heuristic remains **{HEUR}** if CP did not beat it
- Gap heuristic→LB still large under joint model; Mk01 is **not** near-optimal under available certificates

Total wall: **{wall:.1f}s**
""",
        encoding="utf-8",
    )
    w(f"DONE wall={wall:.1f}s wrote {md}")

if __name__ == "__main__":
    main()
