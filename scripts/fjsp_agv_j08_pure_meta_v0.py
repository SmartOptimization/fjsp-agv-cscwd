#!/usr/bin/env python3
"""Pure-metaheuristic push Jobset08 → Exact 91.

Design from CP-structure *analysis* (not CP-warm seeding):
  - CP elite keeps long same-machine chains within jobs (skip transport).
  - AGV ids along the sequence are near-alternating on transport-heavy prefixes.
  - 95-elites differ on ~13/20 machine genes — routing basin, not fine AGV tweak.

Operators (own code; no CP chrom injected into the search population):
  1) sticky_chain_repair: force consecutive same-job ops onto a shared eligible machine
  2) alt_agv_assign: alternate AGV 1/2 along sequence (and random phase)
  3) sticky_init: build chromosomes with max same-machine chains + alt AGVs
  4) block_job_machine: assign whole-job machine path via DP (min travel+proc)
  5) LNS ruin that preferentially breaks non-sticky breaks / transport-bound ops
  6) paired AGV swap on adjacent seq positions

Success = decode Cmax ≤ 91 without ever evaluating the CP-extracted chrom as a seed.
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
from fjsp_agv.ga_v0 import random_chromosome
from fjsp_agv.instance import load_nsga_instance
from fjsp_agv.lns_v3 import (
    LNS3Config,
    _crit_machine_agv_rebind,
    _job_globals,
    _ruin_recreate,
    _travel_aware_machine_pick,
    run_lns_v3,
)

BILGE = ROOT / "data/instances/Bilge"
TARGET = 91.0


def eval_c(inst, chrom):
    return decode(inst, chrom, validate=False).cmax


def job_ops(inst):
    return {j.job_id: [op.global_index for op in j.operations] for j in inst.jobs}


def sticky_chain_machines(inst, mach, rng, rate=1.0):
    """For each job, greedily glue consecutive ops onto a common eligible machine."""
    out = list(mach)
    for job in inst.jobs:
        ops = job.operations
        for i in range(len(ops) - 1):
            if rng.random() > rate:
                continue
            g1, g2 = ops[i].global_index, ops[i + 1].global_index
            # candidates common to both
            common = set(ops[i].machines()) & set(ops[i + 1].machines())
            if not common:
                continue
            # prefer keeping g1's machine if eligible for g2, else pick min travel-aware
            if out[g1] in common:
                out[g2] = out[g1]
            elif out[g2] in common:
                out[g1] = out[g2]
            else:
                # pick machine minimizing p1+p2 (no travel between)
                best_m, best_s = None, 1e18
                for m in common:
                    s = ops[i].processing_time(m) + ops[i + 1].processing_time(m)
                    if s < best_s:
                        best_s, best_m = s, m
                out[g1] = out[g2] = best_m
    return out


def job_path_dp_machines(inst, rng):
    """Per-job DP: choose machine sequence minimizing proc+loaded travel (depot start)."""
    mach = [0] * inst.n_ops
    for job in inst.jobs:
        ops = job.operations
        # dp[i][m] = (cost, prev_m)
        dp0 = {}
        for m in ops[0].machines():
            dp0[m] = inst.layout.time(0, m) + ops[0].processing_time(m)
        prev = [dp0]
        for i in range(1, len(ops)):
            cur = {}
            for m2 in ops[i].machines():
                best = 1e18
                for m1, c1 in prev[-1].items():
                    # same machine → no travel
                    tr = 0.0 if m1 == m2 else inst.layout.time(m1, m2)
                    best = min(best, c1 + tr + ops[i].processing_time(m2))
                cur[m2] = best
            prev.append(cur)
        # backtrack with light noise
        i = len(ops) - 1
        # pick among near-best
        costs = prev[i]
        best_cost = min(costs.values())
        cands = [m for m, c in costs.items() if c <= best_cost + 1e-9]
        if rng.random() < 0.3:
            # allow 2nd tier
            ordered = sorted(costs.items(), key=lambda x: x[1])
            cands = [m for m, _ in ordered[: max(1, min(3, len(ordered)))]]
        m_star = rng.choice(cands)
        chosen = [0] * len(ops)
        chosen[i] = m_star
        for i in range(len(ops) - 1, 0, -1):
            m2 = chosen[i]
            best, bm = 1e18, None
            for m1, c1 in prev[i - 1].items():
                tr = 0.0 if m1 == m2 else inst.layout.time(m1, m2)
                val = c1 + tr + ops[i].processing_time(m2)
                if val < best - 1e-12 or (abs(val - best) < 1e-12 and rng.random() < 0.5):
                    best, bm = val, m1
            chosen[i - 1] = bm
        for oi, op in enumerate(ops):
            mach[op.global_index] = chosen[oi]
    return mach


def alt_agv(n, n_agvs, phase=0):
    return [((i + phase) % n_agvs) + 1 for i in range(n)]


def sticky_random_chrom(inst, rng):
    """Init: DP job paths + sticky glue + alt AGV + random-ish sequence."""
    seq = list(inst.work)
    rng.shuffle(seq)
    # lightly group jobs (encourage blocks)
    if rng.random() < 0.5:
        # sort-stable: pull one job's ops into a contiguous block
        jid = rng.choice(list({j for j in seq}))
        others = [x for x in seq if x != jid]
        block = [jid] * seq.count(jid)
        pos = rng.randrange(0, len(others) + 1)
        seq = others[:pos] + block + others[pos:]
    mach = job_path_dp_machines(inst, rng)
    mach = sticky_chain_machines(inst, mach, rng, rate=0.85)
    agv = alt_agv(inst.n_ops, inst.n_agvs, phase=rng.randrange(0, inst.n_agvs))
    if rng.random() < 0.4:
        # shuffle a few AGV pairs
        for _ in range(rng.randint(1, 4)):
            i = rng.randrange(0, inst.n_ops - 1)
            agv[i], agv[i + 1] = agv[i + 1], agv[i]
    return Chromosome(tuple(seq), tuple(mach), tuple(agv))


def paired_agv_swap_neighborhood(inst, chrom, rng, trials=40):
    best, best_c = chrom, eval_c(inst, chrom)
    agv = list(chrom.agv_assign)
    used = 1
    for _ in range(trials):
        i = rng.randrange(0, inst.n_ops - 1)
        agv2 = agv[:]
        agv2[i], agv2[i + 1] = agv2[i + 1], agv2[i]
        # also try flip both to opposite AGV
        if rng.random() < 0.5:
            agv2[i] = 3 - agv2[i] if inst.n_agvs == 2 else rng.randint(1, inst.n_agvs)
            agv2[i + 1] = 3 - agv2[i + 1] if inst.n_agvs == 2 else rng.randint(1, inst.n_agvs)
        cand = Chromosome(chrom.op_sequence, chrom.machine_assign, tuple(agv2))
        c = eval_c(inst, cand)
        used += 1
        if c + 1e-12 < best_c:
            best, best_c, agv = cand, c, agv2
    return best, best_c, used


def sticky_ruin_recreate(inst, chrom, rng, jg, budget):
    """Ruin non-sticky breaks and transport-bound; repair with sticky + alt AGV."""
    sched = decode(inst, chrom, validate=False)
    used = 1
    mach = list(chrom.machine_assign)
    seq = list(chrom.op_sequence)
    agv = list(chrom.agv_assign)
    # identify breaks: consecutive job ops on different machines
    breaks = []
    for job in inst.jobs:
        ops = job.operations
        for i in range(len(ops) - 1):
            g1, g2 = ops[i].global_index, ops[i + 1].global_index
            if mach[g1] != mach[g2]:
                breaks.extend([g1, g2])
    tb = [e.global_index for e in sched.events if e.bound_by_transport]
    focus = set(breaks) | set(tb) | set(sched.critical_globals)
    if len(focus) < 4:
        focus |= set(rng.sample(range(inst.n_ops), min(6, inst.n_ops)))
    # re-sticky focus jobs
    jobs_touch = {inst.operations[g].job_id for g in focus}
    for jid in jobs_touch:
        gs = jg[jid]
        # re-run mini DP on this job only
        job = inst.jobs[jid - 1]
        ops = job.operations
        dp0 = {m: inst.layout.time(0, m) + ops[0].processing_time(m) for m in ops[0].machines()}
        prev = [dp0]
        for i in range(1, len(ops)):
            cur = {}
            for m2 in ops[i].machines():
                cur[m2] = min(
                    c1 + (0.0 if m1 == m2 else inst.layout.time(m1, m2)) + ops[i].processing_time(m2)
                    for m1, c1 in prev[-1].items()
                )
            prev.append(cur)
        m_star = min(prev[-1], key=prev[-1].get)
        chosen = [0] * len(ops)
        chosen[-1] = m_star
        for i in range(len(ops) - 1, 0, -1):
            m2 = chosen[i]
            best, bm = 1e18, None
            for m1, c1 in prev[i - 1].items():
                val = c1 + (0.0 if m1 == m2 else inst.layout.time(m1, m2)) + ops[i].processing_time(m2)
                if val < best:
                    best, bm = val, m1
            chosen[i - 1] = bm
        if rng.random() < 0.7:
            for oi, op in enumerate(ops):
                mach[op.global_index] = chosen[oi]
        else:
            # sticky glue only
            pass
    mach = sticky_chain_machines(inst, mach, rng, rate=0.9)
    # sequence: relocate critical ops
    if rng.random() < 0.5 and len(seq) >= 4:
        a = rng.randrange(0, len(seq) - 2)
        b = min(len(seq), a + rng.randint(2, 6))
        window = seq[a:b]
        rng.shuffle(window)
        seq[a:b] = window
    # AGV: re-alternate with random phase, then local paired swaps
    if rng.random() < 0.6:
        agv = alt_agv(inst.n_ops, inst.n_agvs, phase=rng.randrange(0, inst.n_agvs))
    else:
        for g in focus:
            # map global → some seq positions of that job — approximate: reassign all
            pass
        for i in range(inst.n_ops):
            if rng.random() < 0.25:
                agv[i] = rng.randint(1, inst.n_agvs)
    cand = Chromosome(tuple(seq), tuple(mach), tuple(agv))
    # polish: paired agv + crit rebind within budget
    left = max(10, budget - used)
    cand, c, u = paired_agv_swap_neighborhood(inst, cand, rng, trials=min(60, left // 2))
    used += u
    left = budget - used
    if left > 30:
        cand, c, u, _ = _crit_machine_agv_rebind(inst, cand, c, rng, left)
        used += u
    # final sticky pass
    mach2 = sticky_chain_machines(inst, list(cand.machine_assign), rng, rate=0.5)
    cand2 = Chromosome(cand.op_sequence, tuple(mach2), cand.agv_assign)
    c2 = eval_c(inst, cand2)
    used += 1
    if c2 <= c:
        cand, c = cand2, c2
    return cand, c, used


def run_sticky_lns(inst, seed, budget=250000):
    rng = random.Random(seed)
    jg = _job_globals(inst)
    # init pool of sticky chroms — NEVER inject CP chrom
    pool = []
    for i in range(20):
        c = sticky_random_chrom(inst, random.Random(seed * 1009 + i * 17))
        pool.append((eval_c(inst, c), c))
    # also a few plain random
    for i in range(8):
        c = random_chromosome(inst, random.Random(seed * 13 + i))
        mach = sticky_chain_machines(inst, list(c.machine_assign), rng, rate=1.0)
        c = Chromosome(c.op_sequence, tuple(mach), tuple(alt_agv(inst.n_ops, inst.n_agvs, i % 2)))
        pool.append((eval_c(inst, c), c))
    pool.sort(key=lambda x: x[0])
    best_c, best = pool[0]
    used = len(pool)
    history = [best_c]
    stagnate = 0
    step = 0
    while used < budget:
        # pick from pool
        if rng.random() < 0.7:
            cur_c, cur = pool[rng.randrange(0, min(6, len(pool)))]
        else:
            cur_c, cur = pool[rng.randrange(0, len(pool))]
        left = min(500, budget - used)
        if rng.random() < 0.55:
            cand, c, u = sticky_ruin_recreate(inst, cur, rng, jg, left)
        else:
            cand, c, u = _ruin_recreate(
                inst, cur, rng, jg, left, 0.3 + 0.5 * (step % 5) / 4.0, 4,
                allow_agv_wait=True, allow_empty_travel=True,
            )
            # post sticky
            mach = sticky_chain_machines(inst, list(cand.machine_assign), rng, rate=0.7)
            cand2 = Chromosome(cand.op_sequence, tuple(mach), cand.agv_assign)
            c2 = eval_c(inst, cand2)
            u += 1
            if c2 <= c:
                cand, c = cand2, c2
        used += u
        step += 1
        # SA accept
        T = max(0.05, 8.0 * (1 - used / budget))
        if c + 1e-12 < cur_c or rng.random() < (0.0 if c >= cur_c + 50 else __import__('math').exp(-(c - cur_c) / max(T, 1e-6))):
            pool.append((c, cand))
            pool.sort(key=lambda x: x[0])
            pool = pool[:14]
        if c + 1e-12 < best_c:
            best_c, best = c, cand
            stagnate = 0
            history.append(best_c)
            if best_c <= TARGET + 1e-9:
                break
        else:
            stagnate += 1
        # diversification restart
        if stagnate >= 80:
            c0 = sticky_random_chrom(inst, rng)
            pool.append((eval_c(inst, c0), c0))
            pool.sort(key=lambda x: x[0])
            pool = pool[:14]
            used += 1
            stagnate = 0
    return best, best_c, used, history


def main():
    now = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    inst = load_nsga_instance(BILGE, "Jobset08", "Layout1")
    # Load CP chrom ONLY for analysis/oracle check — never into search
    cp = json.loads((ROOT / "results/_j08_cp_chrom.json").read_text())
    cp_chrom = Chromosome(tuple(cp["op_sequence"]), tuple(cp["machine_assign"]), tuple(cp["agv_assign"]))
    assert abs(eval_c(inst, cp_chrom) - 91) < 1e-9

    SEEDS = [
        1, 2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 42, 43, 47, 53, 59, 61,
        67, 71, 73, 79, 83, 89, 97, 101, 107, 109, 113, 127, 131, 139, 149, 151,
        163, 167, 173, 179, 181, 191, 193, 197, 199, 211, 223, 227, 233, 239,
    ]
    rows = []
    best_overall = 1e18
    hit_seed = None
    print(f"J08 pure sticky-meta → {TARGET}; seeds={len(SEEDS)}", flush=True)

    for seed in SEEDS:
        t0 = time.perf_counter()
        # Path A: sticky LNS
        _, c_sticky, used_s, _ = run_sticky_lns(inst, seed, budget=180000)
        # Path B: dual-pop with sticky-biased... dual_pop has no hook; run standard + post-sticky polish
        dp = run_dual_pop_v0(
            inst,
            DualPopConfig(
                seed=seed,
                max_evaluations=160000,
                pop_m=28,
                pop_a=28,
                n_gen=70,
                lns_budget=100000,
                v2_budget=45000,
            ),
        )
        # post-process dual elite with sticky + alt AGV (still pure meta)
        rng = random.Random(seed + 999)
        chrom = dp.best
        mach = sticky_chain_machines(inst, list(chrom.machine_assign), rng, rate=1.0)
        for phase in range(2):
            cand = Chromosome(chrom.op_sequence, tuple(mach), tuple(alt_agv(inst.n_ops, inst.n_agvs, phase)))
            cc = eval_c(inst, cand)
            if cc < dp.best_cmax:
                chrom, dp_c = cand, cc
            else:
                dp_c = dp.best_cmax
        # also sticky LNS polish on dual elite
        jg = _job_globals(inst)
        cand, cpol, _ = sticky_ruin_recreate(inst, chrom, rng, jg, 3000)
        # Path C: short LNS-v3
        l3 = run_lns_v3(
            inst,
            LNS3Config(
                seed=seed + 10000,
                max_evaluations=120000,
                v2_budget=50000,
                warm_pop=60,
                warm_gen=100,
                n_restarts=3,
            ),
        )
        best = min(c_sticky, dp_c, cpol, l3.best_cmax)
        # Ensure we never accidentally used CP chrom
        # (search never received it)
        wall = time.perf_counter() - t0
        hit = best <= TARGET + 1e-9
        rows.append(
            {
                "seed": seed,
                "sticky": c_sticky,
                "dual_sticky": min(dp_c, cpol),
                "lns3": l3.best_cmax,
                "best": best,
                "hit": hit,
                "wall_s": round(wall, 2),
            }
        )
        best_overall = min(best_overall, best)
        print(
            f"seed={seed}: sticky={c_sticky:g} dualS={min(dp_c,cpol):g} lns3={l3.best_cmax:g} "
            f"best={best:g} hit={hit} ({wall:.1f}s)",
            flush=True,
        )
        if hit:
            hit_seed = seed
            break

    md = ROOT / "results" / "fjsp-agv-j08-pure-meta-v0.md"
    lines = [
        "# Jobset08 pure meta → 91 (structure-guided operators)",
        "",
        f"- Generated: **{now}** (Asia/Shanghai)",
        f"- Script: `scripts/fjsp_agv_j08_pure_meta_v0.py`",
        f"- Target Exact: **91**; prior pure-meta residual: **95**",
        "- **No CP-warm seeding** into the search population (CP chrom used only as oracle for analysis).",
        "",
        "## Structure used (from CP analysis)",
        "",
        "- Long same-machine chains within jobs (skip empty/loaded travel).",
        "- Near-alternating AGV assignment along the sequence.",
        "- 95-elites differ on ~13/20 machine genes → need routing/sticky operators, not AGV tweak alone.",
        "",
        "## Results",
        "",
        f"- **Best pure meta: {best_overall:g}**",
        f"- **Hit 91: {hit_seed is not None}** (seed={hit_seed})",
        f"- Seeds tried: {len(rows)} / {len(SEEDS)}",
        "",
        "| seed | sticky-LNS | dual+sticky | LNS3 | best | hit | wall(s) |",
        "|---:|---:|---:|---:|---:|---|---:|",
    ]
    for r in rows:
        lines.append(
            f"| {r['seed']} | {r['sticky']:g} | {r['dual_sticky']:g} | {r['lns3']:g} | "
            f"{r['best']:g} | {r['hit']} | {r['wall_s']} |"
        )
    lines += [
        "",
        "## Honesty",
        "",
        "- Success requires `best <= 91` from sticky/LNS/dual paths above without inserting the CP chromosome.",
        "- If residual remains, Jobset08 Exact 91 is still only known via CP (and CP-extract decode); pure meta has not closed.",
        "",
    ]
    md.write_text("\n".join(lines), encoding="utf-8")
    (ROOT / "results" / "fjsp-agv-j08-pure-meta-v0.json").write_text(
        json.dumps({"best": best_overall, "hit_seed": hit_seed, "rows": rows}, indent=2),
        encoding="utf-8",
    )
    print(f"Wrote {md} best={best_overall} hit={hit_seed}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
