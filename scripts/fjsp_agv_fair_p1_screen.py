#!/usr/bin/env python3
"""P1 algorithm-variant screen on official LNS v3, budget 110k, 3 seeds.

Methods (defaults of tj_lns / LNS v3 are already in results/fair_p0; not rerun):
  tj_lns_dyn        official v3 + dynamic (Jia-style) AGV assignment
  tj_lns_route      official v3 + job-level machine-route neighborhood
  tj_lns_dyn_route  both
  tj_lns_op         fair_search joint LNS with operation-bound AGV genes
                    (encoding probe; not the v3 shell)
"""
from __future__ import annotations

import argparse
import csv
import fcntl
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))

from fjsp_agv.checker import check_schedule
from fjsp_agv.fair_search import FairResult, config_for, run_fair
from fjsp_agv.instance import load_nsga_instance
from fjsp_agv.lns_v3 import LNS3Config, run_lns_v3

BILGE = ROOT / "data/instances/Bilge"
OUT = ROOT / "results" / "fair_p1_screen"
CSV_PATH = OUT / "runs.csv"
SEEDS = [1, 2, 42]
JOBSETS = ["Jobset01", "Jobset02", "Jobset04", "Jobset05", "Jobset07", "Jobset08", "Jobset09"]
LAYOUTS = ["Layout1", "Layout2", "Layout3", "Layout4"]
METHODS = ["tj_lns_dyn", "tj_lns_route", "tj_lns_dyn_route", "tj_lns_op"]
BUDGET = 110000

FIELDS = [
    "jobset", "layout", "method", "seed", "budget", "best", "evals",
    "wall_s", "feasible", "n_errors", "error",
]


def tasks() -> list[tuple[str, str, str, int]]:
    out = []
    for js in JOBSETS:
        for lay in LAYOUTS:
            for method in METHODS:
                for seed in SEEDS:
                    out.append((js, lay, method, seed))
    return out


def load_done(path: Path) -> set[tuple[str, str, str, int, int]]:
    done = set()
    if not path.exists():
        return done
    with path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            try:
                done.add((row["jobset"], row["layout"], row["method"], int(row["seed"]), int(row["budget"])))
            except (KeyError, ValueError):
                continue
    return done


def append_row(path: Path, row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as f:
        fcntl.flock(f.fileno(), fcntl.LOCK_EX)
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow({k: row.get(k, "") for k in FIELDS})
        f.flush()


def _run(inst, method: str, seed: int, budget: int):
    if method == "tj_lns_op":
        return run_fair(inst, config_for("tj_lns_op", seed, budget))
    kw = {}
    if "dyn" in method:
        kw["agv_mode"] = "dynamic"
    if "route" in method:
        kw["use_job_route"] = True
        kw["job_route_prob"] = 0.30
    t0 = time.perf_counter()
    res = run_lns_v3(
        inst,
        LNS3Config(
            seed=seed,
            max_evaluations=budget,
            v2_budget=min(40000, budget),
            v1_budget=min(10000, budget),
            ga_warmstart=True,
            warm_pop=50,
            warm_gen=80,
            repair_mode="joint",
            **kw,
        ),
    )
    audit = check_schedule(inst, res.best, agv_mode=kw.get("agv_mode", "position"))
    return FairResult(
        best_cmax=float(res.best_cmax),
        best=res.best,
        evaluations=res.evaluations,
        seed=seed,
        wall_s=time.perf_counter() - t0,
        method=method,
        repair_mode="joint",
        history=list(res.history),
        feasible=audit.ok,
        audit_errors=audit.errors,
    )


def _one(jobset: str, layout: str, method: str, seed: int, budget: int) -> dict:
    inst = load_nsga_instance(BILGE, jobset, layout)
    try:
        r = _run(inst, method, seed, budget)
        return {
            "jobset": jobset, "layout": layout, "method": method, "seed": seed,
            "budget": budget, "best": r.best_cmax, "evals": r.evaluations,
            "wall_s": round(r.wall_s, 4), "feasible": int(r.feasible),
            "n_errors": len(r.audit_errors), "error": "",
        }
    except Exception as exc:  # noqa: BLE001
        return {
            "jobset": jobset, "layout": layout, "method": method, "seed": seed,
            "budget": budget, "best": "", "evals": 0, "wall_s": 0.0,
            "feasible": 0, "n_errors": 1, "error": f"{type(exc).__name__}: {exc}",
        }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--budget", type=int, default=BUDGET)
    args = ap.parse_args()
    all_tasks = tasks()
    done = load_done(CSV_PATH)
    pending = [t for t in all_tasks if (t[0], t[1], t[2], t[3], args.budget) not in done]
    print(
        f"p1-screen budget={args.budget} total={len(all_tasks)} "
        f"done={len(all_tasks)-len(pending)} pending={len(pending)} workers={args.workers}",
        flush=True,
    )
    if not pending:
        return
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=max(1, args.workers)) as ex:
        futs = {
            ex.submit(_one, js, lay, method, seed, args.budget): (js, lay, method, seed)
            for js, lay, method, seed in pending
        }
        for i, fut in enumerate(as_completed(futs), 1):
            row = fut.result()
            append_row(CSV_PATH, row)
            print(
                f"[{i}/{len(pending)}] {row['jobset']}+{row['layout']} "
                f"{row['method']} seed={row['seed']}: {row['best']} "
                f"evals={row['evals']} wall={row['wall_s']}s ok={row['feasible']} "
                f"{row['error']}",
                flush=True,
            )
    print(f"finished in {time.perf_counter()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
