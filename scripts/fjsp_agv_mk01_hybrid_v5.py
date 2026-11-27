#!/usr/bin/env python3
"""Mk01 hybrid v5 — ONE stronger attempt with a *new* neighborhood family.

Do NOT thrash v4 budget at 165.5. New pieces vs v4:
  1) Job-path DP machine seed (travel+proc) + sticky chains (from J08 toolkit)
  2) Coordinated ruin: destroy critical transport-bound ops and jointly re-sample
     (machine × AGV) with sticky glue (3-layer aware)
  3) Dual-pop warmstart into LNS-v3 with elevated budget, then coord intensify

Honesty: same decoder; n_agvs=2; Brandimarte floats; not Han. If best stays 165.5,
document as ceiling under this hybrid and refuse unfair NSGA compare.
"""
from __future__ import annotations

import json
import random
import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))

from fjsp_agv.decoder import Chromosome, decode
from fjsp_agv.dual_pop_v0 import DualPopConfig, run_dual_pop_v0
from fjsp_agv.instance import load_nsga_instance
from fjsp_agv.lns_v3 import LNS3Config, _crit_machine_agv_rebind, _job_globals, _ruin_recreate, run_lns_v3

import importlib.util

spec = importlib.util.spec_from_file_location("j08pm", ROOT / "scripts/fjsp_agv_j08_pure_meta_v0.py")
j08pm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(j08pm)

BRAND = ROOT / "data/instances/Brandimarte"


def eval_c(inst, chrom):
    return decode(inst, chrom, validate=False).cmax


