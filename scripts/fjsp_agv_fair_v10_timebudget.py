#!/usr/bin/env python3
"""v10 unified time-budget trajectories (10/30/60 s cuts from one 60 s run).

Does NOT overwrite results/fair_v7* or any earlier official CSVs.

Stop rule (same for GA, Conventional LNS, V2, TR-LNS):
  wall-clock horizon 60 s (default), plus a safety evaluation cap that must not
  bind before the wall cut. The official 110k study and the short same-wall-time
  study (T=7.532256 s, cap 300,000) are kept as short-budget results and are
  not this experiment.

One longer trajectory is recorded per (method, instance, seed) with timestamps
on every incumbent improvement (via the opt-in decoder hook). Cuts at 10/30/60 s
and Time-to-Target are derived after the run; missed targets are censored.
"""
from __future__ import annotations

import argparse
import csv
import fcntl
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))

from fjsp_agv.checker import check_schedule
from fjsp_agv.decoder import decode, use_agv_mode
from fjsp_agv.fair_search import FairConfig, FairResult, run_fair
from fjsp_agv.instance import load_nsga_instance
from fjsp_agv.job_route import get_route_stats, start_route_stats
from fjsp_agv.lns_v2 import LNS2Config, run_lns_v2
from fjsp_agv.lns_v3 import LNS3Config, run_lns_v3
from fjsp_agv.traj import record_traj

BILGE = ROOT / "data/instances/Bilge"
SEEDS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 42]
JOBSETS = ["Jobset01", "Jobset02", "Jobset04", "Jobset05", "Jobset07", "Jobset08", "Jobset09"]
LAYOUTS = ["Layout1", "Layout2", "Layout3", "Layout4"]
METHODS = ["ga", "lns", "tr_lns_dyn", "tr_lns"]
# Safety cap only. At official rates (~9–15k evals/s) a 60 s run uses < 1e6 evals.
# 300,000 would bind well before 60 s and is intentionally NOT used here.
SAFETY_CAP = 10_000_000
WALL_S = 60.0

FIELDS = [
    "jobset", "layout", "method", "seed", "wall_limit_s", "eval_cap",
    "best", "evals", "wall_s", "n_obs", "n_incumbent", "hit_cap",
    "feasible", "n_errors", "error", "traj_file",
]


def _agv_mode(method: str) -> str:
    return "dynamic"


def _run(inst, method: str, seed: int, budget: int, max_wall_s: float) -> FairResult:
    mode = _agv_mode(method)
    start_route_stats()
    t0 = time.perf_counter()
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
            max_wall_s=max_wall_s,
        )
        res = run_fair(inst, cfg)
        wall = time.perf_counter() - t0
        best_chrom, evals, history, tag = res.best, res.evaluations, list(res.history), "ga"
    elif method == "lns":
        with use_agv_mode("dynamic"):
            raw = run_lns_v2(
                inst,
                LNS2Config(
                    seed=seed,
                    max_evaluations=budget,
                    v1_budget=min(10000, budget),
                    ga_warmstart=True,
                    warm_pop=50,
                    warm_gen=80,
                    max_wall_s=max_wall_s,
                ),
            )
        wall = time.perf_counter() - t0
        best_chrom, evals, history, tag = raw.best, raw.evaluations, list(raw.history), "lns_v2"
    else:
        raw = run_lns_v3(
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
                agv_mode=mode,
                max_wall_s=max_wall_s,
                use_job_route=(method == "tr_lns"),
                job_route_prob=0.30,
            ),
        )
        wall = time.perf_counter() - t0
        best_chrom, evals, history, tag = raw.best, raw.evaluations, list(raw.history), "joint"
    true_c = float(decode(inst, best_chrom, validate=False, agv_mode=mode).cmax)
    audit = check_schedule(inst, best_chrom, agv_mode=mode)
    return FairResult(
        best_cmax=true_c,
        best=best_chrom,
        evaluations=evals,
        seed=seed,
        wall_s=wall,
        method=method,
        repair_mode=tag,
        history=history,
        feasible=audit.ok,
        audit_errors=audit.errors,
    )


