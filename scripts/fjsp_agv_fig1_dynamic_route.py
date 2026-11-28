#!/usr/bin/env python3
"""Search a Type-B job-route example under the official dynamic decoder.

Goal: an incumbent whose every single-operation machine neighbour is
strictly worse or equal, while a job-level multi-operation machine-route
change strictly improves makespan. All values are re-derived with
agv_mode='dynamic'. AGV genes are ignored.
"""
from __future__ import annotations

import json
import random
import sys
import time
from itertools import product
from pathlib import Path

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))

from fjsp_agv.decoder import Chromosome, decode, use_agv_mode
from fjsp_agv.ga_v0 import random_chromosome
from fjsp_agv.instance import load_nsga_instance
from fjsp_agv.lns_v3 import LNS3Config, run_lns_v3

BILGE = ROOT / "data/instances/Bilge"
OUT = ROOT / "results/literature"
JOBSETS = ["Jobset01", "Jobset02", "Jobset04", "Jobset05", "Jobset07", "Jobset08", "Jobset09"]
LAYOUTS = ["Layout1", "Layout2", "Layout3", "Layout4"]


def cmax(inst, chrom) -> float:
    return decode(inst, chrom, validate=False, agv_mode="dynamic").cmax


def single_op_neighbours(inst, chrom, incumbent: float):
    """All one-operation machine changes. Returns (n_tried, n_better, n_equal, n_worse, best_delta, examples)."""
    n_better = n_equal = n_worse = 0
    examples = []
    best_alt = None
    mach = list(chrom.machine_assign)
    for g, op in enumerate(inst.operations):
        cur = mach[g]
        for m in op.machines():
            if m == cur:
                continue
            trial_m = mach[:]
            trial_m[g] = m
            trial = Chromosome(chrom.op_sequence, tuple(trial_m), chrom.agv_assign)
            sc = cmax(inst, trial)
            delta = sc - incumbent
            rec = {
                "g": g,
                "job_id": op.job_id,
                "op_index": op.op_index,
                "from_m": cur,
                "to_m": m,
                "cmax": sc,
                "delta": delta,
            }
            if sc + 1e-12 < incumbent:
                n_better += 1
                examples.append(rec)
            elif abs(sc - incumbent) <= 1e-12:
                n_equal += 1
            else:
                n_worse += 1
            if best_alt is None or sc < best_alt[0]:
                best_alt = (sc, rec)
    n_tried = n_better + n_equal + n_worse
    return n_tried, n_better, n_equal, n_worse, best_alt, examples


def job_routes(inst, chrom, incumbent: float, job_id: int, max_routes: int = 256):
    ops = inst.jobs[job_id - 1].operations
    if len(ops) < 2:
        return []
    routes = list(product(*[tuple(op.machines()) for op in ops]))
    current = tuple(chrom.machine_assign[op.global_index] for op in ops)
    # drop the incumbent route and single-op changes (Hamming distance 1)
    interesting = []
    for route in routes:
        if route == current:
            continue
        ndiff = sum(a != b for a, b in zip(route, current))
        if ndiff < 2:
            continue
        interesting.append((ndiff, route))
    if len(interesting) > max_routes:
        rng = random.Random(0)
        rng.shuffle(interesting)
        interesting = interesting[:max_routes]
    hits = []
    for ndiff, route in interesting:
        mach = list(chrom.machine_assign)
        for op, mid in zip(ops, route):
            mach[op.global_index] = mid
        trial = Chromosome(chrom.op_sequence, tuple(mach), chrom.agv_assign)
        sc = cmax(inst, trial)
        if sc + 1e-12 < incumbent:
            hits.append({
                "job_id": job_id,
                "from_route": list(current),
                "to_route": list(route),
                "hamming": ndiff,
                "cmax": sc,
                "delta": sc - incumbent,
            })
    hits.sort(key=lambda x: x["cmax"])
    return hits


