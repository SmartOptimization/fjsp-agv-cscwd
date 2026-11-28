#!/usr/bin/env python3
"""v4 same-budget runs after the dynamic-decoder consistency fixes.

Does not overwrite results/fair_p0, fair_p1, fair_p1_screen, or fair_p1_baselines.

Suites:
  proposed   -> results/fair_v4/           methods: tr_lns_dyn (V2), tr_lns (V4)
  ablation_v3 -> results/fair_p1_ablation/ method:  tr_lns_route_pos (V3)
  baselines  -> results/fair_v4_baselines/ methods: ga, lns  (dynamic decoder, no job-route)

Protocol: 110,000 evaluations, seeds {1-9, 42}, workers default 2.
Reported 'best' is always re-decoded with the method's decoder.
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
from fjsp_agv.decoder import decode, use_agv_mode
from fjsp_agv.fair_search import FairConfig, FairResult, run_fair
from fjsp_agv.instance import load_nsga_instance
from fjsp_agv.lns_v2 import LNS2Config, run_lns_v2
from fjsp_agv.lns_v3 import LNS3Config, run_lns_v3

BILGE = ROOT / "data/instances/Bilge"
SEEDS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 42]
JOBSETS = ["Jobset01", "Jobset02", "Jobset04", "Jobset05", "Jobset07", "Jobset08", "Jobset09"]
LAYOUTS = ["Layout1", "Layout2", "Layout3", "Layout4"]
BUDGET = 110000
FIELDS = [
    "jobset", "layout", "method", "seed", "budget", "best", "evals",
    "wall_s", "feasible", "n_errors", "error",
]

SUITES = {
    "proposed": {
        "out": ROOT / "results" / "fair_v4",
        "methods": ["tr_lns_dyn", "tr_lns"],
    },
    "ablation_v3": {
        "out": ROOT / "results" / "fair_p1_ablation",
        "methods": ["tr_lns_route_pos"],
    },
    "baselines": {
        "out": ROOT / "results" / "fair_v4_baselines",
        "methods": ["ga", "lns"],
    },
}


def _agv_mode(method: str) -> str:
    return "position" if method == "tr_lns_route_pos" else "dynamic"


def _run(inst, method: str, seed: int, budget: int):
    mode = _agv_mode(method)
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
        )
        res = run_fair(inst, cfg)
        wall = res.wall_s
        best_chrom = res.best
        evals = res.evaluations
        history = list(res.history)
        tag = "ga"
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
                ),
            )
        wall = time.perf_counter() - t0
        best_chrom, evals, history, tag = raw.best, raw.evaluations, list(raw.history), "lns_v2"
    else:
        kw = {
            "agv_mode": mode,
            "use_job_route": method in ("tr_lns", "tr_lns_route_pos"),
            "job_route_prob": 0.30,
        }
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
                **kw,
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
        wall_s=wall if method != "ga" else (time.perf_counter() - t0),
        method=method,
        repair_mode=tag,
        history=history,
        feasible=audit.ok,
        audit_errors=audit.errors,
    )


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


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--suite", required=True, choices=sorted(SUITES))
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--budget", type=int, default=BUDGET)
    args = ap.parse_args()
    spec = SUITES[args.suite]
    out = spec["out"]
    csv_path = out / "runs.csv"
    methods = spec["methods"]
    all_tasks = [
        (js, lay, method, seed)
        for js in JOBSETS
        for lay in LAYOUTS
        for method in methods
        for seed in SEEDS
    ]
    done = load_done(csv_path)
    pending = [t for t in all_tasks if (t[0], t[1], t[2], t[3], args.budget) not in done]
    out.mkdir(parents=True, exist_ok=True)
    logp = out / "run.log"
    msg = (
        f"fair_v4 suite={args.suite} budget={args.budget} total={len(all_tasks)} "
        f"done={len(all_tasks)-len(pending)} pending={len(pending)} workers={args.workers} out={out}"
    )
    print(msg, flush=True)
    with logp.open("a", encoding="utf-8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M:%S CST ") + msg + "\n")
    if not pending:
        return 0
    t0 = time.perf_counter()
    ok = err = 0
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = {
            ex.submit(_one, js, lay, method, seed, args.budget): (js, lay, method, seed)
            for js, lay, method, seed in pending
        }
        for fut in as_completed(futs):
            row = fut.result()
            append_row(csv_path, row)
            if row["error"]:
                err += 1
                print("ERROR", row["jobset"], row["layout"], row["method"], row["seed"], row["error"], flush=True)
            else:
                ok += 1
            if (ok + err) % 20 == 0:
                print(f"progress {ok+err}/{len(pending)} ok={ok} err={err}", flush=True)
    elapsed = time.perf_counter() - t0
    fin = f"finished suite={args.suite} ok={ok} err={err} elapsed={elapsed:.1f}s"
    print(fin, flush=True)
    with logp.open("a", encoding="utf-8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M:%S CST ") + fin + "\n")
    return 1 if err else 0


if __name__ == "__main__":
    raise SystemExit(main())
