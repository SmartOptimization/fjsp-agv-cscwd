#!/usr/bin/env python3
"""Search for a one-operation joint-repair example on Jobset01+Layout1.

Type A (weaker, current figure logic): no strictly improving machine-only or
AGV-only move, but a joint move is strictly better. Sequential repair that
accepts equal-cost machine moves may still reach the joint cell.

Type B (stronger): every single-variable neighbour of the incumbent is
strictly worse, and at least one joint (machine and AGV both change) neighbour
is strictly better.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))

from fjsp_agv.decoder import Chromosome, decode
from fjsp_agv.fair_search import config_for, run_fair
from fjsp_agv.ga_v0 import random_chromosome
from fjsp_agv.instance import default_bilge
from fjsp_agv.lns_v0 import _seq_positions_for_globals


def grid_for(inst, chrom, g: int, agv_mode: str = "position"):
    op = inst.operations[g]
    seq = list(chrom.op_sequence)
    mach = list(chrom.machine_assign)
    agv = list(chrom.agv_assign)
    cur_m = mach[g]
    if agv_mode == "operation":
        cur_a = agv[g]
        def apply(m, a):
            mm, aa = mach[:], agv[:]
            mm[g] = m
            aa[g] = a
            return Chromosome(tuple(seq), tuple(mm), tuple(aa))
    else:
        pos = _seq_positions_for_globals(inst, chrom, {g})
        cur_a = agv[pos[0]] if pos else 1
        def apply(m, a):
            mm, aa = mach[:], agv[:]
            mm[g] = m
            for i in pos:
                aa[i] = a
            return Chromosome(tuple(seq), tuple(mm), tuple(aa))
    cells = {}
    for m in op.machines():
        for a in range(1, inst.n_agvs + 1):
            cells[(m, a)] = decode(inst, apply(m, a), validate=False, agv_mode=agv_mode).cmax
    return cur_m, cur_a, cells


def classify(cur_m, cur_a, cells, cur):
    joint_better = []
    machine_only = []
    agv_only = []
    for (m, a), c in cells.items():
        if c + 1e-12 < cur:
            if m != cur_m and a != cur_a:
                joint_better.append(((m, a), c))
            elif m != cur_m and a == cur_a:
                machine_only.append(((m, a), c))
            elif m == cur_m and a != cur_a:
                agv_only.append(((m, a), c))
    # single-variable intermediates (all one-change neighbours)
    single = []
    for (m, a), c in cells.items():
        if (m == cur_m) ^ (a == cur_a):
            single.append(((m, a), c))
    all_single_strictly_worse = bool(single) and all(c > cur + 1e-12 for _, c in single)
    any_single_equal_or_better = any(c <= cur + 1e-12 for _, c in single)
    typ_b = all_single_strictly_worse and bool(joint_better)
    typ_a = (not machine_only) and (not agv_only) and bool(joint_better)
    return typ_a, typ_b, joint_better, machine_only, agv_only, single


def chrom_to_dict(c: Chromosome) -> dict:
    return {"op_sequence": list(c.op_sequence), "machine_assign": list(c.machine_assign), "agv_assign": list(c.agv_assign)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget", type=int, default=2000)
    ap.add_argument("--seeds", type=int, default=30)
    ap.add_argument("--out", type=Path, default=ROOT / "results/literature/fig1-search.json")
    args = ap.parse_args()
    inst = default_bilge("Jobset01", "Layout1")
    # Focus first on O_{1,2} as in the v2 figure, then any operation.
    focus = [op.global_index for op in inst.operations]
    found_a, found_b = [], []
    for seed in range(args.seeds):
        rng = random.Random(seed)
        # mix random chromosomes and short fair-search elites
        chroms = [random_chromosome(inst, rng) for _ in range(8)]
        r = run_fair(inst, config_for("tj_lns", seed, args.budget))
        chroms.append(r.best)
        for chrom in chroms:
            cur = decode(inst, chrom, validate=False).cmax
            for g in focus:
                cur_m, cur_a, cells = grid_for(inst, chrom, g)
                typ_a, typ_b, joint, mo, ao, single = classify(cur_m, cur_a, cells, cur)
                if typ_a or typ_b:
                    rec = {
                        "type_A": typ_a,
                        "type_B": typ_b,
                        "seed": seed,
                        "cmax": cur,
                        "g": g,
                        "job": inst.operations[g].job_id,
                        "op_index_0based": inst.operations[g].op_index,
                        "incumbent": [cur_m, cur_a],
                        "cells": {f"M{m}-A{a}": c for (m, a), c in cells.items()},
                        "joint_better": [[list(k), v] for k, v in joint],
                        "chromosome": chrom_to_dict(chrom),
                    }
                    if typ_b:
                        found_b.append(rec)
                        print("TYPE_B", rec["job"], rec["op_index_0based"], rec["cmax"], rec["cells"], rec["joint_better"])
                    elif typ_a:
                        found_a.append(rec)
                        print("TYPE_A", rec["job"], rec["op_index_0based"], rec["cmax"], rec["cells"], rec["joint_better"])
                if len(found_b) >= 5:
                    break
            if len(found_b) >= 5:
                break
        if len(found_b) >= 5:
            break
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps({"type_B": found_b, "type_A": found_a[:20]}, indent=2))
    print(f"wrote {args.out} type_B={len(found_b)} type_A={len(found_a)}")


if __name__ == "__main__":
    main()