def incumbents(inst, seeds, short_budget=4000):
    out = []
    for seed in seeds:
        c = random_chromosome(inst, random.Random(seed))
        out.append(("random", seed, c, cmax(inst, c)))
        res = run_lns_v3(
            inst,
            LNS3Config(
                seed=seed,
                max_evaluations=short_budget,
                v2_budget=min(2000, short_budget),
                v1_budget=min(800, short_budget),
                ga_warmstart=True,
                warm_pop=20,
                warm_gen=20,
                repair_mode="joint",
                agv_mode="dynamic",
                use_job_route=False,
                pool_size=5,
                n_extra_random=2,
            ),
        )
        out.append(("short_lns", seed, res.best, cmax(inst, res.best)))
    return out


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    found = []
    log = []
    # Prefer smaller instances first; cap wall time.
    deadline = t0 + 280
    with use_agv_mode("dynamic"):
        for js in JOBSETS:
            for lay in LAYOUTS:
                if time.time() > deadline:
                    break
                inst = load_nsga_instance(BILGE, js, lay)
                cands = incumbents(inst, seeds=(1, 2, 42), short_budget=3000)
                for src, seed, chrom, inc in cands:
                    if time.time() > deadline:
                        break
                    n_tried, n_better, n_eq, n_worse, best_alt, _ = single_op_neighbours(inst, chrom, inc)
                    rec = {
                        "jobset": js,
                        "layout": lay,
                        "source": src,
                        "seed": seed,
                        "incumbent": inc,
                        "n_single": n_tried,
                        "n_better": n_better,
                        "n_equal": n_eq,
                        "n_worse": n_worse,
                    }
                    if n_better > 0:
                        log.append(rec)
                        continue
                    # no improving single-op machine move
                    job_hits = []
                    for job in range(1, inst.n_jobs + 1):
                        hits = job_routes(inst, chrom, inc, job)
                        job_hits.extend(hits)
                    job_hits.sort(key=lambda x: x["cmax"])
                    rec["n_job_route_improving"] = len(job_hits)
                    if job_hits:
                        rec["best_route"] = job_hits[0]
                        rec["seq"] = list(chrom.op_sequence)
                        rec["machines"] = list(chrom.machine_assign)
                        rec["single_best_alt"] = best_alt[1] if best_alt else None
                        found.append(rec)
                        print(
                            f"FOUND {js}+{lay} {src} seed={seed} "
                            f"{inc} -> {job_hits[0]['cmax']} "
                            f"job {job_hits[0]['job_id']} "
                            f"{job_hits[0]['from_route']} -> {job_hits[0]['to_route']} "
                            f"single better=0 equal={n_eq} worse={n_worse}",
                            flush=True,
                        )
                    log.append({k: rec[k] for k in rec if k not in ("seq", "machines")})
            if time.time() > deadline:
                break

    # Prefer a witness with all single neighbours strictly worse (n_equal==0)
    # else allow equal-cost singles, but never improving singles.
    def rank(r):
        br = r["best_route"]
        return (r.get("n_equal", 99), br["cmax"] - r["incumbent"], -br["hamming"])

    found_sorted = sorted(found, key=rank)
    witness = found_sorted[0] if found_sorted else None
    payload = {
        "stamp": time.strftime("%Y-%m-%d %H:%M:%S CST"),
        "decoder": "dynamic earliest-delivery, ties = smaller AGV id",
        "n_logged": len(log),
        "n_found": len(found),
        "elapsed_s": round(time.time() - t0, 2),
        "witness": witness,
        "all_found": found_sorted[:10],
    }
    outp = OUT / "fig1-dynamic-route.json"
    outp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps({k: payload[k] for k in ("n_logged", "n_found", "elapsed_s")}, indent=2))
    if witness:
        print("WITNESS", witness["jobset"], witness["layout"], witness["incumbent"], "->", witness["best_route"])
    else:
        print("NO WITNESS FOUND")
    return 0 if witness else 2


if __name__ == "__main__":
    raise SystemExit(main())
