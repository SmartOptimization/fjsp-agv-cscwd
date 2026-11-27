#!/usr/bin/env python3
"""Jobset07 protocol residual v4: Exact-oracle-free mid-band-heavy sequence-jump
from the last LNS v4.1 residual seed still at Cmax 82 after residual v3
(seed 2 only). Seeds 1/3/4/5/42 already reached Exact 81 and are not re-searched.

v3 used a 60k stratified jump-screen (RNG offset 101) and polished ~230 maps
(budget 8000, 4 restarts). Seed 5's Exact 81 came from SA/ILS polish of a
mid-band map (k=4 jobs [1,2,5,8], jump-screen 88, start-seq 101), not from a
jump-82 elite. Seed 2 never polished to <=81 (jump-screen n<=81 = 0). v4
therefore:

  1. Reuses the same atomic 3-5 job joint-path_map_lb enumerator
     (path_map_lb only; no Exact target).
  2. Draws a *different*, larger stratified jump-screen sample
     (default 120k; sample RNG offset 271, not v3's 101 or v2's 17).
  3. Jump-screens with the five protocol residual *82* sequences as
     oracle-free seeds (same family as v2/v3).
  4. Shifts the polish pool toward the mid-band jump 85-110 basin that
     produced the v2/v3 Exact closes, plus a k=4 jump 86-100 oversample,
     with a slightly heavier SA/ILS budget.
  5. Stops early if a re-decoded Exact 81 is found.

Honesty: Exact-oracle-free during search. Seed 1 (already Exact 81),
residual-v1/v2/v3 81 chromosomes, and CP/hit81/hitrate/path-GRASP 81
dumps are never loaded, seeded, or used as a Hamming / Kendall-tau /
warm-start target. Sibling-seed *operator* transfer (prefer mid-band /
k=4 polish) is allowed; sibling Exact-81 chromosomes are not. Seed 3/4/5/42
*original 82* start sequences may be used as jump seeds. Objective is Cmax.
Table II frozen. This script does not rebuild PDFs.
No EasyChair / no PR #1 / no AutoDL / box-only.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
import time
from collections import Counter
from datetime import datetime
from multiprocessing import get_context
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from fjsp_agv.decoder import Chromosome
from fjsp_agv.instance import load_nsga_instance
from fjsp_agv.lns_v4 import greedy_agv

from fjsp_agv_j08_joint_corridor_v1 import (  # noqa: E402
    build_tables,
    choose_tau,
    chrom_to_dict,
    eval_c,
    hist_and_optionally_collect,
)

from fjsp_agv_j08_seqjump_v1 import (  # noqa: E402
    job_block_relocate,
    job_pair_reinterleave,
    random_seq,
    seq_sa,
    two_opt_rev,
)

from fjsp_agv_j08_seqjump_v2 import (  # noqa: E402
    consider_both,
    jump_screen_map_v2,
    mem_avail_gb,
    mem_tag,
)

TZ = ZoneInfo("Asia/Shanghai")
BILGE = ROOT / "data/instances/Bilge"
JOBSET = "Jobset07"
LAYOUT = "Layout1"
EXACT_TARGET = 81.0
V41_PUBLISHED_MEAN = 81.8333
# residual v1 closed 3/42; v2 closed seed 4; v3 does not re-search those
V3_CLOSED = {1: 81.0, 3: 81.0, 4: 81.0, 5: 81.0, 42: 81.0}
V3_MEAN = 81.1667
V2_MEAN = 81.3333
V1_MEAN = 81.5000
STUCK_SEEDS = [2]
KS = (3, 4, 5)
BT = chr(96)

OUT_JSON = ROOT / "results/fjsp-agv-j07-protocol-residual-v4.json"
OUT_MD = ROOT / "results/fjsp-agv-j07-protocol-residual-v4.md"
OUT_BEST = ROOT / "results/_j07_protocol_residual_v4_best.json"
OUT_LOG = ROOT / "results/_j07_protocol_residual_v4.log"
PID_PATH = ROOT / "results/_j07_protocol_residual_v4.pid"

FORBIDDEN_DURING_SEARCH = {
    ROOT / "results/_j07_hit81_chrom_v1.json",
    ROOT / "results/_j07_hitrate_v2_chrom.json",
    ROOT / "results/_j07_pathgrasp_v1_chrom.json",
    ROOT / "results/_j07_protocol_residual_v1_best.json",
    ROOT / "results/_j07_protocol_residual_v2_best.json",
    ROOT / "results/_j07_protocol_residual_v3_best.json",
}

DECODE_CAP = 2_000_000
TARGET_MAPS_DEFAULT = 120000
JUMP_RAND = 32
JUMP_BLOCK = 24
JUMP_REINTER = 12
JUMP_TWOOPT = 12
HEAVY_BUDGET = 10000
HEAVY_RESTARTS = 5
TOP_BY_JUMP = 80
TOP_BY_LB_DIVERSITY = 40
TOP_BY_MID_BAND = 280
TOP_BY_K4_MID = 80
K4_JUMP_LO = 86.0
K4_JUMP_HI = 100.0
MID_JUMP_LO = 85.0
MID_JUMP_HI = 110.0
WORKERS_DEFAULT = 1
SAMPLE_RNG_OFFSET = 271

# Worker globals
_INST = None
_SEQ0 = None
_AGV0 = None
_SEED_SEQS = None
_OP_SLOTS = None
_PATH_MACHS = None
_BASE_PIDX = None
_BASE_MACH = None
_INCUMBENT = 82.0
_LOG_FH = None


def _now() -> str:
    return datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S %Z")


def log(msg: str) -> None:
    line = str(msg)
    print(line, flush=True)
    if _LOG_FH is not None:
        _LOG_FH.write(line + "\n")
        _LOG_FH.flush()


def open_log() -> None:
    global _LOG_FH
    OUT_LOG.parent.mkdir(parents=True, exist_ok=True)
    _LOG_FH = open(OUT_LOG, "a", encoding="utf-8")


def close_log() -> None:
    global _LOG_FH
    if _LOG_FH is not None:
        _LOG_FH.close()
        _LOG_FH = None


def residual_chrom_path(seed: int) -> Path:
    return ROOT / f"results/_j07_v41_s{seed}_82_chrom.json"


def load_chrom(path: Path) -> tuple[Chromosome, float]:
    d = json.loads(Path(path).read_text())
    ch = Chromosome(
        tuple(d["op_sequence"]),
        tuple(d["machine_assign"]),
        tuple(d["agv_assign"]),
    )
    return ch, float(d["cmax"])


def assert_start_allowed(path: Path) -> None:
    resolved = path.resolve()
    for forb in FORBIDDEN_DURING_SEARCH:
        if forb.is_file() and forb.resolve() == resolved:
            raise SystemExit(f"refusing forbidden start {path}")


def load_protocol_82_seqs(start_seq: tuple[int, ...]) -> list[tuple[int, ...]]:
    """Oracle-free sequence seeds: the five v4.1 residual *82* starts only."""
    seqs = [tuple(start_seq)]
    seen = {tuple(start_seq)}
    for seed in [2, 3, 4, 5, 42]:
        path = residual_chrom_path(seed)
        if not path.is_file():
            continue
        ch, meta = load_chrom(path)
        if abs(meta - 82.0) > 1e-9:
            continue
        t = tuple(int(x) for x in ch.op_sequence)
        if t not in seen:
            seen.add(t)
            seqs.append(t)
    return seqs


def stratified_sample(collected, target, rng, base_pidx, jids):
    """Diversity sample of (lb, pidx) rows; always keeps the identity map."""
    ident = tuple(int(base_pidx[j]) for j in jids)
    buckets: dict[tuple[int, int], list] = {}
    ident_row = None
    for lb, pidx in collected:
        pidx_t = tuple(int(x) for x in pidx)
        k = sum(1 for j, idx in zip(jids, pidx_t) if idx != base_pidx[j])
        key = (int(k), int(lb))
        row = (int(lb), pidx_t)
        buckets.setdefault(key, []).append(row)
        if pidx_t == ident:
            ident_row = row
    if ident_row is None:
        ident_row = (None, ident)
        buckets.setdefault((0, -1), []).append(ident_row)

    keys = list(buckets.keys())
    n_b = len(keys)
    if n_b == 0:
        return [ident_row]
    base_each = max(1, target // n_b)
    picked: list = []
    leftover_keys = []
    for key in keys:
        rows = buckets[key]
        if len(rows) <= base_each:
            picked.extend(rows)
        else:
            picked.extend(rng.sample(rows, base_each))
            leftover_keys.append(key)
    remain = max(0, target - len(picked))
    if remain and leftover_keys:
        weights = [len(buckets[k]) - base_each for k in leftover_keys]
        total_w = sum(weights)
        taken = {id(r) for r in picked}
        for key, w in zip(leftover_keys, weights):
            n_ex = min(len(buckets[key]) - base_each, int(remain * w / total_w) if total_w else 0)
            cand = [r for r in buckets[key] if id(r) not in taken]
            if n_ex > 0 and cand:
                extra = rng.sample(cand, min(n_ex, len(cand)))
                picked.extend(extra)
                taken.update(id(r) for r in extra)
        remain = max(0, target - len(picked))
        if remain:
            pool = [r for key in leftover_keys for r in buckets[key] if id(r) not in taken]
            if pool:
                picked.extend(rng.sample(pool, min(remain, len(pool))))

    have_ident = any(r[1] == ident for r in picked)
    if not have_ident:
        picked.append(ident_row)
    out = []
    seen = set()
    for row in picked:
        if row[1] in seen:
            continue
        seen.add(row[1])
        out.append(row)
    return out


def init_worker(payload: dict):
    global _INST, _SEQ0, _AGV0, _SEED_SEQS
    global _OP_SLOTS, _PATH_MACHS, _BASE_PIDX, _BASE_MACH, _INCUMBENT
    inst = load_nsga_instance(BILGE, JOBSET, LAYOUT)
    ch, _ = load_chrom(Path(payload["start_path"]))
    base_map = {
        job.job_id: tuple(ch.machine_assign[op.global_index] for op in job.operations)
        for job in inst.jobs
    }
    tab = build_tables(inst, base_map)
    _INST = inst
    _SEQ0 = tuple(ch.op_sequence)
    _AGV0 = tuple(ch.agv_assign)
    _SEED_SEQS = [tuple(s) for s in payload["seed_seqs"]]
    _OP_SLOTS = tab["op_slots"]
    _PATH_MACHS = tab["path_machs"]
    _BASE_PIDX = tab["base_pidx"]
    _BASE_MACH = list(ch.machine_assign)
    _INCUMBENT = float(payload["incumbent"])


def mach_from_pidx(pidx):
    mach = _BASE_MACH[:]
    for jid, idx in enumerate(pidx, 1):
        if idx == _BASE_PIDX[jid]:
            continue
        for g, m in zip(_OP_SLOTS[jid], _PATH_MACHS[jid][idx]):
            mach[g] = m
    return mach


def jump_one(args):
    rec, seed = args
    rng = random.Random(seed)
    mach = mach_from_pidx(rec["pidx"])
    js = jump_screen_map_v2(
        _INST,
        mach,
        _SEED_SEQS,
        _AGV0,
        rng,
        n_rand=JUMP_RAND,
        n_block=JUMP_BLOCK,
        n_re=JUMP_REINTER,
        n_2opt=JUMP_TWOOPT,
    )
    out = dict(rec)
    out.update(js)
    out["mach"] = list(mach)
    out["k"] = sum(1 for j, idx in enumerate(rec["pidx"], 1) if idx != _BASE_PIDX[j])
    out["jobs"] = [j for j, idx in enumerate(rec["pidx"], 1) if idx != _BASE_PIDX[j]]
    agv_g = greedy_agv(_INST, _SEQ0, mach)
    c_g = eval_c(_INST, Chromosome(_SEQ0, tuple(mach), tuple(agv_g)))
    c_n = eval_c(_INST, Chromosome(_SEQ0, tuple(mach), _AGV0))
    out["c_startseq"] = float(min(c_g, c_n))
    return out


def polish_one(args):
    rec, seed, budget, restarts = args
    rng = random.Random(seed)
    inst_ = _INST
    mach = rec.get("mach") or mach_from_pidx(rec["pidx"])
    start_seq = tuple(rec.get("seq") or _SEQ0)
    start_agv = tuple(rec.get("agv") or greedy_agv(inst_, start_seq, mach))
    res = seq_sa(
        inst_,
        mach,
        start_seq,
        start_agv,
        rng,
        budget=budget,
        incumbent=_INCUMBENT,
        restarts=restarts,
    )
    out = dict(rec)
    out["c_polished"] = res["best"]
    out["hit81"] = bool(res["best"] <= EXACT_TARGET + 1e-9)
    out["used"] = res["used"]
    out["agv_used"] = res["agv_used"]
    out["seed"] = seed
    out["seq"] = res["seq"]
    out["agv"] = res["agv"]
    out["mach"] = list(mach)
    if "k" not in out:
        out["k"] = sum(1 for j, idx in enumerate(rec["pidx"], 1) if idx != _BASE_PIDX[j])
        out["jobs"] = [j for j, idx in enumerate(rec["pidx"], 1) if idx != _BASE_PIDX[j]]
    return out


def iter_mapped(fn, jobs, workers, init_payload):
    init_worker(init_payload)
    if workers <= 1 or len(jobs) <= 1:
        for i, job in enumerate(jobs):
            yield i, fn(job)
        return
    ctx = get_context("fork")
    with ctx.Pool(processes=workers, initializer=init_worker, initargs=(init_payload,)) as pool:
        for i, out in enumerate(pool.imap_unordered(fn, jobs, chunksize=1)):
            yield i, out


def compact_row(r):
    keep = (
        "lb",
        "k",
        "jobs",
        "c_jump",
        "c_startseq",
        "c_polished",
        "hit81",
        "pidx",
    )
    return {k: r[k] for k in keep if k in r}


def six_seed_values(stuck_bests: dict[int, float]) -> list[float]:
    vals = []
    for seed in [1, 2, 3, 4, 5, 42]:
        if seed in V3_CLOSED:
            vals.append(float(V3_CLOSED[seed]))
        else:
            vals.append(float(stuck_bests.get(seed, 82.0)))
    return vals


def md_code(s: str) -> str:
    return BT + s + BT


def write_md(payload: dict) -> None:
    lines: list[str] = []

    def a(s: str = "") -> None:
        lines.append(s)

    starts = payload.get("starts") or []
    best = payload.get("best")
    mean6 = payload.get("six_seed_mean")
    a("# Jobset07 protocol residual v4 (mid-band-heavy oracle-free sequence-jump from last remaining 82 seed)")
    a()
    a(f"- Generated: **{payload.get('generated')}** (Asia/Shanghai)")
    a(f"- Finished: **{payload.get('finished')}** (Asia/Shanghai)")
    a("- Script: " + md_code("scripts/fjsp_agv_j07_protocol_residual_v4.py"))
    a("- Instance: Jobset07+Layout1")
    a("- Starts: the last LNS v4.1 protocol residual elite still at **82** after residual v3 (seed 2)")
    a("- Seed 1 (v4.1 Exact **81**), residual-v1 Exact-81 (seeds 3, 42), residual-v2 Exact-81 (seed 4), and residual-v3 Exact-81 (seed 5) chromosomes were **not** used as a start, warm start, or guide")
    a("- Exact/CP / hit81 / path-GRASP / residual-v1 / residual-v2 / residual-v3 81 chromosomes: **not loaded, not seeded, not used as a search oracle, warm start, or Hamming/Kendall-tau target**")
    a("- Operator: J08 seqjump-style large-neighborhood sequence-jump on a larger, re-seeded stratified sample of atomic **3-5 job** joint-path_map_lb remaps; polish top-jump + k/LB diversity + mid-band jump 85-110 + k=4 jump 86-100 oversample, heavier SA/ILS + AGV k-flips")
    a(f"- Jump-screen target maps / start: **{payload.get('target_maps')}**; workers: **{payload.get('workers')}**")
    a(f"- Overall **best {best}** / Exact-hit starts **{payload.get('n_hit_starts')}/{payload.get('n_starts')}** / reached 81: **{payload.get('reached_81')}**")
    a(f"- Starts improved vs their incumbent: **{payload.get('n_improved')}/{payload.get('n_starts')}**")
    a(f"- Six-seed mean (v3-closed 1/3/4/5/42 = 81 + residual-v4 seed-2 best): **{mean6:.4f}** vs residual v3 **{V3_MEAN}** vs published v4.1 **{V41_PUBLISHED_MEAN}** vs residual v2 **{V2_MEAN}** vs residual v1 **{V1_MEAN}** (improved vs v3: **{payload.get('improved_vs_v3')}**)")
    a("- PDF rebuild: **no**. Table II **not** rewritten.")
    a(f"- Wall: {payload.get('wall_s'):.2f}s")
    a(f"- Workers: {payload.get('workers')}")
    a()
    a("## Headline")
    a()
    hit_word = "hit" if payload.get("reached_81") else "did not hit"
    a(
        f"Mid-band-heavy sequence-jump from the last v3-stuck **82** seed {hit_word} Exact **81** "
        f"(pure-meta, no CP seed, no v1/v2/v3 81 chrom inject). best **{best}**, "
        f"Exact-hit starts **{payload.get('n_hit_starts')}/{payload.get('n_starts')}**, "
        f"six-seed mean **{mean6:.4f}** vs residual v3 **{V3_MEAN}**."
    )
    a()
    a("## Per-start results")
    a()
    a("| tag | start Cmax | best | mean polished | Exact-hit | <=81 | <=82 | jump best | n maps | wall (s) |")
    a("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for s in starts:
        a(
            f"| {s['tag']} | {s['start_c']} | {s['best']} | {s.get('mean_polished')} | "
            f"{s.get('n_hit81')} | {s.get('n_le81')} | {s.get('n_le82')} | "
            f"{s.get('jump_best')} | {s.get('n_jump_screened')} | {s.get('wall_s'):.1f} |"
        )
    for s in starts:
        a()
        a(f"### {s['tag']} (start {s['start_c']})")
        a()
        a(f"- Start file: {md_code(s['start_chrom'])} (decoded **{s['start_c']}**)")
        a(f"- Collected **{s.get('n_collected')}** maps (tau={s.get('tau')}); jump-screened **{s.get('n_jump_screened')}**; polished **{s.get('n_polished')}**")
        js = s.get("jump_le") or {}
        a(
            f"- Jump-screen best **{s.get('jump_best')}**; "
            f"n<=81/82/84/86/90/95 = "
            f"{js.get('81', 0)}/{js.get('82', 0)}/{js.get('84', 0)}/"
            f"{js.get('86', 0)}/{js.get('90', 0)}/{js.get('95', 0)}"
        )
        a(
            f"- Start-seq screen of the same sample best **{s.get('startseq_best')}** "
            f"(for diagnosis; not used as a hard filter)"
        )
        a(
            f"- Polish best **{s['best']}**, mean **{s.get('mean_polished')}**, "
            f"Exact-hit **{s.get('n_hit81')}**, <=81 **{s.get('n_le81')}**, <=82 **{s.get('n_le82')}**"
        )
        a(f"- Improved vs start: **{s.get('improved')}**")
        a(f"- Seed sequences used: **{s.get('n_seed_seqs')}** (five protocol 82 starts, unique)")
        top = s.get("top") or []
        if top:
            a()
            a("| rank | k | jobs changed | LB | jump | start-seq | polished | hit81 |")
            a("|---:|---:|---|---:|---:|---:|---:|---|")
            for i, r in enumerate(top[:10], 1):
                a(
                    f"| {i} | {r.get('k')} | {r.get('jobs')} | {r.get('lb')} | "
                    f"{r.get('c_jump')} | {r.get('c_startseq')} | {r.get('c_polished')} | "
                    f"{r.get('hit81')} |"
                )
    a()
    a("## Six-seed protocol mean")
    a()
    a(f"- Published v4.1 six-seed mean: **{V41_PUBLISHED_MEAN}** (Exact-hit 1/6)")
    a("- After residual v1: **81.5000** (Exact-hit 3/6; seeds 1/3/42 = 81; seeds 2/4/5 = 82)")
    a("- After residual v2: **81.3333** (Exact-hit 4/6; seeds 1/3/4/42 = 81; seeds 2/5 = 82)")
    vals = payload.get("six_seed_values") or []
    a("- After residual v3: **81.1667** (Exact-hit 5/6; seeds 1/3/4/5/42 = 81; seed 2 = 82)")
    a(f"- After this residual v4 run: **{mean6:.4f}** (values **{vals}**; seeds 1/3/4/5/42 untouched here)")
    a(f"- Stuck seeds that reached Exact 81 in v4: **{payload.get('n_hit_starts')}/{payload.get('n_starts')}**")
    a()
    a("## Verdict")
    a()
    a(
        f"{payload.get('n_hit_starts')}/{payload.get('n_starts')} stuck seeds reached Exact 81. "
        f"Six-seed mean (including untouched seeds 1/3/4/5/42 = 81) is **{mean6:.4f}**. "
        "Table II frozen. PDF **no**."
    )
    a()
    a("## Honesty")
    a()
    a("- Pure-meta, Exact-oracle-free. Exact/CP 81, hit81-v1, hitrate-v2, path-GRASP 81, residual-v1 81, residual-v2 81, and residual-v3 81 chromosomes were not read during search, were not transplanted, and were not used to rank or prune maps or sequences.")
    a("- Start is the published v4.1 residual 82 chromosome recovered in v1 (" + md_code("results/_j07_v41_s2_82_chrom.json") + "), re-decoded to **82**.")
    a("- Jump seed sequences are the five residual *82* starts (seeds 2/3/4/5/42). The post-v1/v2/v3 Exact-81 sequences of seeds 3/4/5/42 were not used.")
    a("- Sequence-jump: remaps are *not* filtered by the start-sequence screen; large-neighborhood sequence moves + SA/ILS may leave the start-sequence basin.")
    a("- Table II frozen. PDF **no** (this run does not rebuild the submission PDF).")
    a("- No EasyChair submit. No PR #1 merge. No AutoDL. Box-only.")
    a("- Self reimplementation; not Han official. Exact Jobset07 OPTIMAL 81 (Bilge Layout1).")
    a()
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_one_start(start_path: Path, tag: str, workers: int, target_maps: int) -> dict:
    t_all = time.perf_counter()
    inst = load_nsga_instance(BILGE, JOBSET, LAYOUT)
    assert_start_allowed(start_path)
    start_ch, start_meta = load_chrom(start_path)
    start_c = eval_c(inst, start_ch)
    log(f"=== start {tag} path={start_path} meta={start_meta} decoded={start_c} {mem_tag()} ===")
    if abs(start_c - 82.0) > 1e-9:
        raise SystemExit(f"{tag}: start decoded {start_c}, expected 82")
    incumbent = float(start_c)
    seed_seqs = load_protocol_82_seqs(tuple(start_ch.op_sequence))
    log(f"seed sequences: {len(seed_seqs)} unique protocol-82 seqs")

    base_map = {
        job.job_id: tuple(start_ch.machine_assign[op.global_index] for op in job.operations)
        for job in inst.jobs
    }
    jids = [j.job_id for j in inst.jobs]
    tables = build_tables(inst, base_map)

    log("=== hist pass (atomic 3-5 job joint LB) ===")
    hist_res = hist_and_optionally_collect(inst, jids, tables, ks=KS, collect_tau=None)
    hist_all = {int(x): c for x, c in hist_res["hist"]["all"].items()}
    tau, cum_at = choose_tau(hist_res["hist"]["all"], DECODE_CAP)
    if tau is None:
        tau = min(hist_all)
    log(
        f"tau={tau} cum={cum_at.get(tau, 0)} best_lb={hist_res['best_lb']} "
        f"n_total={hist_res['n_total']} wall={hist_res['wall_s']:.2f}s"
    )

    log("=== collect pass ===")
    col_res = hist_and_optionally_collect(
        inst, jids, tables, ks=KS, collect_tau=tau, collect_cap=DECODE_CAP
    )
    collected = col_res["collected"]
    log(f"collected {len(collected)} wall={col_res['wall_s']:.2f}s")

    rng_sample = random.Random(SAMPLE_RNG_OFFSET + sum(start_ch.op_sequence) % 997)
    sample = stratified_sample(collected, target_maps, rng_sample, tables["base_pidx"], jids)
    n_collected = len(collected)
    del collected
    recs = [{"lb": lb if lb is not None else None, "pidx": list(pidx)} for lb, pidx in sample]
    log(f"jump-screen sample {len(recs)} (target {target_maps})")

    payload_init = {
        "start_path": str(start_path),
        "seed_seqs": [list(s) for s in seed_seqs],
        "incumbent": incumbent,
    }
    t_js = time.perf_counter()
    jobs_js = [(rec, 30011 + i * 13) for i, rec in enumerate(recs)]
    jump_rows = []
    log(f"=== jump-screen {len(jobs_js)} maps (workers={workers}) {mem_tag()} ===")
    for i, out in iter_mapped(jump_one, jobs_js, workers, payload_init):
        jump_rows.append(out)
        if (i + 1) % 2000 == 0 or out["c_jump"] <= EXACT_TARGET + 1e-9:
            log(f"  jump {i+1}/{len(jobs_js)} best_so_far={min(r['c_jump'] for r in jump_rows)} last={out['c_jump']}")
    jump_wall = time.perf_counter() - t_js
    jump_rows.sort(key=lambda r: (r["c_jump"], r["lb"] if r["lb"] is not None else 1e9))
    cj = [r["c_jump"] for r in jump_rows]
    cs = [r["c_startseq"] for r in jump_rows]
    jump_le = {
        str(t): sum(1 for c in cj if c <= t + 1e-9) for t in (81, 82, 84, 86, 90, 95, 100)
    }
    jump_best = float(min(cj) if cj else 1e18)
    startseq_best = float(min(cs) if cs else 1e18)
    log(f"jump-screen best={jump_best} startseq_best={startseq_best} le={jump_le} wall={jump_wall:.1f}s")

    chosen = []
    seen = set()
    for r in jump_rows:
        key = tuple(r["pidx"])
        if key in seen:
            continue
        if len(chosen) >= TOP_BY_JUMP:
            break
        chosen.append(r)
        seen.add(key)
    by_band: dict = {}
    for r in jump_rows:
        key = tuple(r["pidx"])
        if key in seen:
            continue
        band = (int(r.get("k") or 0), int(r["lb"]) if r.get("lb") is not None else -1)
        by_band.setdefault(band, []).append(r)
    extra = []
    for rows in by_band.values():
        rows = sorted(rows, key=lambda r: r["c_jump"])
        extra.append(rows[0])
    extra.sort(key=lambda r: (r["c_jump"], r["lb"] if r["lb"] is not None else 1e9))
    for r in extra:
        if len(chosen) >= TOP_BY_JUMP + TOP_BY_LB_DIVERSITY:
            break
        key = tuple(r["pidx"])
        if key in seen:
            continue
        chosen.append(r)
        seen.add(key)

    # Mid-band slice: seed-4 v2 hit Exact from jump 90 / start-seq 114, not from
    # jump-82 elites. Prefer lower LB among 85 < c_jump <= 110, with k diversity.
    mid_cap = TOP_BY_JUMP + TOP_BY_LB_DIVERSITY + TOP_BY_MID_BAND
    mid = []
    mid_bands: dict = {}
    for r in jump_rows:
        key = tuple(r["pidx"])
        if key in seen:
            continue
        cjv = float(r["c_jump"])
        if cjv <= MID_JUMP_LO + 1e-9 or cjv > MID_JUMP_HI + 1e-9:
            continue
        band = (int(r.get("k") or 0), int(r["lb"]) if r.get("lb") is not None else -1)
        mid_bands.setdefault(band, []).append(r)
        mid.append(r)
    mid_pref = []
    for rows in mid_bands.values():
        rows = sorted(rows, key=lambda r: (r["c_jump"], r["lb"] if r["lb"] is not None else 1e9))
        mid_pref.append(rows[0])
    mid_pref.sort(key=lambda r: (r["lb"] if r["lb"] is not None else 1e9, r["c_jump"]))
    mid_pref_keys = {tuple(x["pidx"]) for x in mid_pref}
    mid_rest = [
        r for r in sorted(mid, key=lambda r: (r["lb"] if r["lb"] is not None else 1e9, r["c_jump"]))
        if tuple(r["pidx"]) not in mid_pref_keys
    ]
    for r in mid_pref + mid_rest:
        if len(chosen) >= mid_cap:
            break
        key = tuple(r["pidx"])
        if key in seen:
            continue
        chosen.append(r)
        seen.add(key)

    # k=4 mid-band oversample: v2 seed 4 and v3 seed 5 both closed Exact
    # from a k=4 jump in 88-90. This is sibling-operator transfer, not an
    # Exact-chromosome inject.
    k4_cap = mid_cap + TOP_BY_K4_MID
    k4 = []
    for r in jump_rows:
        key = tuple(r["pidx"])
        if key in seen:
            continue
        if int(r.get("k") or 0) != 4:
            continue
        cjv = float(r["c_jump"])
        if cjv < K4_JUMP_LO - 1e-9 or cjv > K4_JUMP_HI + 1e-9:
            continue
        k4.append(r)
    k4.sort(key=lambda r: (r["lb"] if r["lb"] is not None else 1e9, r["c_jump"]))
    n_k4_added = 0
    for r in k4:
        if len(chosen) >= k4_cap:
            break
        key = tuple(r["pidx"])
        if key in seen:
            continue
        chosen.append(r)
        seen.add(key)
        n_k4_added += 1
    log(
        f"polish pool {len(chosen)} "
        f"(jump-top+div+midband cap {mid_cap}; mid candidates {len(mid)}; "
        f"k4 mid 86-100 added {n_k4_added}/{len(k4)} cap {k4_cap})"
    )

    t_po = time.perf_counter()
    jobs_po = [
        (rec, 90011 + i * 17, HEAVY_BUDGET, HEAVY_RESTARTS) for i, rec in enumerate(chosen)
    ]
    polished = []
    log(f"=== polish {len(jobs_po)} maps budget={HEAVY_BUDGET} restarts={HEAVY_RESTARTS} ===")
    early_stop = False
    for i, out in iter_mapped(polish_one, jobs_po, workers, payload_init):
        polished.append(out)
        if out["hit81"] or out["c_polished"] + 1e-9 < incumbent or (i + 1) % 20 == 0:
            log(
                f"  polish {i+1}/{len(jobs_po)} c={out['c_polished']} "
                f"jump={out.get('c_jump')} lb={out.get('lb')} hit81={out['hit81']}"
            )
        if out["hit81"]:
            ver = eval_c(
                inst,
                Chromosome(tuple(out["seq"]), tuple(out["mach"]), tuple(out["agv"])),
            )
            if ver <= EXACT_TARGET + 1e-9:
                log(f"early stop: re-decoded Exact {ver} at polish {i+1}/{len(jobs_po)}")
                early_stop = True
                break
    if early_stop and workers > 1:
        log("early-stop: remaining pool workers will terminate with the pool")
    polish_wall = time.perf_counter() - t_po
    by = {}
    for r in polished:
        key = tuple(r["pidx"])
        if key not in by or r["c_polished"] < by[key]["c_polished"]:
            by[key] = r
    merged = sorted(by.values(), key=lambda r: (r["c_polished"], r.get("c_jump") or 1e9))

    start_chrom = chrom_to_dict(
        start_c, start_ch.op_sequence, start_ch.machine_assign, start_ch.agv_assign
    )
    if merged:
        best = float(merged[0]["c_polished"])
        mean = float(sum(r["c_polished"] for r in merged) / len(merged))
        hits = int(sum(1 for r in merged if r["hit81"]))
        n_le81 = int(sum(1 for r in merged if r["c_polished"] <= 81 + 1e-9))
        n_le82 = int(sum(1 for r in merged if r["c_polished"] <= 82 + 1e-9))
        best_row = merged[0]
        best_chrom = chrom_to_dict(best, best_row["seq"], best_row["mach"], best_row["agv"])
    else:
        best, mean, hits, n_le81, n_le82 = start_c, start_c, 0, 0, 1
        best_chrom = start_chrom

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
        if abs(ver - best) > 1e-9:
            raise SystemExit(f"best chrom failed re-decode: {ver} vs {best}")

    wall = time.perf_counter() - t_all
    rel = str(start_path.relative_to(ROOT)) if start_path.is_relative_to(ROOT) else str(start_path)
    return {
        "tag": tag,
        "start_chrom": rel,
        "start_c": float(start_c),
        "best": float(best),
        "mean_polished": mean,
        "n_hit81": hits,
        "n_le81": n_le81,
        "n_le82": n_le82,
        "improved": bool(best + 1e-9 < start_c),
        "reached_81": reached,
        "tau": int(tau),
        "n_collected": n_collected,
        "n_jump_screened": len(jump_rows),
        "n_polished": len(merged),
        "jump_best": jump_best,
        "startseq_best": startseq_best,
        "jump_le": jump_le,
        "jump_wall_s": jump_wall,
        "polish_wall_s": polish_wall,
        "wall_s": wall,
        "n_seed_seqs": len(seed_seqs),
        "best_chrom": best_chrom,
        "top": [compact_row(r) for r in merged[:10]],
        "mem_end": mem_tag(),
        "hist_n_total": {str(k): int(v) for k, v in hist_res["n_total"].items()},
        "best_lb": {str(k): float(v) for k, v in hist_res["best_lb"].items()},
    }


def checkpoint(payload: dict) -> None:
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    try:
        write_md(payload)
    except Exception as exc:
        log(f"write_md failed (JSON already written): {type(exc).__name__}: {exc}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=WORKERS_DEFAULT)
    ap.add_argument("--maps", type=int, default=TARGET_MAPS_DEFAULT)
    args = ap.parse_args()
    workers = max(1, min(2, int(args.workers)))
    avail = mem_avail_gb()
    if workers >= 2 and (not math.isfinite(avail) or avail < 4.0):
        log(f"forcing workers 2 -> 1 because avail={avail:.2f}GiB < 4.0")
        workers = 1
    target_maps = max(2000, int(args.maps))

    PID_PATH.write_text(str(os.getpid()) + "\n", encoding="utf-8")
    open_log()
    generated = _now()
    t0 = time.perf_counter()
    log(f"=== J07 protocol residual v4 start {generated} workers={workers} maps={target_maps} {mem_tag()} ===")

    inst = load_nsga_instance(BILGE, JOBSET, LAYOUT)
    starts: list[tuple[str, Path]] = []
    for seed in STUCK_SEEDS:
        path = residual_chrom_path(seed)
        if not path.is_file():
            raise SystemExit(f"missing start chrom {path}")
        assert_start_allowed(path)
        ch, meta = load_chrom(path)
        decoded = eval_c(inst, ch)
        if abs(decoded - 82.0) > 1e-9 or abs(meta - 82.0) > 1e-9:
            raise SystemExit(f"{path} meta={meta} decoded={decoded} != 82")
        tag = f"protocol-v41-seed{seed}-82"
        starts.append((tag, path))
        log(f"reuse start {tag} {path} decoded={decoded}")

    results = []
    stuck_bests: dict[int, float] = {s: 82.0 for s in STUCK_SEEDS}
    overall_chrom = None
    payload = {
        "generated": generated,
        "finished": None,
        "script": "scripts/fjsp_agv_j07_protocol_residual_v4.py",
        "workers": workers,
        "target_maps": target_maps,
        "starts": results,
        "best": 82.0,
        "n_starts": len(starts),
        "n_hit_starts": 0,
        "n_improved": 0,
        "reached_81": False,
        "six_seed_values": six_seed_values(stuck_bests),
        "six_seed_mean": float(sum(six_seed_values(stuck_bests)) / 6.0),
        "improved_vs_v1": False,
        "improved_vs_v2": False,
        "improved_vs_v3": False,
        "wall_s": 0.0,
        "honesty": {
            "exact_oracle": False,
            "used_v1_81_chroms": False,
            "used_v2_81_chroms": False,
            "used_seed1": False,
            "table_ii_frozen": True,
            "pdf_rebuild": False,
        },
    }

    try:
        for tag, path in starts:
            log(f"\n########## {tag} ##########")
            one = run_one_start(path, tag, workers=workers, target_maps=target_maps)
            results.append(one)
            seed = int(tag.split("seed")[1].split("-")[0])
            stuck_bests[seed] = float(one["best"])
            if one["reached_81"] or overall_chrom is None or one["best"] + 1e-9 < float(payload["best"]):
                overall_chrom = one["best_chrom"]
            vals = six_seed_values(stuck_bests)
            mean6 = float(sum(vals) / 6.0)
            payload.update(
                {
                    "finished": _now(),
                    "starts": results,
                    "best": float(min(r["best"] for r in results)),
                    "n_hit_starts": int(sum(1 for r in results if r["reached_81"])),
                    "n_improved": int(sum(1 for r in results if r["improved"])),
                    "reached_81": any(r["reached_81"] for r in results),
                    "six_seed_values": vals,
                    "six_seed_mean": mean6,
                    "improved_vs_v1": bool(mean6 + 1e-12 < V1_MEAN),
                "improved_vs_v2": bool(mean6 + 1e-12 < V2_MEAN),
                "improved_vs_v3": bool(mean6 + 1e-12 < V3_MEAN),
                    "wall_s": time.perf_counter() - t0,
                    "stuck_bests": {str(k): v for k, v in stuck_bests.items()},
                }
            )
            if overall_chrom is not None:
                OUT_BEST.write_text(json.dumps(overall_chrom, indent=2) + "\n", encoding="utf-8")
            checkpoint(payload)
            log(
                f"checkpoint {tag}: best={one['best']} six-seed mean={mean6:.4f} "
                f"wall={payload['wall_s']:.1f}s"
            )
    finally:
        vals = six_seed_values(stuck_bests)
        mean6 = float(sum(vals) / 6.0)
        payload.update(
            {
                "finished": _now(),
                "starts": results,
                "best": float(min((r["best"] for r in results), default=82.0)),
                "n_starts": len(starts),
                "n_hit_starts": int(sum(1 for r in results if r.get("reached_81"))),
                "n_improved": int(sum(1 for r in results if r.get("improved"))),
                "reached_81": any(r.get("reached_81") for r in results),
                "six_seed_values": vals,
                "six_seed_mean": mean6,
                "improved_vs_v1": bool(mean6 + 1e-12 < V1_MEAN),
                "improved_vs_v2": bool(mean6 + 1e-12 < V2_MEAN),
                "improved_vs_v3": bool(mean6 + 1e-12 < V3_MEAN),
                "wall_s": time.perf_counter() - t0,
                "stuck_bests": {str(k): v for k, v in stuck_bests.items()},
            }
        )
        if overall_chrom is not None:
            OUT_BEST.write_text(json.dumps(overall_chrom, indent=2) + "\n", encoding="utf-8")
        checkpoint(payload)
        log(
            f"=== J07 protocol residual v4 done {payload['finished']} "
            f"best={payload['best']} mean6={mean6:.4f} "
            f"hit={payload['n_hit_starts']}/{len(results)} wall={payload['wall_s']:.1f}s ==="
        )
        close_log()
        try:
            PID_PATH.unlink(missing_ok=True)
        except Exception:
            pass


if __name__ == "__main__":
    main()