def _one(jobset: str, layout: str, method: str, seed: int, budget: int, max_wall_s: float, traj_dir: str) -> dict:
    inst = load_nsga_instance(BILGE, jobset, layout)
    traj_name = f"{method}__{jobset}__{layout}__seed{seed}.jsonl"
    traj_path = Path(traj_dir) / traj_name
    err = ""
    try:
        with record_traj(traj_path) as tr:
            r = _run(inst, method, seed, budget, max_wall_s)
            tr.finalize(cmax=r.best_cmax, evals_official=r.evaluations)
        n_inc = sum(1 for e in tr.events if not e.get("final"))
        row = {
            "jobset": jobset, "layout": layout, "method": method, "seed": seed,
            "wall_limit_s": max_wall_s, "eval_cap": budget,
            "best": r.best_cmax, "evals": r.evaluations, "wall_s": round(r.wall_s, 4),
            "n_obs": tr.n_obs, "n_incumbent": n_inc,
            "hit_cap": int(r.evaluations >= budget),
            "feasible": int(r.feasible),
            "n_errors": len(r.audit_errors), "error": "",
            "traj_file": traj_name,
        }
        return row
    except Exception as exc:  # noqa: BLE001 — worker must record the failure
        err = f"{type(exc).__name__}: {exc}"
        return {
            "jobset": jobset, "layout": layout, "method": method, "seed": seed,
            "wall_limit_s": max_wall_s, "eval_cap": budget,
            "best": "", "evals": 0, "wall_s": 0.0,
            "n_obs": 0, "n_incumbent": 0, "hit_cap": 0,
            "feasible": 0, "n_errors": 0, "error": err,
            "traj_file": traj_name,
        }


def load_done(path: Path) -> set[tuple]:
    done = set()
    if not path.exists():
        return done
    with path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            try:
                if row.get("error"):
                    continue  # retry failures
                done.add((
                    row["jobset"], row["layout"], row["method"],
                    int(row["seed"]), float(row["wall_limit_s"]), int(row["eval_cap"]),
                ))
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


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--budget", type=int, default=SAFETY_CAP)
    ap.add_argument("--wall-s", type=float, default=WALL_S)
    ap.add_argument("--methods", default="", help="comma-separated method override")
    ap.add_argument("--seeds", default="", help="comma-separated seed override")
    ap.add_argument("--jobsets", default="", help="comma-separated Jobset override")
    ap.add_argument("--layouts", default="", help="comma-separated Layout override")
    ap.add_argument("--out", default=str(ROOT / "results" / "fair_v10_timebudget"))
    args = ap.parse_args()
    if args.workers > 2:
        raise SystemExit("workers must be <= 2 on this box")

    methods = [m.strip() for m in args.methods.split(",") if m.strip()] or list(METHODS)
    seeds = [int(s) for s in args.seeds.split(",") if s.strip()] or list(SEEDS)
    jobsets = [s.strip() for s in args.jobsets.split(",") if s.strip()] or list(JOBSETS)
    layouts = [s.strip() for s in args.layouts.split(",") if s.strip()] or list(LAYOUTS)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    csv_path = out / "runs.csv"
    traj_dir = out / "trajectories"
    traj_dir.mkdir(parents=True, exist_ok=True)

    all_tasks = [
        (js, lay, method, seed)
        for js in jobsets
        for lay in layouts
        for method in methods
        for seed in seeds
    ]
    done = load_done(csv_path)
    pending = [
        t for t in all_tasks
        if (t[0], t[1], t[2], t[3], float(args.wall_s), int(args.budget)) not in done
    ]
    est_h = len(pending) * args.wall_s / max(args.workers, 1) / 3600.0
    print(
        f"v10 timebudget wall={args.wall_s}s cap={args.budget} "
        f"methods={methods} n={len(all_tasks)} done={len(all_tasks)-len(pending)} "
        f"pending={len(pending)} workers={args.workers} est_h={est_h:.2f} out={out}",
        flush=True,
    )
    if not pending:
        return

    n_fin = 0
    t_run = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = {
            ex.submit(_one, js, lay, method, seed, args.budget, args.wall_s, str(traj_dir)): (js, lay, method, seed)
            for js, lay, method, seed in pending
        }
        for fut in as_completed(futs):
            js, lay, method, seed = futs[fut]
            try:
                row = fut.result()
            except Exception as exc:  # noqa: BLE001
                row = {
                    "jobset": js, "layout": lay, "method": method, "seed": seed,
                    "wall_limit_s": args.wall_s, "eval_cap": args.budget,
                    "best": "", "evals": 0, "wall_s": 0.0,
                    "n_obs": 0, "n_incumbent": 0, "hit_cap": 0,
                    "feasible": 0, "n_errors": 0, "error": f"{type(exc).__name__}: {exc}",
                    "traj_file": "",
                }
            append_row(csv_path, row)
            n_fin += 1
            elapsed = time.perf_counter() - t_run
            print(
                f"[{n_fin}/{len(pending)} +{elapsed:.0f}s] {js} {lay} {method} seed={seed} "
                f"best={row.get('best')} wall={row.get('wall_s')}s evals={row.get('evals')} "
                f"hit_cap={row.get('hit_cap')} err={row.get('error') or '-'}",
                flush=True,
            )


if __name__ == "__main__":
    main()
