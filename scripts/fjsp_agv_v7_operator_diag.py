#!/usr/bin/env python3
"""Diagnostic: are search incumbents local optima w.r.t. single-operation
machine reassignment, and does job-level route reconstruction escape them?

Uses official incumbent snapshots (or a short standalone search). All extra
decodes are diagnostic only and must never be folded into official tables.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import defaultdict
from itertools import product
from pathlib import Path

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))

from fjsp_agv.decoder import Chromosome, decode, use_agv_mode
from fjsp_agv.instance import load_nsga_instance
from fjsp_agv.job_route import select_job  # unused; we test the chosen job and critical jobs

BILGE = ROOT / "data/instances/Bilge"


def load_inst(js, lay):
    return load_nsga_instance(BILGE, js, lay)


def is_single_op_local_opt(inst, chrom, cmax, agv_mode="dynamic"):
    """Enumerate every single-operation machine reassignment of the whole chromosome."""
    n = inst.n_ops
    mach = list(chrom.machine_assign)
    n_neigh = 0
    n_better = 0
    best_impr = 0.0
    for g in range(n):
        cur = mach[g]
        for mid in inst.operations[g].machines():
            if mid == cur:
                continue
            n_neigh += 1
            trial = mach[:]
            trial[g] = mid
            cand = Chromosome(chrom.op_sequence, tuple(trial), chrom.agv_assign)
            sc = decode(inst, cand, validate=False, agv_mode=agv_mode).cmax
            if sc + 1e-12 < cmax:
                n_better += 1
                best_impr = max(best_impr, cmax - sc)
    return {
        "n_neighbors": n_neigh,
        "n_better": n_better,
        "is_local_opt": n_better == 0,
        "best_impr": best_impr,
    }


def job_route_escape(inst, chrom, cmax, agv_mode="dynamic", max_routes=64, rng=None):
    """Bounded enumeration of machine routes for each job; report first/best escape."""
    rng = rng or random.Random(0)
    best = None
    n_jobs_tried = 0
    n_routes = 0
    escapes = []
    for job in inst.jobs:
        ops = job.operations
        routes = list(product(*[tuple(op.machines()) for op in ops]))
        if len(routes) > max_routes:
            rng.shuffle(routes)
            routes = routes[:max_routes]
        n_jobs_tried += 1
        parent_route = tuple(chrom.machine_assign[op.global_index] for op in ops)
        for route in routes:
            if route == parent_route:
                continue
            n_routes += 1
            mach = list(chrom.machine_assign)
            for op, mid in zip(ops, route):
                mach[op.global_index] = mid
            # skip pure single-op changes: those belong to the 1-opt neighborhood
            n_ch = sum(1 for a, b in zip(parent_route, route) if a != b)
            cand = Chromosome(chrom.op_sequence, tuple(mach), chrom.agv_assign)
            sc = decode(inst, cand, validate=False, agv_mode=agv_mode).cmax
            if sc + 1e-12 < cmax:
                rec = {"job": job.job_id, "cmax": sc, "impr": cmax - sc, "n_changed": n_ch}
                escapes.append(rec)
                if best is None or sc < best["cmax"]:
                    best = rec
    multi = [e for e in escapes if e["n_changed"] >= 2]
    return {
        "n_jobs_tried": n_jobs_tried,
        "n_routes": n_routes,
        "n_escape": len(escapes),
        "n_multiop_escape": len(multi),
        "escaped": len(escapes) > 0,
        "escaped_multiop": len(multi) > 0,
        "best_impr": (best["impr"] if best else 0.0),
        "best": best,
    }


def iter_snaps(snap_dir: Path):
    for p in sorted(snap_dir.glob("*.jsonl")):
        seen = set()
        for line in p.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            key = (tuple(rec["S"]), tuple(rec["M"]), rec.get("cmax"))
            if key in seen:
                continue
            seen.add(key)
            rec["_file"] = p.name
            yield rec


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--snaps", default=str(ROOT / "results/fair_v7/snaps"))
    ap.add_argument("--out", default=str(ROOT / "results/v7_diag/operator-behavior.json"))
    ap.add_argument("--max-incumbents", type=int, default=400)
    ap.add_argument("--kind", default="incumbent,final", help="comma-separated snap kinds")
    args = ap.parse_args()
    kinds = {k.strip() for k in args.kind.split(",") if k.strip()}
    snap_dir = Path(args.snaps)
    if not snap_dir.exists():
        print("no snap dir", snap_dir)
        return 1

    rows = []
    n = 0
    for rec in iter_snaps(snap_dir):
        if rec.get("kind") not in kinds and kinds:
            continue
        if rec.get("method") not in (None, "tr_lns", "tr_lns_dyn"):
            # analyse official TR-LNS incumbents primarily; V2 snaps are optional
            if rec.get("method") != "tr_lns":
                continue
        js, lay = rec["jobset"], rec["layout"]
        inst = load_inst(js, lay)
        chrom = Chromosome(tuple(rec["S"]), tuple(rec["M"]), tuple([1] * inst.n_ops))
        with use_agv_mode("dynamic"):
            true_c = decode(inst, chrom, validate=False, agv_mode="dynamic").cmax
            lo = is_single_op_local_opt(inst, chrom, true_c)
            esc = {"escaped": False, "escaped_multiop": False, "best_impr": 0.0}
            if lo["is_local_opt"]:
                esc = job_route_escape(inst, chrom, true_c, rng=random.Random(0))
        rows.append({
            "jobset": js, "layout": lay, "seed": rec.get("seed"),
            "kind": rec.get("kind"), "cmax": true_c,
            "evaluations": rec.get("evaluations"),
            **{f"lo_{k}": lo[k] for k in ("n_neighbors", "n_better", "is_local_opt", "best_impr")},
            "escaped": esc.get("escaped"),
            "escaped_multiop": esc.get("escaped_multiop"),
            "escape_impr": esc.get("best_impr"),
            "n_escape": esc.get("n_escape", 0),
        })
        n += 1
        if n % 20 == 0:
            print(f"diagnosed {n} incumbents", flush=True)
        if n >= args.max_incumbents:
            break

    loc_opts = [r for r in rows if r["lo_is_local_opt"]]
    escapes = [r for r in loc_opts if r["escaped_multiop"]]
    summary = {
        "n_incumbents": len(rows),
        "n_local_opt_single_op": len(loc_opts),
        "frac_local_opt": (len(loc_opts) / len(rows) if rows else None),
        "n_multiop_escape": len(escapes),
        "escape_success_rate_among_local_opt": (len(escapes) / len(loc_opts) if loc_opts else None),
        "mean_escape_impr": (
            sum(r["escape_impr"] for r in escapes) / len(escapes) if escapes else None
        ),
        "note": "Diagnostic only. Extra decodes are not part of official comparison budgets.",
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"summary": summary, "rows": rows}, indent=2))
    print(json.dumps(summary, indent=2))
    print("wrote", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
