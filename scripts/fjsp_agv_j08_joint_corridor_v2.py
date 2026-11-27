#!/usr/bin/env python3
"""J08 joint-corridor v2: same Exact-oracle-free atomic 3–5 job joint-path_map_lb
corridor as v1, but starting from a Table II / LNS protocol elite (default:
seed-42 Cmax=95), not the rare struct-v3 93 chromosome.

Honesty: the Exact 91 / CP chromosome is never loaded, seeded, or used as a
guide, warm start, Hamming target, or search oracle. Joint remaps are ranked
only by the simultaneous path_map_lb. Sequence-preserving LS uses the *start*
sequence (the LNS elite), not the 93 sequence.

PDF rebuild only if pure-meta best==91 from a non-93 start. Table II frozen.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
from collections import Counter
from datetime import datetime
from itertools import combinations
from multiprocessing import get_context
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from fjsp_agv.decoder import Chromosome, decode
from fjsp_agv.instance import load_nsga_instance
from fjsp_agv.lns_v4 import greedy_agv

from fjsp_agv_j08_joint_corridor_v1 import (  # noqa: E402
    DECODE_CAP,
    EXACT_TARGET,
    WORKERS,
    agv_kflip_search,
    build_tables,
    choose_tau,
    chrom_to_dict,
    chunks,
    eval_c,
    hist_and_optionally_collect,
    valid_reinsert,
)

TZ = ZoneInfo("Asia/Shanghai")
BILGE = ROOT / "data/instances/Bilge"
DEFAULT_START = ROOT / "results/_j08_lns_seed42_95_chrom.json"
OUT_JSON = ROOT / "results/fjsp-agv-j08-joint-corridor-v2.json"
OUT_MD = ROOT / "results/fjsp-agv-j08-joint-corridor-v2.md"
OUT_BEST = ROOT / "results/_j08_joint_corridor_v2_best.json"

# Generous, oracle-free polish cut: do not use Exact-map screen values.
POLISH_CMAX_CUT = 110.0
POLISH_CAP = 2500
SEQ_BUDGET = 800
TOP_EXTRA_N = 40
TOP_EXTRA_SEEDS = 8
TOP_SEQ_BUDGET = 2000

# Worker globals (filled by init_worker)
_INST = None
_SEQ0 = None
_AGV0 = None
_POOLS = None
_OP_SLOTS = None
_PATH_MACHS = None
_BASE_PIDX = None
_BASE_MACH = None
_JIDS = None
_INCUMBENT = 95.0


def load_chrom(path: Path) -> tuple[Chromosome, float]:
    d = json.loads(Path(path).read_text())
    ch = Chromosome(
        tuple(d["op_sequence"]),
        tuple(d["machine_assign"]),
        tuple(d["agv_assign"]),
    )
    return ch, float(d["cmax"])


def seq_ls(inst, mach, start_seq, start_agv, rng, budget=800, heavy_agv=False, incumbent=95.0):
    """Local search in the *start* sequence basin (no list-schedule restarts)."""
    seq0 = tuple(start_seq)
    best_c, best_agv, u_agv = agv_kflip_search(
        inst,
        seq0,
        mach,
        start_agv,
        rng,
        n_random=200 if not heavy_agv else 400,
        enum_k3=heavy_agv,
        n_random_full=80 if heavy_agv else 0,
    )
    used = 0
    best_seq = seq0
    pool = [(best_c, best_seq, best_agv)]
    hit91_at = 0 if best_c <= EXACT_TARGET + 1e-9 else None
    while used < budget:
        _base_c, base_seq, _base_agv = pool[rng.randrange(min(6, len(pool)))]
        kind = rng.random()
        seq = list(base_seq)
        if kind < 0.45:
            i = rng.randrange(len(seq) - 1)
            seq[i], seq[i + 1] = seq[i + 1], seq[i]
            seq = tuple(seq)
        elif kind < 0.8:
            seq = valid_reinsert(base_seq, rng)
        else:
            n = len(seq)
            lo = rng.randrange(n)
            hi = min(n, lo + rng.randint(3, 8))
            w = seq[lo:hi]
            rng.shuffle(w)
            seq[lo:hi] = w
            seq = tuple(seq)
        agv = greedy_agv(inst, seq, mach)
        c = eval_c(inst, Chromosome(seq, tuple(mach), tuple(agv)))
        used += 1
        if c <= min(best_c, incumbent) + 2 + 1e-12:
            c2, agv2, u2 = agv_kflip_search(
                inst,
                seq,
                mach,
                agv,
                rng,
                n_random=25 if not heavy_agv else 60,
                enum_k3=False,
                n_random_full=0,
            )
            u_agv += u2
            if c2 < c:
                c, agv = c2, agv2
        if c + 1e-12 < best_c:
            best_c, best_seq, best_agv = c, seq, tuple(agv)
            if best_c <= EXACT_TARGET + 1e-9 and hit91_at is None:
                hit91_at = used
            c3, agv3, u3 = agv_kflip_search(
                inst,
                best_seq,
                mach,
                best_agv,
                rng,
                n_random=80 if not heavy_agv else 250,
                enum_k3=heavy_agv or best_c <= incumbent + 1e-9,
                n_random_full=40 if heavy_agv else 0,
            )
            u_agv += u3
            if c3 < best_c:
                best_c, best_agv = c3, agv3
                if best_c <= EXACT_TARGET + 1e-9 and hit91_at is None:
                    hit91_at = used
        if c <= best_c + 1 + 1e-12:
            pool.append((c, seq, tuple(agv)))
            pool.sort(key=lambda x: x[0])
            pool = pool[:16]
    c4, agv4, u4 = agv_kflip_search(
        inst,
        best_seq,
        mach,
        best_agv,
        rng,
        n_random=200 if not heavy_agv else 400,
        enum_k3=True,
        n_random_full=100 if heavy_agv else 40,
    )
    u_agv += u4
    if c4 < best_c:
        best_c, best_agv = c4, agv4
        if best_c <= EXACT_TARGET + 1e-9 and hit91_at is None:
            hit91_at = used
    return {
        "best": float(best_c),
        "seq": list(best_seq),
        "agv": list(best_agv),
        "used": used,
        "agv_used": u_agv,
        "hit91_at": hit91_at,
    }


def init_worker(start_path: str, incumbent: float):
    global _INST, _SEQ0, _AGV0, _POOLS, _OP_SLOTS, _PATH_MACHS
    global _BASE_PIDX, _BASE_MACH, _JIDS, _INCUMBENT
    inst = load_nsga_instance(BILGE, "Jobset08", "Layout1")
    ch, _ = load_chrom(Path(start_path))
    base_map = {
        job.job_id: tuple(ch.machine_assign[op.global_index] for op in job.operations)
        for job in inst.jobs
    }
    tab = build_tables(inst, base_map)
    _INST = inst
    _SEQ0 = tuple(ch.op_sequence)
    _AGV0 = tuple(ch.agv_assign)
    _POOLS = tab["pools"]
    _OP_SLOTS = tab["op_slots"]
    _PATH_MACHS = tab["path_machs"]
    _BASE_PIDX = tab["base_pidx"]
    _BASE_MACH = list(ch.machine_assign)
    _JIDS = [j.job_id for j in inst.jobs]
    _INCUMBENT = float(incumbent)


def mach_from_pidx(pidx):
    mach = _BASE_MACH[:]
    for jid, idx in enumerate(pidx, 1):
        if idx == _BASE_PIDX[jid]:
            continue
        for g, m in zip(_OP_SLOTS[jid], _PATH_MACHS[jid][idx]):
            mach[g] = m
    return mach


def screen_batch(rows):
    inst = _INST
    seq = _SEQ0
    agv0 = _AGV0
    out = []
    for lb, pidx in rows:
        mach = mach_from_pidx(pidx)
        agv_g = greedy_agv(inst, seq, mach)
        c_g = eval_c(inst, Chromosome(seq, tuple(mach), tuple(agv_g)))
        c_n = eval_c(inst, Chromosome(seq, tuple(mach), agv0))
        c_best = c_g if c_g <= c_n else c_n
        which = "greedy" if c_g <= c_n else "native"
        out.append(
            {
                "lb": int(lb),
                "pidx": list(pidx),
                "c_greedy": float(c_g),
                "c_native": float(c_n),
                "c_screen": float(c_best),
                "screen_agv": which,
            }
        )
    return out


def polish_one(args):
    rec, seed, budget, heavy = args
    rng = random.Random(seed)
    inst_ = _INST
    mach = mach_from_pidx(rec["pidx"])
    if rec["c_greedy"] <= rec["c_native"]:
        agv0 = greedy_agv(inst_, _SEQ0, mach)
    else:
        agv0 = _AGV0
    res = seq_ls(
        inst_,
        mach,
        _SEQ0,
        agv0,
        rng,
        budget=budget,
        heavy_agv=heavy,
        incumbent=_INCUMBENT,
    )
    out = dict(rec)
    out["c_polished"] = res["best"]
    out["hit91"] = bool(res["best"] <= EXACT_TARGET + 1e-9)
    out["hit91_at"] = res["hit91_at"]
    out["used"] = res["used"]
    out["seed"] = seed
    out["seq"] = res["seq"]
    out["agv"] = res["agv"]
    out["mach"] = list(mach)
    out["k"] = sum(1 for j, idx in enumerate(rec["pidx"], 1) if idx != _BASE_PIDX[j])
    out["jobs"] = [j for j, idx in enumerate(rec["pidx"], 1) if idx != _BASE_PIDX[j]]
    return out


def run_one_start(start_path: Path, tag: str) -> dict:
    t_all = time.perf_counter()
    inst = load_nsga_instance(BILGE, "Jobset08", "Layout1")
    start_ch, start_meta = load_chrom(start_path)
    start_c = eval_c(inst, start_ch)
    print(f"=== start {tag} path={start_path} meta={start_meta} decoded={start_c} ===", flush=True)
    incumbent = float(start_c)
    base_map = {
        job.job_id: tuple(start_ch.machine_assign[op.global_index] for op in job.operations)
        for job in inst.jobs
    }
    jids = [j.job_id for j in inst.jobs]
    tables = build_tables(inst, base_map)

    print("=== hist pass (atomic 3-5 job joint LB) ===", flush=True)
    hist_res = hist_and_optionally_collect(inst, jids, tables, collect_tau=None)
    hist_all = {int(x): c for x, c in hist_res["hist"]["all"].items()}
    tau, cum_at = choose_tau(hist_res["hist"]["all"], DECODE_CAP)
    if tau is None:
        tau = min(hist_all)
    cum = cum_at.get(tau, 0)
    print(
        f"tau={tau} cum={cum} best_lb={hist_res['best_lb']} n_total={hist_res['n_total']} "
        f"wall={hist_res['wall_s']:.2f}s",
        flush=True,
    )

    print("=== collect pass ===", flush=True)
    col_res = hist_and_optionally_collect(
        inst, jids, tables, collect_tau=tau, collect_cap=DECODE_CAP
    )
    collected = col_res["collected"]
    print(f"collected {len(collected)} wall={col_res['wall_s']:.2f}s", flush=True)

    print(f"=== start-seq screen ({tag}) ===", flush=True)
    t_sc = time.perf_counter()
    init_args = (str(start_path), incumbent)
    init_worker(*init_args)
    batches = list(chunks(collected, 4000))
    screened = []
    ctx = get_context("fork")
    with ctx.Pool(processes=WORKERS, initializer=init_worker, initargs=init_args) as pool:
        for part in pool.imap_unordered(screen_batch, batches, chunksize=1):
            screened.extend(part)
            if len(screened) % 200000 < 4000:
                print(f"  screened {len(screened)}/{len(collected)}", flush=True)
    screen_wall = time.perf_counter() - t_sc
    screened.sort(key=lambda r: (r["c_screen"], r["lb"]))
    cs = [r["c_screen"] for r in screened]
    cg = [r["c_greedy"] for r in screened]
    cn = [r["c_native"] for r in screened]
    hist_le110 = dict(sorted(Counter(int(c) for c in cs if c <= 110 + 1e-9).items()))
    screen_stats = {
        "n": len(cs),
        "best": float(min(cs) if cs else None),
        "best_greedy": float(min(cg) if cg else None),
        "best_native": float(min(cn) if cn else None),
        "mean": float(sum(cs) / len(cs)) if cs else None,
        "mean_top1000": float(sum(cs[:1000]) / min(1000, len(cs))) if cs else None,
        "n_le91": sum(1 for c in cs if c <= 91 + 1e-9),
        "n_le93": sum(1 for c in cs if c <= 93 + 1e-9),
        "n_le95": sum(1 for c in cs if c <= 95 + 1e-9),
        "n_le96": sum(1 for c in cs if c <= 96 + 1e-9),
        "n_le98": sum(1 for c in cs if c <= 98 + 1e-9),
        "n_le100": sum(1 for c in cs if c <= 100 + 1e-9),
        "n_le102": sum(1 for c in cs if c <= 102 + 1e-9),
        "n_le110": sum(1 for c in cs if c <= 110 + 1e-9),
        "hist_le110": hist_le110,
        "wall_s": screen_wall,
    }
    print("screen", screen_stats, flush=True)

    survivors = [r for r in screened if r["c_screen"] <= POLISH_CMAX_CUT + 1e-9]
    survivors.sort(key=lambda r: (r["c_screen"], r["lb"]))
    if len(survivors) > POLISH_CAP:
        survivors = survivors[:POLISH_CAP]
    print(f"=== polish {len(survivors)} maps (cut ≤{POLISH_CMAX_CUT:.0f}) ===", flush=True)
    t_po = time.perf_counter()
    init_worker(*init_args)
    jobs1 = [(rec, 10007 + i * 17, SEQ_BUDGET, False) for i, rec in enumerate(survivors)]
    polished = []
    if jobs1:
        with ctx.Pool(processes=WORKERS, initializer=init_worker, initargs=init_args) as pool:
            for i, out in enumerate(pool.imap_unordered(polish_one, jobs1, chunksize=1), 1):
                polished.append(out)
                if i % 50 == 0 or out["hit91"] or out["c_polished"] + 1e-9 < incumbent:
                    print(
                        f"  polish {i}/{len(jobs1)} c={out['c_polished']} "
                        f"screen={out['c_screen']} lb={out['lb']}",
                        flush=True,
                    )
    polished.sort(key=lambda r: (r["c_polished"], r["c_screen"], r["lb"]))
    first_best = polished[0]["c_polished"] if polished else (screen_stats["best"] if cs else incumbent)
    first_mean = (sum(r["c_polished"] for r in polished) / len(polished)) if polished else None
    first_hits = sum(1 for r in polished if r["hit91"])

    extra_pool = [r for r in polished if r["c_polished"] <= min(incumbent, 95) + 1e-9]
    seen = {tuple(r["pidx"]) for r in extra_pool}
    for r in polished:
        if len(extra_pool) >= TOP_EXTRA_N:
            break
        key = tuple(r["pidx"])
        if key not in seen:
            extra_pool.append(r)
            seen.add(key)
    extra_traj = []
    jobs2 = []
    for i, rec in enumerate(extra_pool):
        for s in range(TOP_EXTRA_SEEDS):
            jobs2.append((rec, 80011 + i * 100 + s * 3, TOP_SEQ_BUDGET, True))
    print(f"=== extra multi-seed {len(extra_pool)} maps × {TOP_EXTRA_SEEDS} ===", flush=True)
    if jobs2:
        with ctx.Pool(processes=WORKERS, initializer=init_worker, initargs=init_args) as pool:
            for i, out in enumerate(pool.imap_unordered(polish_one, jobs2, chunksize=1), 1):
                extra_traj.append(out)
                if out["hit91"] or out["c_polished"] + 1e-9 < incumbent or i % 25 == 0:
                    print(f"  extra {i}/{len(jobs2)} c={out['c_polished']}", flush=True)

    by = {}
    for r in polished + extra_traj:
        key = tuple(r["pidx"])
        if key not in by or r["c_polished"] < by[key]["c_polished"]:
            by[key] = r
    merged = sorted(by.values(), key=lambda r: (r["c_polished"], r["c_screen"], r["lb"]))
    polish_wall = time.perf_counter() - t_po

    start_chrom = chrom_to_dict(
        start_c, start_ch.op_sequence, start_ch.machine_assign, start_ch.agv_assign
    )
    if merged:
        best = float(merged[0]["c_polished"])
        mean = float(sum(r["c_polished"] for r in merged) / len(merged))
        hits = int(sum(1 for r in merged if r["hit91"]))
        n_le93 = int(sum(1 for r in merged if r["c_polished"] <= 93 + 1e-9))
        best_row = merged[0]
        best_chrom = chrom_to_dict(best, best_row["seq"], best_row["mach"], best_row["agv"])
    else:
        best, mean, hits, n_le93 = start_c, start_c, 0, 0
        best_chrom = start_chrom
        best_row = None

    # Elitist vs the start elite
    if best > start_c + 1e-9:
        best = start_c
        best_chrom = start_chrom

    reached = bool(best <= EXACT_TARGET + 1e-9)
    if reached:
        ver = eval_c(
            inst,
            Chromosome(
                tuple(best_chrom["op_sequence"]),
                tuple(best_chrom["machine_assign"]),
                tuple(best_chrom["agv_assign"]),
            ),
        )
        assert abs(ver - best) < 1e-9, (ver, best)

    n_pol = len(merged)
    wall = time.perf_counter() - t_all
    cum_table = []
    for t in sorted(hist_all):
        if t <= max(tau + 2, 83) or t == tau:
            if t in cum_at:
                cum_table.append((t, cum_at[t]))

    payload = {
        "tag": tag,
        "generated": datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S CST"),
        "script": "scripts/fjsp_agv_j08_joint_corridor_v2.py",
        "start_chrom": str(start_path.relative_to(ROOT)) if start_path.is_relative_to(ROOT) else str(start_path),
        "start_cmax_verified": start_c,
        "exact_oracle": False,
        "cp_chrom_loaded": False,
        "decode_cap": DECODE_CAP,
        "tau": tau,
        "cum_at_tau": cum,
        "cum_at": {str(k): v for k, v in cum_at.items() if k <= tau + 8},
        "cum_table": cum_table,
        "n_total": {str(k): v for k, v in hist_res["n_total"].items()},
        "best_lb": {str(k): v for k, v in hist_res["best_lb"].items()},
        "hist": hist_res["hist"],
        "hist_wall_s": hist_res["wall_s"],
        "collect_wall_s": col_res["wall_s"],
        "n_collected": len(collected),
        "screen": screen_stats,
        "n_polished": n_pol,
        "first_pass_best": first_best,
        "first_pass_mean": first_mean,
        "first_pass_hits": first_hits,
        "n_extra_maps": len(extra_pool),
        "n_extra_traj": len(extra_traj),
        "best": best,
        "mean_polished": mean,
        "hits_91": hits,
        "n_le93": n_le93,
        "reached_91": reached,
        "improved_vs_start": bool(best + 1e-9 < start_c),
        "wall_s": wall,
        "polish_wall_s": polish_wall,
        "best_chrom": best_chrom,
        "top_rows": [
            {
                "k": r.get("k"),
                "jobs": r.get("jobs"),
                "lb": r.get("lb"),
                "c_screen": r.get("c_screen"),
                "c_polished": r.get("c_polished"),
                "c_greedy": r.get("c_greedy"),
                "c_native": r.get("c_native"),
                "hit91": r.get("hit91"),
            }
            for r in (merged or [])[:20]
        ],
        "subset_best_lb": [
            {"k": s["k"], "subset": s["subset"], "best_lb": s["best_lb"], "n_maps": s["n_maps"]}
            for s in hist_res["subset_stats"]
        ],
    }
    print(
        f"DONE {tag} best={best} start={start_c} reached91={reached} "
        f"hits={hits}/{n_pol} n_le93={n_le93} wall={wall:.1f}s",
        flush=True,
    )
    return payload


def write_md(payload: dict) -> None:
    starts = payload["starts"]
    overall_best = payload["best"]
    reached = payload["reached_91"]
    lines = []
    a = lines.append
    a("# Jobset08 joint-corridor v2 (oracle-free, from LNS protocol elite)")
    a("")
    a(f"- Generated: **{payload['generated']}** (Asia/Shanghai)")
    a("- Script: `scripts/fjsp_agv_j08_joint_corridor_v2.py`")
    a("- Instance: Jobset08+Layout1")
    a("- Default start: Table II seed-42 LNS3/v4.1 elite **95** (`results/_j08_lns_seed42_95_chrom.json`)")
    a("- Exact 91 / CP chromosome: **not loaded, not seeded, not used as a search oracle or warm start**")
    a("- Operator: same as v1 — atomic **3–5 job** joint-`path_map_lb` corridor, **sequence-preserving** (keep the *start* sequence), then start-sequence LS + AGV k≥3 flips")
    a(f"- Decode cap: {DECODE_CAP} lowest-LB maps; polish cut Cmax≤{POLISH_CMAX_CUT:.0f} (cap {POLISH_CAP})")
    a(f"- Overall **best {overall_best}** / Exact-hit starts **{payload['n_starts_hit91']}/{payload['n_starts']}** / reached 91: **{reached}**")
    a(f"- PDF rebuild: **{'yes' if payload.get('pdf_rebuilt') else 'no'}**. Table II **not** rewritten.")
    a(f"- Wall: {payload['wall_s']:.2f}s")
    a("")
    a("## Headline")
    a("")
    a(payload["headline"])
    a("")
    a("## Per-start results")
    a("")
    a("| tag | start Cmax | best | mean polished | Exact-hit | ≤93 | τ | maps | wall (s) |")
    a("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for s in starts:
        a(
            f"| {s['tag']} | {s['start_cmax_verified']} | {s['best']} | "
            f"{s['mean_polished']} | {s['hits_91']}/{s['n_polished']} | "
            f"{s['n_le93']} | {s['tau']} | {s['n_collected']} | {s['wall_s']:.1f} |"
        )
    a("")
    for s in starts:
        a(f"### {s['tag']} (start {s['start_cmax_verified']})")
        a("")
        a(f"- Start file: `{s['start_chrom']}` (decoded **{s['start_cmax_verified']}**)")
        a(f"- τ = **{s['tau']}** (collected **{s['cum_at_tau']}** maps)")
        sc = s["screen"]
        a(f"- Screen best **{sc['best']}**; n≤91/93/95/96/100/110 = {sc['n_le91']}/{sc['n_le93']}/{sc['n_le95']}/{sc['n_le96']}/{sc['n_le100']}/{sc['n_le110']}")
        a(f"- Polish best **{s['best']}**, mean **{s['mean_polished']}**, Exact-hit **{s['hits_91']}/{s['n_polished']}**, ≤93 **{s['n_le93']}**")
        if s.get("top_rows"):
            a("")
            a("| rank | k | jobs changed | LB | screen | polished | hit91 |")
            a("|---:|---:|---|---:|---:|---:|---|")
            for i, row in enumerate(s["top_rows"][:10], 1):
                a(
                    f"| {i} | {row['k']} | {row['jobs']} | {row['lb']} | "
                    f"{row['c_screen']} | {row['c_polished']} | {row['hit91']} |"
                )
        a("")
    a("## Verdict")
    a("")
    a(payload["recommendation"])
    a("")
    a("## Honesty")
    a("")
    a("- Pure-meta, Exact-oracle-free. The Exact/CP 91 chromosome was not read during search, was not transplanted, and was not used to rank or prune maps.")
    a("- Starts are LNS / v4.1 protocol elites (and optionally path-GRASP elites), **not** the struct-v3 93 chromosome used in joint-corridor-v1, unless a later chained start was produced by this run.")
    a("- Sequence-preserving: remaps keep the *start* sequence for screening; LS mutates that sequence only (no list-schedule / dispatching restarts).")
    a("- Table II frozen. " + ("PDF rebuilt because a non-93 start hit Exact 91." if payload.get("pdf_rebuilt") else "PDF only if a non-93 start hits Exact 91."))
    a("- No EasyChair submit. No PR #1 merge. No Mk01 thrash. No Deroussi Exact.")
    a("- Self reimplementation; not Han official. Exact Jobset08 OPTIMAL 91 (Bilge Layout1).")
    a("")
    OUT_MD.write_text("\n".join(lines) + "\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--start",
        default=str(DEFAULT_START),
        help="Path to start chromosome JSON (default: seed-42 LNS 95)",
    )
    parser.add_argument("--tag", default="protocol-seed42-95")
    args = parser.parse_args()

    t0 = time.perf_counter()
    start_path = Path(args.start)
    one = run_one_start(start_path, args.tag)
    best = one["best"]
    reached = bool(one["reached_91"])
    if reached:
        OUT_BEST.write_text(json.dumps(one["best_chrom"], indent=2) + "\n")
        headline = (
            f"Sequence-preserving atomic 3–5 job joint-`path_map_lb` corridor from the "
            f"Table II seed-42 LNS elite (**{one['start_cmax_verified']:.0f}**) hit Exact **91** "
            f"(pure-meta, no CP seed, not the v1 93 start). "
            f"best **{best}**, Exact-hit **{one['hits_91']}/{one['n_polished']}**."
        )
        rec = (
            "Pure-meta reached Jobset08 Exact 91 from a protocol LNS elite, not only from "
            "the rare struct-v3 93 chromosome. Update freeze wording and rebuild named/blind "
            "5-page PDFs. Table II stays frozen."
        )
    elif one["best"] + 1e-9 < one["start_cmax_verified"]:
        headline = (
            f"Corridor from the Table II seed-42 LNS elite (**{one['start_cmax_verified']:.0f}**) "
            f"improved to **{best}** but did **not** hit Exact 91 "
            f"(hits **{one['hits_91']}/{one['n_polished']}**, ≤93 **{one['n_le93']}**). "
            f"The 91 close remains the v1 93-start result (**1/103**)."
        )
        rec = (
            f"Record the start-from-95 improvement (best **{best}**) in results; do not "
            "claim a new Exact close. Table II frozen. PDF **no** unless a later start hits 91."
        )
        OUT_BEST.write_text(json.dumps(one["best_chrom"], indent=2) + "\n")
    else:
        headline = (
            f"Corridor from the Table II seed-42 LNS elite (**{one['start_cmax_verified']:.0f}**) "
            f"did **not** improve the incumbent (best **{best}**, hits **{one['hits_91']}/{one['n_polished']}**). "
            "The 91 close remains the v1 93-start result (**1/103**)."
        )
        rec = (
            "No protocol-elite close today. Leave the published 91 claim as the rare v1 "
            "start-from-93 result. Table II frozen. PDF **no**."
        )
        OUT_BEST.write_text(json.dumps(one["best_chrom"], indent=2) + "\n")

    payload = {
        "generated": datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S CST"),
        "script": "scripts/fjsp_agv_j08_joint_corridor_v2.py",
        "best": best,
        "reached_91": reached,
        "n_starts": 1,
        "n_starts_hit91": int(reached),
        "pdf_rebuilt": False,
        "headline": headline,
        "recommendation": rec,
        "wall_s": time.perf_counter() - t0,
        "starts": [one],
        "best_chrom_path": str(OUT_BEST.relative_to(ROOT)),
        "note": (
            "Table II not rewritten. PDF only if reached_91 from a non-93 start. "
            "No EasyChair, no PR#1, no Mk01, no Deroussi Exact."
        ),
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n")
    write_md(payload)
    print("WROTE", OUT_JSON, OUT_MD, "best", best, "reached91", reached, flush=True)
    return payload


if __name__ == "__main__":
    main()