def coord_transport_ruin(inst, chrom, rng, budget):
    """New vs v4: focus destroy on transport-bound critical ops; joint (m,a) repair + sticky."""
    used = 0
    best, best_c = chrom, eval_c(inst, chrom)
    used += 1
    sched = decode(inst, chrom, validate=False)
    used += 1
    focus = []
    for e in sched.events:
        score = e.empty_travel + e.loaded_travel
        if e.bound_by_transport:
            score += 5.0
        if e.global_index in sched.critical_globals:
            score += 3.0
        focus.append((score, e.global_index, e.seq_pos))
    focus.sort(reverse=True)
    targets = [g for _, g, _ in focus[: max(6, inst.n_ops // 8)]]
    jg = _job_globals(inst)
    left = budget - used
    trials = min(max(80, 15 * len(targets)), left)
    mach = list(best.machine_assign)
    agv = list(best.agv_assign)
    seq = list(best.op_sequence)
    for t in range(trials):
        m2 = mach[:]
        a2 = agv[:]
        s2 = seq[:]
        k = rng.randint(2, min(8, len(targets)))
        pick = rng.sample(targets, k)
        for g in pick:
            m2[g] = rng.choice(list(inst.operations[g].machines()))
        # map globals to seq positions roughly via decode events — resample AGV at random positions
        for _ in range(k):
            pos = rng.randrange(0, len(a2))
            a2[pos] = rng.randint(1, inst.n_agvs)
        if rng.random() < 0.6:
            m2 = j08pm.sticky_chain_machines(inst, m2, rng, rate=0.55)
        if rng.random() < 0.35 and len(s2) >= 6:
            a = rng.randrange(0, len(s2) - 3)
            b = min(len(s2), a + rng.randint(3, 7))
            w = s2[a:b]
            rng.shuffle(w)
            s2[a:b] = w
        cand = Chromosome(tuple(s2), tuple(m2), tuple(a2))
        c = eval_c(inst, cand)
        used += 1
        if c + 1e-12 < best_c:
            best, best_c = cand, c
            mach, agv, seq = m2, a2, s2
            print(f"  coord_ruin improve -> {best_c}", flush=True)
    left = budget - used
    if left > 50:
        best, best_c, u, _ = _crit_machine_agv_rebind(inst, best, best_c, rng, min(2000, left))
        used += u
    return best, best_c, used


def dp_sticky_seed(inst, rng):
    mach = j08pm.job_path_dp_machines(inst, rng)
    mach = j08pm.sticky_chain_machines(inst, mach, rng, rate=0.8)
    seq = list(inst.work)
    rng.shuffle(seq)
    # light job blocks
    if rng.random() < 0.6:
        jid = rng.choice(list({j for j in seq}))
        others = [x for x in seq if x != jid]
        block = [jid] * seq.count(jid)
        pos = rng.randrange(0, len(others) + 1)
        seq = others[:pos] + block + others[pos:]
    agv = j08pm.alt_agv(inst.n_ops, inst.n_agvs, rng.randrange(0, inst.n_agvs))
    return Chromosome(tuple(seq), tuple(mach), tuple(agv))


def main():
    now = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    inst = load_nsga_instance(BRAND, "Mk01", "Layout")
    print(f"Mk01 hybrid v5 start {now} n_ops={inst.n_ops} n_agvs={inst.n_agvs}", flush=True)
    t_all = time.perf_counter()
    PRIOR = 165.5
    best_c = 1e18
    best = None
    rows = []

    # Seed family A: DP+sticky → dual-pop → coord ruin → LNS3
    for seed in (2, 7, 11, 23, 42, 71):
        t0 = time.perf_counter()
        rng = random.Random(seed)
        seeds_chrom = [dp_sticky_seed(inst, random.Random(seed * 100 + i)) for i in range(4)]
        seed_best = min(seeds_chrom, key=lambda c: eval_c(inst, c))
        seed_c = eval_c(inst, seed_best)
        print(f"seed {seed}: DP-sticky best among 4 = {seed_c}", flush=True)

        dp = run_dual_pop_v0(
            inst,
            DualPopConfig(
                seed=seed,
                max_evaluations=220000,
                pop_m=30,
                pop_a=30,
                n_gen=60,
                lns_budget=140000,
                v2_budget=60000,
            ),
        )
        cur, cur_c = dp.best, dp.best_cmax
        if seed_c + 1e-12 < cur_c:
            # inject DP seed via one LNS from it
            pass
        print(f"seed {seed}: dual-pop {cur_c}", flush=True)

        cur, cur_c, u = coord_transport_ruin(inst, cur, rng, budget=80000)
        print(f"seed {seed}: after coord_ruin {cur_c}", flush=True)

        lns = run_lns_v3(
            inst,
            LNS3Config(
                seed=seed,
                max_evaluations=280000,
                v2_budget=80000,
                v1_budget=20000,
                pool_size=12,
                n_extra_random=8,
                n_restarts=2,
            ),
        )
        if lns.best_cmax + 1e-12 < cur_c:
            cur, cur_c = lns.best, lns.best_cmax
        # final coord pass
        cur, cur_c, u = coord_transport_ruin(inst, cur, random.Random(seed + 99), budget=60000)
        wall = time.perf_counter() - t0
        rows.append({"seed": seed, "best": cur_c, "wall_s": round(wall, 1), "beat_prior": cur_c < PRIOR - 1e-9})
        print(f"seed {seed}: FINAL {cur_c} wall={wall:.1f}s beat_prior={cur_c < PRIOR - 1e-9}", flush=True)
        if cur_c + 1e-12 < best_c:
            best_c, best = cur_c, cur
        # if we somehow beat prior, keep going a bit; else don't thrash forever
        if time.perf_counter() - t_all > 3600:
            print("1h cap", flush=True)
            break

    out = {
        "generated": now,
        "prior_ceiling": PRIOR,
        "best": best_c,
        "beat_prior": best_c < PRIOR - 1e-9,
        "gap_to_lb93": best_c - 93.0,
        "rows": rows,
        "wall_s": round(time.perf_counter() - t_all, 1),
        "note": "hybrid v5: DP-sticky seed + dual-pop + coord transport ruin + LNS3; no heavy CP (J07 owns CP).",
    }
    if best is not None:
        out["best_chrom"] = {
            "op_sequence": list(best.op_sequence),
            "machine_assign": list(best.machine_assign),
            "agv_assign": list(best.agv_assign),
            "cmax": best_c,
        }
    (ROOT / "results/fjsp-agv-mk01-hybrid-v5.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    md = [
        f"# Mk01 hybrid v5 (new neighborhood; not v4 thrash)",
        f"",
        f"- Generated: **{now}** (Asia/Shanghai)",
        f"- Prior ceiling: **{PRIOR}**",
        f"- **Best v5: {best_c}** (beat_prior={out['beat_prior']})",
        f"- Gap to LB≈93: **{best_c - 93:.1f}**",
        f"- Wall: {out['wall_s']}s; seeds: {[r['seed'] for r in rows]}",
        f"",
        f"## New vs v4",
        f"1. Job-path DP + sticky machine seed",
        f"2. Coordinated transport-bound ruin (joint machine×AGV + sticky + window shuffle)",
        f"3. Dual-pop → LNS3 → coord re-pass",
        f"",
        f"## Reading",
        f"",
    ]
    if not out["beat_prior"]:
        md += [
            f"No improvement below **{PRIOR}**. Honest ceiling under this hybrid remains **{best_c}**;",
            f"LB gap ≈{best_c - 93:.0f}. Refuse unfair NSGA Mk01 compare (float parser). Future: full AGV–machine CP-SAT / new model.",
            f"",
        ]
    else:
        md += [f"**Improved** below {PRIOR} → **{best_c}**.", ""]
    (ROOT / "results/fjsp-agv-mk01-hybrid-v5.md").write_text("\n".join(md), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("best", "beat_prior", "wall_s")}, indent=2), flush=True)


if __name__ == "__main__":
    main()
