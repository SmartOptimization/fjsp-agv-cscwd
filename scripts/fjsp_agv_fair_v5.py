#!/usr/bin/env python3
"""v5 screens and mid-size runs. Never overwrites fair_v4*, fair_p0, or fair_p1*.

Suites:
  screen    -> results/fair_v5_screen/     EX subset × route-flag variants
  midsize   -> results/fair_v5_midsize/    FAST Brandimarte Mk × GA/LNS/V2/V4
  midsize_v5 -> results/fair_v5_midsize_v5/ FAST Mk × combo variant (if screened)
  official  -> results/fair_v5/            28 EX × 10 seeds of a named method
  walltime  -> results/fair_v5_walltime/   same-wall-time V2 vs TR-LNS (optional)

Protocol default: 110,000 decoder evaluations, seeds as configured, workers ≤ 2.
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
from fjsp_agv.fast_fjspt import load_fast_mk
from fjsp_agv.instance import load_nsga_instance
from fjsp_agv.job_route import get_route_stats, start_route_stats
from fjsp_agv.lns_v2 import LNS2Config, run_lns_v2
from fjsp_agv.lns_v3 import LNS3Config, run_lns_v3

BILGE = ROOT / "data/instances/Bilge"
SEEDS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 42]
JOBSETS = ["Jobset01", "Jobset02", "Jobset04", "Jobset05", "Jobset07", "Jobset08", "Jobset09"]
LAYOUTS = ["Layout1", "Layout2", "Layout3", "Layout4"]
BUDGET = 110000

# Cheap EX screen: all 7 Layout1 instances, 3 seeds.
SCREEN_JOBSETS = JOBSETS
SCREEN_LAYOUTS = ["Layout1"]
SCREEN_SEEDS = [1, 2, 42]

# Mid-size Brandimarte extensions (ops 55–150). Mk08–Mk10 (225–240 ops) are
# reserved for a documented follow-up if wall-time allows.
MID_INSTANCES = ["Mk01", "Mk02", "Mk04", "Mk05", "Mk07", "Mk03"]
MID_SEEDS = [1, 2, 3, 4, 5]
MID_N_AGVS = 2

FIELDS = [
    "jobset", "layout", "method", "seed", "budget", "best", "evals",
    "wall_s", "feasible", "n_errors", "error",
    "route_calls", "route_evals", "route_improve", "route_sum_impr",
    "route_multiop", "route_escape_verified", "route_escape_checked",
]

# Route-flag bundles. "tr_lns" is bit-compatible with official v4.
ROUTE_FLAGS = {
    "tr_lns": {},
    "tr_lns_dyn": {"use_job_route": False},
    "tr_lns_route_pos": {},
    "tr_lns_score": {"job_route_gen": "score_mix"},
    "tr_lns_bottleneck": {"job_route_select": "transport_bottleneck"},
    "tr_lns_adapt": {"job_route_trigger": "stagnation"},
    "tr_lns_partial": {"job_route_gen": "score_mix", "job_route_partial": 3},
    "tr_lns_combo": {
        "job_route_gen": "score_mix",
        "job_route_select": "transport_bottleneck",
        "job_route_trigger": "stagnation",
    },
}


def _agv_mode(method: str) -> str:
    return "position" if method == "tr_lns_route_pos" else "dynamic"


def _route_kwargs(method: str) -> dict:
    flags = dict(ROUTE_FLAGS.get(method, {}))
    use = flags.pop("use_job_route", method not in ("ga", "lns", "tr_lns_dyn"))
    return {"use_job_route": use, "job_route_prob": 0.30, **flags}


def _run(inst, method: str, seed: int, budget: int) -> FairResult:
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
        )
        res = run_fair(inst, cfg)
        wall = res.wall_s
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
                **_route_kwargs(method),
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


def _load_inst(jobset: str, layout: str):
    if layout.startswith("FAST"):
        return load_fast_mk(jobset, n_agvs=MID_N_AGVS)
    return load_nsga_instance(BILGE, jobset, layout)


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
    inst = _load_inst(jobset, layout)
    try:
        r = _run(inst, method, seed, budget)
        st = get_route_stats()
        d = st.as_dict() if st is not None else {}
        return {
            "jobset": jobset, "layout": layout, "method": method, "seed": seed,
            "budget": budget, "best": r.best_cmax, "evals": r.evaluations,
            "wall_s": round(r.wall_s, 4), "feasible": int(r.feasible),
            "n_errors": len(r.audit_errors), "error": "",
            "route_calls": d.get("n_calls", ""),
            "route_evals": d.get("n_evals", ""),
            "route_improve": d.get("n_strict_improve", ""),
            "route_sum_impr": d.get("sum_improve", ""),
            "route_multiop": d.get("n_multiop_improve", ""),
            "route_escape_verified": d.get("n_escape_verified", ""),
            "route_escape_checked": d.get("n_escape_checked", ""),
        }
    except Exception as exc:  # noqa: BLE001
        return {
            "jobset": jobset, "layout": layout, "method": method, "seed": seed,
            "budget": budget, "best": "", "evals": 0, "wall_s": 0.0,
            "feasible": 0, "n_errors": 1, "error": f"{type(exc).__name__}: {exc}",
            "route_calls": "", "route_evals": "", "route_improve": "",
            "route_sum_impr": "", "route_multiop": "",
            "route_escape_verified": "", "route_escape_checked": "",
        }


def _tasks(suite: str, methods: list[str], seeds: list[int] | None = None):
    if suite in ("midsize", "midsize_v5"):
        return [
            (name, "FAST", method, seed)
            for name in MID_INSTANCES
            for method in methods
            for seed in (seeds or MID_SEEDS)
        ]
    if suite == "screen":
        return [
            (js, lay, method, seed)
            for js in SCREEN_JOBSETS
            for lay in SCREEN_LAYOUTS
            for method in methods
            for seed in (seeds or SCREEN_SEEDS)
        ]
    # official / walltime: full 28 EX
    return [
        (js, lay, method, seed)
        for js in JOBSETS
        for lay in LAYOUTS
        for method in methods
        for seed in (seeds or SEEDS)
    ]


SUITES = {
    "screen": {
        "out": ROOT / "results" / "fair_v5_screen",
        "methods": ["tr_lns", "tr_lns_bottleneck", "tr_lns_adapt", "tr_lns_combo"],
    },
    "midsize": {
        "out": ROOT / "results" / "fair_v5_midsize",
        "methods": ["ga", "lns", "tr_lns_dyn", "tr_lns"],
    },
    "midsize_v5": {
        "out": ROOT / "results" / "fair_v5_midsize_v5",
        "methods": ["tr_lns_combo", "tr_lns_score"],
    },
    "official": {
        "out": ROOT / "results" / "fair_v5",
        "methods": ["tr_lns_combo"],
    },
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--suite", required=True, choices=sorted(SUITES) + ["probe"])
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--budget", type=int, default=BUDGET)
    ap.add_argument("--methods", default="", help="comma-separated method override")
    ap.add_argument("--instances", default="", help="comma-separated Mk or Jobset override")
    ap.add_argument("--seeds", default="", help="comma-separated seed override")
    ap.add_argument("--out", default="", help="output directory override")
    args = ap.parse_args()

    if args.suite == "probe":
        name = (args.instances or "Mk01").split(",")[0]
        method = (args.methods or "tr_lns").split(",")[0]
        seed = int((args.seeds or "42").split(",")[0])
        inst = load_fast_mk(name, n_agvs=MID_N_AGVS)
        print(
            f"probe {name} method={method} seed={seed} budget={args.budget} "
            f"N={inst.n_ops} M={inst.n_machines} a={inst.n_agvs}",
            flush=True,
        )
        t0 = time.perf_counter()
        row = _one(name, "FAST", method, seed, args.budget)
        print(json.dumps(row, default=str), flush=True)
        print(f"elapsed={time.perf_counter()-t0:.2f}s", flush=True)
        return 1 if row["error"] else 0

    spec = SUITES[args.suite]
    out = Path(args.out) if args.out else spec["out"]
    methods = [m.strip() for m in args.methods.split(",") if m.strip()] or spec["methods"]
    seeds = [int(s) for s in args.seeds.split(",") if s.strip()] or None
    if args.instances and args.suite.startswith("mid"):
        global MID_INSTANCES
        MID_INSTANCES = [x.strip() for x in args.instances.split(",") if x.strip()]
    all_tasks = _tasks(args.suite, methods, seeds)
    csv_path = out / "runs.csv"
    done = load_done(csv_path)
    pending = [t for t in all_tasks if (t[0], t[1], t[2], t[3], args.budget) not in done]
    out.mkdir(parents=True, exist_ok=True)
    logp = out / "run.log"
    msg = (
        f"fair_v5 suite={args.suite} budget={args.budget} total={len(all_tasks)} "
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
                print(
                    f"ok {row['jobset']} {row['layout']} {row['method']} seed={row['seed']} "
                    f"best={row['best']} wall={row['wall_s']}s",
                    flush=True,
                )
            if (ok + err) % 10 == 0:
                print(f"progress {ok+err}/{len(pending)} ok={ok} err={err}", flush=True)
    elapsed = time.perf_counter() - t0
    fin = f"finished suite={args.suite} ok={ok} err={err} elapsed={elapsed:.1f}s"
    print(fin, flush=True)
    with logp.open("a", encoding="utf-8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M:%S CST ") + fin + "\n")
    return 1 if err else 0


if __name__ == "__main__":
    raise SystemExit(main())
