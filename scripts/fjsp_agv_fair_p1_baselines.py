#!/usr/bin/env python3
"""Same-decoder GA and conventional LNS baselines for official dyn_route TJ-LNS.

Dynamic AGV assignment only (no job-route operator). 110k evals, seeds {1-9,42}.
Writes to results/fair_p1_baselines/. Does not overwrite fair_p0, fair_p1, or fair_p1_screen.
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
from fjsp_agv.decoder import use_agv_mode
from fjsp_agv.fair_search import FairConfig, FairResult, run_fair
from fjsp_agv.instance import load_nsga_instance
from fjsp_agv.lns_v2 import LNS2Config, run_lns_v2

BILGE = ROOT / "data/instances/Bilge"
OUT = ROOT / "results" / "fair_p1_baselines"
CSV_PATH = OUT / "runs.csv"
SEEDS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 42]
JOBSETS = ["Jobset01", "Jobset02", "Jobset04", "Jobset05", "Jobset07", "Jobset08", "Jobset09"]
LAYOUTS = ["Layout1", "Layout2", "Layout3", "Layout4"]
METHODS = ["ga", "lns"]
BUDGET = 110000
FIELDS = [
    "jobset", "layout", "method", "seed", "budget", "best", "evals",
    "wall_s", "feasible", "n_errors", "error",
]


def tasks():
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
    if method == "ga":
        cfg = FairConfig(
            method="ga",
            seed=seed,
            max_evaluations=budget,
            pop_size=50,
            warm_evals=2000,
            audit_best=True,
            repair_mode="ga",
            use_transport_ruin=False,
            agv_mode="dynamic",
        )
        return run_fair(inst, cfg)
    if method == "lns":
        t0 = time.perf_counter()
        with use_agv_mode("dynamic"):
            res = run_lns_v2(
                inst,
                LNS2Config(
                    seed=seed,
                    max_evaluations=budget,
                    v1_budget=min(10000, budget),
                    ga_warmstart=True,
                    warm_pop=50,
                    warm_gen=80,
                ),
            )
        audit = check_schedule(inst, res.best, agv_mode="dynamic")
        return FairResult(
            best_cmax=float(res.best_cmax),
            best=res.best,
            evaluations=res.evaluations,
            seed=seed,
            wall_s=time.perf_counter() - t0,
            method="lns",
            repair_mode="lns_v2",
            history=list(res.history),
            feasible=audit.ok,
            audit_errors=audit.errors,
        )
    raise ValueError(method)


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
    workers = min(max(args.workers, 1), 2)
    OUT.mkdir(parents=True, exist_ok=True)
    done = load_done(CSV_PATH)
    pending = [t for t in tasks() if (t[0], t[1], t[2], t[3], args.budget) not in done]
    total = len(tasks())
    print(f"fair_p1_baselines budget={args.budget} workers={workers} pending={len(pending)}/{total}", flush=True)
    if not pending:
        print("nothing to run", flush=True)
        return
    t0 = time.perf_counter()
    n_done = total - len(pending)
    with ProcessPoolExecutor(max_workers=workers) as ex:
        futs = {
            ex.submit(_one, js, lay, method, seed, args.budget): (js, lay, method, seed)
            for js, lay, method, seed in pending
        }
        for fut in as_completed(futs):
            row = fut.result()
            append_row(CSV_PATH, row)
            n_done += 1
            print(
                f"[{n_done}/{total}] {row['jobset']}+{row['layout']} "
                f"{row['method']} seed={row['seed']}: {row['best']} "
                f"evals={row['evals']} wall={row['wall_s']}s ok={row['feasible']} {row['error']}",
                flush=True,
            )
    print(f"finished in {time.perf_counter()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
