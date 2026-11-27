#!/usr/bin/env python3
"""Diagnose why J08 path-map GRASP/ILS cannot reach 93 or Exact 91.

Read-only analysis of existing chromosomes + cheap decoder/neighborhood probes.
Not a new meta campaign; no Table II rewrite; no PDF.
"""
from __future__ import annotations

import json
import math
import random
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from fjsp_agv.decoder import Chromosome, decode
from fjsp_agv.instance import load_nsga_instance
from fjsp_agv.lns_v4 import apply_job_paths, greedy_agv, path_map_lb

# Reuse pathmap-v1 helpers (list-schedule / GRASP construct / path pools)
from fjsp_agv_j08_pathmap_v1 import (
    all_job_paths,
    construct_map,
    eval_c,
    list_seq,
)

TZ = ZoneInfo("Asia/Shanghai")
BILGE = ROOT / "data/instances/Bilge"
OUT_JSON = ROOT / "results/fjsp-agv-j08-pathmap-gap-v1.json"


def load_chrom(path):
    d = json.loads(Path(path).read_text())
    ch = Chromosome(
        tuple(d["op_sequence"]),
        tuple(d["machine_assign"]),
        tuple(d["agv_assign"]),
    )
    return ch, float(d.get("cmax", 0))


def job_paths(inst, mach):
    return {
        job.job_id: tuple(mach[op.global_index] for op in job.operations)
        for job in inst.jobs
    }


def path_str(p):
    return "-".join(str(x) for x in p)


def hamming(a, b):
    return sum(x != y for x, y in zip(a, b))


def agv_by_global(chrom):
    # agv_assign is by sequence position
    out = [0] * len(chrom.agv_assign)
    counts = {}
    # Need instance for global index — fill in later with inst
    return chrom  # placeholder


def agv_global_vec(inst, chrom):
    vec = [0] * inst.n_ops
    counts = {}
    for pos, jid in enumerate(chrom.op_sequence):
        k = counts.get(jid, 0)
        counts[jid] = k + 1
        g = inst.jobs[jid - 1].operations[k].global_index
        vec[g] = chrom.agv_assign[pos]
    return tuple(vec)


def seq_global_order(inst, seq):
    """Permutation of global indices in schedule order."""
    counts = {}
    order = []
    for jid in seq:
        k = counts.get(jid, 0)
        counts[jid] = k + 1
        order.append(inst.jobs[jid - 1].operations[k].global_index)
    return tuple(order)


def kendall_tau_dist(p, q):
    """Kendall-tau distance between two permutations of 0..n-1 (as sequences of values)."""
    pos = {v: i for i, v in enumerate(q)}
    inv = [pos[v] for v in p]
    d = 0
    n = len(inv)
    for i in range(n):
        for j in range(i + 1, n):
            if inv[i] > inv[j]:
                d += 1
    return d


def machine_loads(inst, mach):
    load = [0.0] * inst.n_machines
    for job in inst.jobs:
        for op in job.operations:
            m = mach[op.global_index]
            load[m - 1] += op.processing_time(m)
    return load


def job_path_time(inst, job, path):
    t = inst.layout.time(0, path[0]) + job.operations[0].processing_time(path[0])
    for i in range(1, len(job.operations)):
        a, b = path[i - 1], path[i]
        tr = 0.0 if a == b else inst.layout.time(a, b)
        t += tr + job.operations[i].processing_time(b)
    return t


def layer_mix(inst, seq, mach, agv=None):
    if agv is None:
        agv = greedy_agv(inst, seq, mach)
    ch = Chromosome(tuple(seq), tuple(mach), tuple(agv))
    return eval_c(inst, ch), ch


def list_schedule_probe(inst, mach, n_random=400, seed=1):
    """Path-GRASP-style decoder probe: dispatching rules + random list-seq + shuffles."""
    rng = random.Random(seed)
    policies = ["earliest", "spt", "mwr", "leastload", "random"]
    results = []
    best_c, best_ch, best_src = 1e18, None, None
    used = 0
    for pol in policies:
        for k in range(8 if pol != "random" else 40):
            seq = list_seq(inst, mach, rng, pol)
            agv = greedy_agv(inst, seq, mach)
            ch = Chromosome(seq, tuple(mach), tuple(agv))
            c = eval_c(inst, ch)
            used += 1
            results.append((c, pol))
            if c < best_c:
                best_c, best_ch, best_src = c, ch, pol
    # invalid-ish full shuffles as in pathmap eval_map
    for _ in range(20):
        seq = list(list_seq(inst, mach, rng, "random"))
        rng.shuffle(seq)
        agv = greedy_agv(inst, tuple(seq), mach)
        ch = Chromosome(tuple(seq), tuple(mach), tuple(agv))
        try:
            c = eval_c(inst, ch)
        except Exception:
            c = 1e18
        used += 1
        results.append((c, "fullshuffle"))
        if c < best_c:
            best_c, best_ch, best_src = c, ch, "fullshuffle"
    for _ in range(n_random):
        seq = list_seq(inst, mach, rng, "random")
        agv = greedy_agv(inst, seq, mach)
        ch = Chromosome(seq, tuple(mach), tuple(agv))
        c = eval_c(inst, ch)
        used += 1
        results.append((c, "random_list"))
        if c < best_c:
            best_c, best_ch, best_src = c, ch, "random_list"
    vals = [c for c, _ in results if c < 1e17]
    by = defaultdict(list)
    for c, src in results:
        if c < 1e17:
            by[src].append(c)
    summary = {
        "used": used,
        "best": best_c,
        "best_src": best_src,
        "min": min(vals) if vals else None,
        "mean": sum(vals) / len(vals) if vals else None,
        "p10": sorted(vals)[max(0, int(0.1 * len(vals)) - 1)] if vals else None,
        "p50": sorted(vals)[len(vals) // 2] if vals else None,
        "n_le93": sum(1 for v in vals if v <= 93 + 1e-9),
        "n_le91": sum(1 for v in vals if v <= 91 + 1e-9),
        "n_le95": sum(1 for v in vals if v <= 95 + 1e-9),
        "n_le96": sum(1 for v in vals if v <= 96 + 1e-9),
        "n_le97": sum(1 for v in vals if v <= 97 + 1e-9),
        "hist": dict(sorted(Counter(int(v) for v in vals).items())),
        "by_policy_best": {k: min(v) for k, v in by.items()},
        "by_policy_mean": {k: sum(v) / len(v) for k, v in by.items()},
    }
    return summary, best_ch


def valid_reinsert(seq, rng):
    seq = list(seq)
    i = rng.randrange(len(seq))
    job = seq.pop(i)
    j = rng.randrange(len(seq) + 1)
    seq.insert(j, job)
    return tuple(seq)


def seq_ls_probe(inst, mach, start_chroms, budget=4000, seed=99, target=91.0):
    """Short sequence local search + greedy AGV on a FIXED machine map (diagnostic)."""
    rng = random.Random(seed)
    best_c, best_ch, used = 1e18, None, 0
    pool = []
    for ch0 in start_chroms:
        agv = greedy_agv(inst, ch0.op_sequence, mach)
        ch = Chromosome(tuple(ch0.op_sequence), tuple(mach), tuple(agv))
        c = eval_c(inst, ch)
        used += 1
        pool.append((c, ch))
        if c < best_c:
            best_c, best_ch = c, ch
    # add some list-seq starts
    for pol in ("earliest", "spt", "mwr", "leastload", "random"):
        for _ in range(3):
            seq = list_seq(inst, mach, rng, pol)
            agv = greedy_agv(inst, seq, mach)
            ch = Chromosome(seq, tuple(mach), tuple(agv))
            c = eval_c(inst, ch)
            used += 1
            pool.append((c, ch))
            if c < best_c:
                best_c, best_ch = c, ch
    pool.sort(key=lambda x: x[0])
    pool = pool[:12]
    stall = 0
    hit_at = None
    while used < budget:
        base_c, base = pool[rng.randrange(min(6, len(pool)))]
        kind = rng.random()
        seq = list(base.op_sequence)
        if kind < 0.45:
            # adjacent pairwise swap of different jobs
            i = rng.randrange(len(seq) - 1)
            seq[i], seq[i + 1] = seq[i + 1], seq[i]
            seq = tuple(seq)
        elif kind < 0.8:
            seq = valid_reinsert(base.op_sequence, rng)
        else:
            # window shuffle
            n = len(seq)
            lo = rng.randrange(n)
            hi = min(n, lo + rng.randint(3, 8))
            w = seq[lo:hi]
            rng.shuffle(w)
            seq[lo:hi] = w
            seq = tuple(seq)
        agv = greedy_agv(inst, seq, mach)
        ch = Chromosome(seq, tuple(mach), tuple(agv))
        c = eval_c(inst, ch)
        used += 1
        if c + 1e-12 < best_c:
            best_c, best_ch = c, ch
            stall = 0
            if best_c <= target + 1e-9 and hit_at is None:
                hit_at = used
        if c <= best_c + 1 + 1e-12:
            pool.append((c, ch))
            pool.sort(key=lambda x: x[0])
            pool = pool[:16]
        else:
            stall += 1
    return {
        "best": best_c,
        "used": used,
        "hit91": best_c <= 91 + 1e-9,
        "hit93": best_c <= 93 + 1e-9,
        "hit_at": hit_at,
    }, best_ch


def schedule_brief(inst, chrom, name):
    sched = decode(inst, chrom, validate=False)
    evs = sched.events
    # per machine occupancy
    mach_ops = defaultdict(list)
    for e in evs:
        mach_ops[e.machine_id].append(e)
    lines = []
    crit = set(sched.critical_globals)
    for m in range(1, inst.n_machines + 1):
        ops = sorted(mach_ops[m], key=lambda e: e.start)
        bits = []
        for e in ops:
            star = "*" if e.global_index in crit else ""
            bits.append(
                f"J{e.job_id}o{e.op_index}{star}[{e.start:.0f}-{e.finish:.0f}]"
            )
        lines.append(f"M{m}: " + " ".join(bits))
    # AGV trips (loaded only)
    agv_ops = defaultdict(list)
    for e in evs:
        if e.agv_id is not None and e.loaded_travel > 0:
            agv_ops[e.agv_id].append(e)
    for a in sorted(agv_ops):
        bits = []
        for e in sorted(agv_ops[a], key=lambda x: x.transport_finish):
            bits.append(
                f"J{e.job_id}o{e.op_index}({e.from_loc}->{e.to_loc} drop{e.transport_finish:.0f})"
            )
        lines.append(f"AGV{a}: " + " ".join(bits))
    bind = Counter()
    for e in evs:
        if e.global_index in crit:
            tags = []
            if e.bound_by_job:
                tags.append("job")
            if e.bound_by_machine:
                tags.append("mach")
            if e.bound_by_transport:
                tags.append("tr")
            bind[",".join(tags) or "?"] += 1
    return {
        "cmax": sched.cmax,
        "critical_globals": list(sched.critical_globals),
        "n_critical": len(sched.critical_globals),
        "critical_bind": dict(bind),
        "gantt": lines,
        "job_finish": list(sched.job_finish),
        "machine_finish": list(sched.machine_finish),
    }


def grasp_construct_stats(inst, pools, jids, target_maps, n=2000, seed=7):
    rng = random.Random(seed)
    hits = {name: 0 for name in target_maps}
    job_hits = {name: Counter() for name in target_maps}
    # also track best incremental score vs target map scores
    score_of = {}
    # We'll compute construct_map score of each target by reconstructing load in that job order — skip
    exact_path_freq = Counter()  # job -> how often Exact path of that job chosen? handled via job_hits
    constructed_lbs = []
    hamming_jobs = {name: [] for name in target_maps}
    for _ in range(n):
        alpha = rng.choice([0.05, 0.15, 0.3, 0.5, 0.6])
        mp = construct_map(inst, pools, jids, rng, alpha=alpha)
        lb = path_map_lb(inst, mp)
        constructed_lbs.append(lb)
        for name, tgt in target_maps.items():
            dj = sum(1 for j in jids if mp[j] != tgt[j])
            hamming_jobs[name].append(dj)
            if dj == 0:
                hits[name] += 1
            for j in jids:
                if mp[j] == tgt[j]:
                    job_hits[name][j] += 1
    out = {
        "n": n,
        "hits_full_map": hits,
        "job_path_hit_rate": {
            name: {str(j): job_hits[name][j] / n for j in jids} for name in target_maps
        },
        "job_hamming_hist": {
            name: dict(sorted(Counter(v).items())) for name, v in hamming_jobs.items()
        },
        "job_hamming_mean": {name: sum(v) / len(v) for name, v in hamming_jobs.items()},
        "constructed_lb_min": min(constructed_lbs),
        "constructed_lb_mean": sum(constructed_lbs) / len(constructed_lbs),
        "constructed_lb_hist": dict(sorted(Counter(int(x) for x in constructed_lbs).items())),
    }
    return out


def path_rcl_membership(inst, pools, jids, target_map, alphas=(0.05, 0.15, 0.3, 0.5), n_orders=400, seed=11):
    """For each job, how often its target path is in the GRASP RCL under random job orders
    and the incremental load induced by already-assigned *target* paths (optimistic) AND
    by already-assigned random RCL picks (realistic-ish). Two modes.
    """
    rng = random.Random(seed)
    # Mode A: remaining jobs scored against already-fixed TARGET prefix (can Exact path enter RCL
    # if earlier jobs already took Exact paths?)
    in_rcl = {a: Counter() for a in alphas}
    chosen = {a: Counter() for a in alphas}
    for _ in range(n_orders):
        order = list(jids)
        rng.shuffle(order)
        for alpha in alphas:
            load = [0.0] * inst.n_machines
            for jid in order:
                job = inst.jobs[jid - 1]
                scored = []
                for path in pools[jid]:
                    t = inst.layout.time(0, path[0]) + job.operations[0].processing_time(path[0])
                    nload = list(load)
                    nload[path[0] - 1] += job.operations[0].processing_time(path[0])
                    for i in range(1, len(job.operations)):
                        a, b = path[i - 1], path[i]
                        tr = 0.0 if a == b else inst.layout.time(a, b)
                        t += tr + job.operations[i].processing_time(b)
                        nload[b - 1] += job.operations[i].processing_time(b)
                    scored.append((max(t, max(nload)), path, nload))
                scored.sort(key=lambda x: x[0])
                best_s, worst = scored[0][0], scored[-1][0]
                thr = best_s + alpha * (worst - best_s + 1e-12)
                rcl = [x for x in scored if x[0] <= thr + 1e-12]
                rcl = rcl[: max(3, int(0.2 * len(scored)) + 1)]
                rcl_paths = [x[1] for x in rcl]
                tgt = target_map[jid]
                if tgt in rcl_paths:
                    in_rcl[alpha][jid] += 1
                # commit TARGET path's load (optimistic: walking the Exact corridor)
                # find its nload if present else compute
                committed = None
                for s, p, nl in scored:
                    if p == tgt:
                        committed = nl
                        break
                load = committed
    rates = {
        str(a): {str(j): in_rcl[a][j] / n_orders for j in jids} for a in alphas
    }
    return {"n_orders": n_orders, "target_path_in_rcl_given_target_prefix": rates}


def partial_corridor(inst, src_map, dst_map, jids, src_seq, dst_seq, n_seq_tries=40, seed=3):
    """Evaluate all 1..k job transplants src→dst (k up to all differing jobs)."""
    rng = random.Random(seed)
    diff = [j for j in jids if src_map[j] != dst_map[j]]
    from itertools import combinations
    rows = []
    # also fixed sequences: src seq, dst seq, plus list-seq
    for k in range(1, len(diff) + 1):
        best = 1e18
        best_subset = None
        best_how = None
        n_comb = math.comb(len(diff), k)
        # cap combinations if huge (here at most C(5,k) <= 10)
        subsets = list(combinations(diff, k))
        for sub in subsets:
            mp = dict(src_map)
            for j in sub:
                mp[j] = dst_map[j]
            mach = apply_job_paths(inst, mp)
            lb = path_map_lb(inst, mp)
            # decode with src seq, dst seq, list policies
            cands = []
            for label, seq in (("src_seq", src_seq), ("dst_seq", dst_seq)):
                c, _ = layer_mix(inst, seq, mach)
                cands.append((c, label))
            for pol in ("earliest", "spt", "mwr", "leastload"):
                seq = list_seq(inst, mach, rng, pol)
                c, _ = layer_mix(inst, seq, mach)
                cands.append((c, pol))
            for _ in range(n_seq_tries):
                seq = list_seq(inst, mach, rng, "random")
                c, _ = layer_mix(inst, seq, mach)
                cands.append((c, "random_list"))
            cmin, how = min(cands, key=lambda x: x[0])
            if cmin < best:
                best, best_subset, best_how = cmin, sub, how
        rows.append(
            {
                "k": k,
                "n_subsets": len(subsets),
                "best_cmax": best,
                "best_subset": list(best_subset) if best_subset else None,
                "best_how": best_how,
                "lb_note": "see per-subset skipped",
            }
        )
    return {"diff_jobs": diff, "n_diff": len(diff), "rows": rows}


def main():
    inst = load_nsga_instance(BILGE, "Jobset08", "Layout1")
    pools = {job.job_id: all_job_paths(job) for job in inst.jobs}
    jids = [job.job_id for job in inst.jobs]
    pool_sizes = {j: len(pools[j]) for j in jids}

    chroms_raw = {
        "exact91": ROOT / "results/_j08_cp_chrom.json",
        "struct93": ROOT / "results/_j08_struct_v3_best.json",
        "meta93": ROOT / "results/_j08_meta93_chrom.json",
        "meta94": ROOT / "results/_j08_meta94_chrom_v2.json",
        "sticky95": ROOT / "results/_j08_sticky_best_v2.json",
    }
    chroms = {}
    declared = {}
    for name, p in chroms_raw.items():
        ch, cdec = load_chrom(p)
        c = eval_c(inst, ch)
        chroms[name] = ch
        declared[name] = {"file": str(p), "declared_cmax": cdec, "decoded_cmax": c}

    # Verify struct93 == meta93
    same_93 = (
        chroms["struct93"].op_sequence == chroms["meta93"].op_sequence
        and chroms["struct93"].machine_assign == chroms["meta93"].machine_assign
        and chroms["struct93"].agv_assign == chroms["meta93"].agv_assign
    )

    maps = {name: job_paths(inst, ch.machine_assign) for name, ch in chroms.items()}

    # Path / load / LB table
    path_table = {}
    for name, ch in chroms.items():
        mp = maps[name]
        path_table[name] = {
            "cmax": declared[name]["decoded_cmax"],
            "paths": {str(j): path_str(mp[j]) for j in jids},
            "job_path_times": {
                str(j): job_path_time(inst, inst.jobs[j - 1], mp[j]) for j in jids
            },
            "proc_loads": machine_loads(inst, ch.machine_assign),
            "path_map_lb": path_map_lb(inst, mp),
            "n_breaks": {
                str(j): sum(1 for a, b in zip(mp[j], mp[j][1:]) if a != b)
                for j in jids
            },
        }

    # Pairwise job-path / machine / seq / AGV distances
    names = ["exact91", "struct93", "sticky95", "meta94"]
    pairwise = {}
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            ma, mb = maps[a], maps[b]
            ca, cb = chroms[a], chroms[b]
            pairwise[f"{a}_vs_{b}"] = {
                "jobs_path_diff": [j for j in jids if ma[j] != mb[j]],
                "n_jobs_path_diff": sum(1 for j in jids if ma[j] != mb[j]),
                "machine_hamming": hamming(ca.machine_assign, cb.machine_assign),
                "seq_hamming": hamming(ca.op_sequence, cb.op_sequence),
                "kendall_tau_globals": kendall_tau_dist(
                    seq_global_order(inst, ca.op_sequence),
                    seq_global_order(inst, cb.op_sequence),
                ),
                "agv_by_global_hamming": hamming(
                    agv_global_vec(inst, ca), agv_global_vec(inst, cb)
                ),
                "agv_by_seqpos_hamming": hamming(ca.agv_assign, cb.agv_assign),
            }

    # Layer mixes for key chroms
    mixes = {}
    labels_seq = {
        "exact_seq": chroms["exact91"].op_sequence,
        "struct93_seq": chroms["struct93"].op_sequence,
        "sticky95_seq": chroms["sticky95"].op_sequence,
    }
    labels_mach = {
        "exact_mach": chroms["exact91"].machine_assign,
        "struct93_mach": chroms["struct93"].machine_assign,
        "sticky95_mach": chroms["sticky95"].machine_assign,
    }
    labels_agv = {
        "exact_agv": chroms["exact91"].agv_assign,
        "struct93_agv": chroms["struct93"].agv_assign,
        "sticky95_agv": chroms["sticky95"].agv_assign,
        "greedy": None,
    }
    for sn, seq in labels_seq.items():
        for mn, mach in labels_mach.items():
            row = {}
            # greedy
            c, _ = layer_mix(inst, seq, mach, None)
            row["greedy"] = c
            # native AGVs only if seq belongs to same chrom length (always) — native AGV is by seq pos, so only meaningful if we use that chrom's seq
            if sn == "exact_seq":
                c2, _ = layer_mix(inst, seq, mach, chroms["exact91"].agv_assign)
                row["exact_agv"] = c2
            if sn == "struct93_seq":
                c2, _ = layer_mix(inst, seq, mach, chroms["struct93"].agv_assign)
                row["struct93_agv"] = c2
            if sn == "sticky95_seq":
                c2, _ = layer_mix(inst, seq, mach, chroms["sticky95"].agv_assign)
                row["sticky95_agv"] = c2
            mixes[f"{sn}+{mn}"] = row

    # List-schedule probes
    ls_probes = {}
    ls_best_ch = {}
    for name in ("exact91", "struct93", "sticky95", "meta94"):
        summ, chb = list_schedule_probe(
            inst, chroms[name].machine_assign, n_random=800, seed=1000 + hash(name) % 1000
        )
        ls_probes[name] = summ
        ls_best_ch[name] = chb

    # Sequence LS probes (diagnostic budget, not a campaign)
    seq_ls = {}
    for name in ("exact91", "struct93", "sticky95"):
        starts = [chroms[name]]
        if ls_best_ch[name] is not None:
            starts.append(ls_best_ch[name])
        summ, chb = seq_ls_probe(
            inst,
            chroms[name].machine_assign,
            starts,
            budget=5000,
            seed=2026 + len(name),
            target=91.0,
        )
        seq_ls[name] = summ

    # GRASP construction vs target maps
    target_maps = {
        "exact91": maps["exact91"],
        "struct93": maps["struct93"],
        "sticky95": maps["sticky95"],
    }
    grasp_stats = grasp_construct_stats(inst, pools, jids, target_maps, n=3000, seed=21)
    rcl_exact = path_rcl_membership(inst, pools, jids, maps["exact91"], n_orders=600, seed=12)
    rcl_93 = path_rcl_membership(inst, pools, jids, maps["struct93"], n_orders=600, seed=13)

    # Partial corridor 93 → 91 and 95 → 91 and 95 → 93
    corridors = {
        "struct93_to_exact91": partial_corridor(
            inst,
            maps["struct93"],
            maps["exact91"],
            jids,
            chroms["struct93"].op_sequence,
            chroms["exact91"].op_sequence,
            n_seq_tries=60,
            seed=4,
        ),
        "sticky95_to_exact91": partial_corridor(
            inst,
            maps["sticky95"],
            maps["exact91"],
            jids,
            chroms["sticky95"].op_sequence,
            chroms["exact91"].op_sequence,
            n_seq_tries=60,
            seed=5,
        ),
        "sticky95_to_struct93": partial_corridor(
            inst,
            maps["sticky95"],
            maps["struct93"],
            jids,
            chroms["sticky95"].op_sequence,
            chroms["struct93"].op_sequence,
            n_seq_tries=40,
            seed=6,
        ),
    }

    # Schedule briefs
    briefs = {name: schedule_brief(inst, chroms[name], name) for name in ("exact91", "struct93", "sticky95")}

    # Sequence position of each job's ops
    def seq_positions(seq):
        pos = defaultdict(list)
        for i, j in enumerate(seq):
            pos[j].append(i)
        return {str(j): pos[j] for j in jids}

    sequences = {
        name: {
            "seq": list(chroms[name].op_sequence),
            "positions": seq_positions(chroms[name].op_sequence),
        }
        for name in ("exact91", "struct93", "sticky95")
    }

    # Compare list-schedule best seq on Exact map vs Exact seq
    ls_vs_exact_seq = None
    if ls_best_ch["exact91"] is not None:
        ls_vs_exact_seq = {
            "ls_best_cmax": ls_probes["exact91"]["best"],
            "ls_best_seq": list(ls_best_ch["exact91"].op_sequence),
            "kendall_vs_exact": kendall_tau_dist(
                seq_global_order(inst, ls_best_ch["exact91"].op_sequence),
                seq_global_order(inst, chroms["exact91"].op_sequence),
            ),
            "seq_hamming_vs_exact": hamming(
                ls_best_ch["exact91"].op_sequence, chroms["exact91"].op_sequence
            ),
        }

    # Native vs greedy AGV on each chrom's own seq+mach
    agv_native_vs_greedy = {}
    for name, ch in chroms.items():
        cg, _ = layer_mix(inst, ch.op_sequence, ch.machine_assign, None)
        cn = eval_c(inst, ch)
        agv_native_vs_greedy[name] = {
            "native": cn,
            "greedy": cg,
            "agv_by_global": list(agv_global_vec(inst, ch)),
        }

    payload = {
        "generated": datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S CST"),
        "instance": "Jobset08+Layout1",
        "pool_sizes": pool_sizes,
        "n_agvs": inst.n_agvs,
        "declared": declared,
        "struct93_identical_to_meta93": same_93,
        "note_on_pathmap_elites": (
            "pathmap-v1.json did not serialize chromosomes unless Exact 91 was hit. "
            "Campaign best 95 is LNS3 seed 42 (chrom not saved). Path-GRASP elites at 96 "
            "are seeds 13/23/43 (not saved). sticky95 (_j08_sticky_best_v2.json, Cmax=95) "
            "is the documented 95-level elite used as a proxy; it is from a prior sticky "
            "search, not from pathmap-v1 itself."
        ),
        "path_table": path_table,
        "pairwise": pairwise,
        "layer_mixes": mixes,
        "list_schedule_probes": ls_probes,
        "sequence_ls_probes_budget5000": seq_ls,
        "grasp_construct_stats": grasp_stats,
        "rcl_exact_optimistic_prefix": rcl_exact,
        "rcl_struct93_optimistic_prefix": rcl_93,
        "partial_corridors": corridors,
        "schedule_briefs": briefs,
        "sequences": sequences,
        "ls_vs_exact_seq": ls_vs_exact_seq,
        "agv_native_vs_greedy": agv_native_vs_greedy,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2))
    print("WROTE", OUT_JSON)
    # compact stdout
    print("pool_sizes", pool_sizes)
    print("same93", same_93)
    print("PATHS")
    for name, t in path_table.items():
        print(f"  {name} cmax={t['cmax']} lb={t['path_map_lb']} loads={t['proc_loads']}")
        print("    ", t["paths"])
    print("PAIRWISE")
    for k, v in pairwise.items():
        print(f"  {k}: jobs{v['jobs_path_diff']} mH={v['machine_hamming']} "
              f"kTau={v['kendall_tau_globals']} agvG={v['agv_by_global_hamming']}")
    print("MIXES")
    for k, v in mixes.items():
        print(f"  {k}: {v}")
    print("LIST-SEQ")
    for k, v in ls_probes.items():
        print(f"  {k}: best={v['best']} src={v['best_src']} n<=91={v['n_le91']} "
              f"n<=93={v['n_le93']} n<=95={v['n_le95']} n<=96={v['n_le96']} "
              f"p50={v['p50']} hist={v['hist']} pol={v['by_policy_best']}")
    print("SEQ-LS")
    for k, v in seq_ls.items():
        print(f"  {k}: {v}")
    print("GRASP hits", grasp_stats["hits_full_map"], "hamming_mean", grasp_stats["job_hamming_mean"])
    print("GRASP job hit rates exact", grasp_stats["job_path_hit_rate"]["exact91"])
    print("GRASP job hamming hist exact", grasp_stats["job_hamming_hist"]["exact91"])
    print("GRASP job hamming hist 93", grasp_stats["job_hamming_hist"]["struct93"])
    print("RCL exact", rcl_exact)
    print("CORRIDORS")
    for k, v in corridors.items():
        print(f"  {k} diff={v['diff_jobs']}")
        for r in v["rows"]:
            print(f"    k={r['k']} best={r['best_cmax']} subset={r['best_subset']} how={r['best_how']}")
    print("AGV", agv_native_vs_greedy)
    print("BRIEFS")
    for k, v in briefs.items():
        print(f"=== {k} cmax={v['cmax']} crit={v['critical_globals']} bind={v['critical_bind']}")
        for line in v["gantt"]:
            print("   ", line)
    print("LS vs exact seq", ls_vs_exact_seq)


if __name__ == "__main__":
    main()
