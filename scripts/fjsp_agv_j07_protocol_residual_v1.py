#!/usr/bin/env python3
"""Jobset07 protocol residual v1: Exact-oracle-free sequence-preserving atomic
3–5 job joint-path_map_lb corridor, starting from the five LNS v4.1 seeds
still at Cmax 82 (seeds 2, 3, 4, 5, 42). Push toward Exact 81, to improve the
six-seed v4.1 mean 81.83 (seed 1 already Exact 81 is left untouched).

Why a strict J08 joint-corridor-v3 copy is appropriate on J07: Jobset07+Layout1
has 8 jobs / 19 ops (J08 is 6 jobs / 20 ops). The same k=3–5 atomic joint
remap enumerates fewer alternative maps than J08 (~25.8M vs ~562M), so the
operator is a literal adaptation, not a reduced +1 variant.

Honesty: the official v4.1 JSON stores Cmax only, not chromosomes. Residual
start chromosomes are recovered by re-running the same LNS3 + v4.1 polish
pipeline (same seeds, same budgets) and are kept only if they re-decode to 82
and match the published per-seed v4.1 Cmax. Seed 1 (Exact 81), CP/Exact
chromosomes, and any Hamming/Kendall-τ target toward Exact 81 are never
loaded, seeded, or used as a search oracle, warm start, or guide. Joint remaps
are ranked only by the simultaneous path_map_lb. Sequence-preserving LS uses
each *start* sequence.

Table II frozen. PDF not rebuilt. No EasyChair / no PR #1 / no AutoDL / box-only.
"""
from __future__ import annotations

import argparse
import json
import random
import statistics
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

from fjsp_agv.decoder import Chromosome, decode
from fjsp_agv.instance import load_nsga_instance
from fjsp_agv.lns_v3 import LNS3Config, run_lns_v3
from fjsp_agv.lns_v4 import greedy_agv, polish_both

from fjsp_agv_j08_joint_corridor_v1 import (  # noqa: E402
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
JOBSET = "Jobset07"
LAYOUT = "Layout1"
EXACT_TARGET = 81.0
V41_SEED1_CMAX = 81.0  # untouched; not a residual start
V41_SIX_SEED_MEAN = 81.8333
RESIDUAL_SEEDS = [2, 3, 4, 5, 42]
PUBLISHED_V41 = {1: 81.0, 2: 82.0, 3: 82.0, 4: 82.0, 5: 82.0, 42: 82.0}

OUT_JSON = ROOT / "results/fjsp-agv-j07-protocol-residual-v1.json"
OUT_MD = ROOT / "results/fjsp-agv-j07-protocol-residual-v1.md"
OUT_BEST = ROOT / "results/_j07_protocol_residual_v1_best.json"
ELITES_JSON = ROOT / "results/_j07_v41_protocol_residual_elites_v1.json"

# Same oracle-free caps as J08 joint-corridor-v2/v3, with a J07-scaled polish cut:
# residual starts are 82; margin +18 is in the same family as v2's 95→110, and is
# not taken from any Exact-map screen.
DECODE_CAP = 2_000_000
POLISH_CMAX_CUT = 100.0
POLISH_CAP = 2500
SEQ_BUDGET = 800
TOP_EXTRA_N = 40
TOP_EXTRA_SEEDS = 8
TOP_SEQ_BUDGET = 2000
WORKERS = 2
KS = (3, 4, 5)

FORBIDDEN = {
    ROOT / "results/_j07_hit81_chrom_v1.json",
    ROOT / "results/_j07_hitrate_v2_chrom.json",
    ROOT / "results/_j07_pathgrasp_v1_chrom.json",
}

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
_INCUMBENT = 82.0


def _now() -> str:
    return datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S %Z")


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


def _as_chrom(obj) -> Chromosome:
    if isinstance(obj, Chromosome):
        return obj
    return Chromosome(tuple(obj.op_sequence), tuple(obj.machine_assign), tuple(obj.agv_assign))


def recover_v41_residual(seed: int, inst) -> dict:
    """Re-run official v4.1 pipeline for one residual seed; keep only Cmax 82."""
    published = PUBLISHED_V41[seed]
    if abs(published - 82.0) > 1e-9:
        raise SystemExit(f"seed {seed} is not a residual 82 start (published {published})")
    t0 = time.perf_counter()
    v3 = run_lns_v3(
        inst,
        LNS3Config(
            seed=seed,
            max_evaluations=110000,
            v2_budget=40000,
            v1_budget=10000,
            ga_warmstart=True,
            warm_pop=50,
            warm_gen=80,
        ),
    )
    both = polish_both(inst, v3.best, seed, budget=30000)
    ch41, c41, u41 = both["v41"]
    # Elitist vs this-run LNS3, same as scripts/fjsp_agv_lns_v41_multiseed.py
    if c41 > v3.best_cmax + 1e-12:
        ch41, c41 = v3.best, float(v3.best_cmax)
    ch41 = _as_chrom(ch41)
    decoded = eval_c(inst, ch41)
    wall = time.perf_counter() - t0
    rec = {
        "seed": seed,
        "lns3_cmax": float(v3.best_cmax),
        "v41_cmax": float(c41),
        "decoded_cmax": float(decoded),
        "published_v41_cmax": published,
        "v41_polish_evals": int(u41),
        "wall_s": round(wall, 4),
        "match_published_82": bool(
            abs(c41 - 82.0) < 1e-9 and abs(decoded - 82.0) < 1e-9 and abs(c41 - published) < 1e-9
        ),
        "chrom": chrom_to_dict(decoded, ch41.op_sequence, ch41.machine_assign, ch41.agv_assign),
    }
    rec["chrom"]["source"] = "re-run of scripts/fjsp_agv_lns_v41_multiseed.py Jobset07+Layout1"
    rec["chrom"]["seed"] = seed
    rec["chrom"]["method"] = "lns_v41"
    rec["chrom"]["note"] = (
        "J07 v4.1 protocol residual elite (published Cmax 82). "
        "Not seed-1 Exact 81 / not CP / not hit81 / not path-GRASP 81."
    )
    return rec


def extract_residual_starts(inst) -> list[tuple[str, Path]]:
    """Recover or reuse the five residual 82 chromosomes. Never touch seed 1."""
    starts: list[tuple[str, Path]] = []
    elite_rows = []
    for seed in RESIDUAL_SEEDS:
        path = residual_chrom_path(seed)
        tag = f"protocol-v41-seed{seed}-82"
        reused = False
        if path.is_file():
            ch, meta = load_chrom(path)
            decoded = eval_c(inst, ch)
            if abs(decoded - 82.0) < 1e-9 and abs(meta - 82.0) < 1e-9:
                print(f"reuse start {tag} {path} decoded={decoded}", flush=True)
                starts.append((tag, path))
                elite_rows.append(
                    {
                        "seed": seed,
                        "reused": True,
                        "path": str(path.relative_to(ROOT)),
                        "decoded_cmax": float(decoded),
                        "meta_cmax": float(meta),
                    }
                )
                reused = True
            else:
                print(
                    f"existing {path} meta={meta} decoded={decoded} != 82; re-extracting",
                    flush=True,
                )
        if reused:
            continue
        print(f"=== recover v4.1 residual seed={seed} ===", flush=True)
        rec = recover_v41_residual(seed, inst)
        print(
            f"seed={seed} LNS3={rec['lns3_cmax']} v41={rec['v41_cmax']} "
            f"decoded={rec['decoded_cmax']} published=82 match={rec['match_published_82']} "
            f"wall={rec['wall_s']:.2f}s",
            flush=True,
        )
        if not rec["match_published_82"]:
            raise SystemExit(
                f"v4.1 re-run for Jobset07 seed {seed} did not reproduce published Cmax 82 "
                f"(v41={rec['v41_cmax']}, decoded={rec['decoded_cmax']}). "
                "Refusing to start the corridor from a mismatched chromosome."
            )
        # Refuse accidental identity with a known Exact-81 dump
        for forb in FORBIDDEN:
            if not forb.is_file():
                continue
            fd = json.loads(forb.read_text())
            if (
                list(rec["chrom"]["op_sequence"]) == list(fd.get("op_sequence", []))
                and list(rec["chrom"]["machine_assign"]) == list(fd.get("machine_assign", []))
                and list(rec["chrom"]["agv_assign"]) == list(fd.get("agv_assign", []))
            ):
                raise SystemExit(f"refusing recovered chrom identical to forbidden {forb}")
        path.write_text(json.dumps(rec["chrom"], indent=2) + "\n", encoding="utf-8")
        starts.append((tag, path))
        elite_rows.append(
            {
                "seed": seed,
                "reused": False,
                "path": str(path.relative_to(ROOT)),
                "lns3_cmax": rec["lns3_cmax"],
                "v41_cmax": rec["v41_cmax"],
                "decoded_cmax": rec["decoded_cmax"],
                "v41_polish_evals": rec["v41_polish_evals"],
                "wall_s": rec["wall_s"],
            }
        )
    ELITES_JSON.write_text(
        json.dumps(
            {
                "generated": _now(),
                "jobset": JOBSET,
                "layout": LAYOUT,
                "residual_seeds": RESIDUAL_SEEDS,
                "note": "Seed 1 (Exact 81) was not recovered or written.",
                "rows": elite_rows,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return starts


def seq_ls(inst, mach, start_seq, start_agv, rng, budget=800, heavy_agv=False, incumbent=82.0):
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
    hit_exact_at = 0 if best_c <= EXACT_TARGET + 1e-9 else None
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
            if best_c <= EXACT_TARGET + 1e-9 and hit_exact_at is None:
                hit_exact_at = used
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
                if best_c <= EXACT_TARGET + 1e-9 and hit_exact_at is None:
                    hit_exact_at = used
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
        if best_c <= EXACT_TARGET + 1e-9 and hit_exact_at is None:
            hit_exact_at = used
    return {
        "best": float(best_c),
        "seq": list(best_seq),
        "agv": list(best_agv),
        "used": used,
        "agv_used": u_agv,
        "hit_exact_at": hit_exact_at,
    }


def init_worker(start_path: str, incumbent: float):
    global _INST, _SEQ0, _AGV0, _POOLS, _OP_SLOTS, _PATH_MACHS
    global _BASE_PIDX, _BASE_MACH, _JIDS, _INCUMBENT
    inst = load_nsga_instance(BILGE, JOBSET, LAYOUT)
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
    out["hit81"] = bool(res["best"] <= EXACT_TARGET + 1e-9)
    out["hit_exact_at"] = res["hit_exact_at"]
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
    inst = load_nsga_instance(BILGE, JOBSET, LAYOUT)
    start_ch, start_meta = load_chrom(start_path)
    start_c = eval_c(inst, start_ch)
    print(f"=== start {tag} path={start_path} meta={start_meta} decoded={start_c} ===", flush=True)
    if abs(start_c - 82.0) > 1e-9:
        raise SystemExit(f"{tag}: start decoded {start_c}, expected 82")
    incumbent = float(start_c)
    base_map = {
        job.job_id: tuple(start_ch.machine_assign[op.global_index] for op in job.operations)
        for job in inst.jobs
    }
    jids = [j.job_id for j in inst.jobs]
    tables = build_tables(inst, base_map)

    print("=== hist pass (atomic 3-5 job joint LB) ===", flush=True)
    hist_res = hist_and_optionally_collect(inst, jids, tables, ks=KS, collect_tau=None)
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
        inst, jids, tables, ks=KS, collect_tau=tau, collect_cap=DECODE_CAP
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
    hist_le100 = dict(sorted(Counter(int(c) for c in cs if c <= 100 + 1e-9).items()))
    screen_stats = {
        "n": len(cs),
        "best": float(min(cs) if cs else 1e18),
        "best_greedy": float(min(cg) if cg else 1e18),
        "best_native": float(min(cn) if cn else 1e18),
        "mean": float(sum(cs) / len(cs)) if cs else None,
        "mean_top1000": float(sum(cs[:1000]) / min(1000, len(cs))) if cs else None,
        "n_le81": sum(1 for c in cs if c <= 81 + 1e-9),
        "n_le82": sum(1 for c in cs if c <= 82 + 1e-9),
        "n_le84": sum(1 for c in cs if c <= 84 + 1e-9),
        "n_le86": sum(1 for c in cs if c <= 86 + 1e-9),
        "n_le90": sum(1 for c in cs if c <= 90 + 1e-9),
        "n_le95": sum(1 for c in cs if c <= 95 + 1e-9),
        "n_le100": sum(1 for c in cs if c <= 100 + 1e-9),
        "hist_le100": {str(k): v for k, v in hist_le100.items()},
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
                if i % 50 == 0 or out["hit81"] or out["c_polished"] + 1e-9 < incumbent:
                    print(
                        f"  polish {i}/{len(jobs1)} c={out['c_polished']} "
                        f"screen={out['c_screen']} lb={out['lb']}",
                        flush=True,
                    )
    polished.sort(key=lambda r: (r["c_polished"], r["c_screen"], r["lb"]))
    first_best = polished[0]["c_polished"] if polished else (screen_stats["best"] if cs else incumbent)
    first_mean = (sum(r["c_polished"] for r in polished) / len(polished)) if polished else None
    first_hits = sum(1 for r in polished if r["hit81"])

    extra_pool = [r for r in polished if r["c_polished"] <= incumbent + 1e-9]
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
                if out["hit81"] or out["c_polished"] + 1e-9 < incumbent or i % 25 == 0:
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
        hits = int(sum(1 for r in merged if r["hit81"]))
        n_le81 = int(sum(1 for r in merged if r["c_polished"] <= 81 + 1e-9))
        n_le82 = int(sum(1 for r in merged if r["c_polished"] <= 82 + 1e-9))
        best_row = merged[0]
        best_chrom = chrom_to_dict(best, best_row["seq"], best_row["mach"], best_row["agv"])
    else:
        best, mean, hits, n_le81, n_le82 = start_c, start_c, 0, 0, 1
        best_chrom = start_chrom
        best_row = None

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
    payload = {
        "tag": tag,
        "generated": datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S CST"),
        "script": "scripts/fjsp_agv_j07_protocol_residual_v1.py",
        "start_chrom": str(start_path.relative_to(ROOT)) if start_path.is_relative_to(ROOT) else str(start_path),
        "start_cmax_verified": start_c,
        "exact_oracle": False,
        "cp_chrom_loaded": False,
        "decode_cap": DECODE_CAP,
        "tau": tau,
        "cum_at_tau": cum,
        "cum_at": {str(k): v for k, v in cum_at.items() if k <= tau + 8},
        "n_total": {str(k): v for k, v in hist_res["n_total"].items()},
        "best_lb": {str(k): v for k, v in hist_res["best_lb"].items()},
        "hist_wall_s": hist_res["wall_s"],
        "collect_wall_s": col_res["wall_s"],
        "n_collected": len(collected),
        "n_maps": len(collected),
        "screen": screen_stats,
        "screen_best": screen_stats["best"],
        "screen_hist": (
            f"{screen_stats['n_le81']}/{screen_stats['n_le82']}/"
            f"{screen_stats['n_le84']}/{screen_stats['n_le86']}/"
            f"{screen_stats['n_le90']}/{screen_stats['n_le95']}/{screen_stats['n_le100']}"
        ),
        "n_polished": n_pol,
        "first_pass_best": first_best,
        "first_pass_mean": first_mean,
        "first_pass_hits": first_hits,
        "n_extra_maps": len(extra_pool),
        "n_extra_traj": len(extra_traj),
        "best": best,
        "mean_polished": mean,
        "hits_81": hits,
        "exact_hit": hits,
        "n_le81": n_le81,
        "n_le82": n_le82,
        "reached_81": reached,
        "improved_vs_start": bool(best + 1e-9 < start_c),
        "wall_s": wall,
        "polish_wall_s": polish_wall,
        "best_chrom": best_chrom,
        "top_rows": [
            {
                "k": r.get("k"),
                "jobs": r.get("jobs"),
                "jobs_changed": r.get("jobs"),
                "lb": r.get("lb"),
                "c_screen": r.get("c_screen"),
                "screen": r.get("c_screen"),
                "c_polished": r.get("c_polished"),
                "polished": r.get("c_polished"),
                "c_greedy": r.get("c_greedy"),
                "c_native": r.get("c_native"),
                "hit81": r.get("hit81"),
            }
            for r in (merged or [])[:20]
        ],
        "top_maps": [
            {
                "k": r.get("k"),
                "jobs_changed": r.get("jobs"),
                "lb": r.get("lb"),
                "screen": r.get("c_screen"),
                "polished": r.get("c_polished"),
                "hit81": r.get("hit81"),
            }
            for r in (merged or [])[:10]
        ],
    }
    print(
        f"DONE {tag} best={best} start={start_c} reached81={reached} "
        f"hits={hits}/{n_pol} n_le81={n_le81} wall={wall:.1f}s",
        flush=True,
    )
    return payload


def six_seed_mean(residual_bests: list[float]) -> float:
    vals = [V41_SEED1_CMAX] + list(residual_bests)
    if len(vals) != 6:
        raise ValueError(f"expected 5 residual bests, got {len(residual_bests)}")
    return float(statistics.mean(vals))


def write_md(payload: dict) -> None:
    starts = payload["starts"]
    overall_best = payload["overall_best"]
    reached = payload["reached_81"]
    lines: list[str] = []
    a = lines.append
    a("# Jobset07 protocol residual v1 (oracle-free joint-corridor from five v4.1 82 seeds)")
    a("")
    a(f"- Generated: **{payload['generated']}** (Asia/Shanghai)")
    a(f"- Finished: **{payload['finished']}** (Asia/Shanghai)")
    a("- Script: `scripts/fjsp_agv_j07_protocol_residual_v1.py`")
    a("- Instance: Jobset07+Layout1")
    a("- Starts: five LNS v4.1 protocol residual elites at **82** (seeds 2, 3, 4, 5, 42)")
    a("- Seed 1 (v4.1 Exact **81**) was **not** used as a start, warm start, or guide")
    a("- Exact/CP / hit81 / path-GRASP 81 chromosomes: **not loaded, not seeded, not used as a search oracle, warm start, or Hamming/Kendall-τ target**")
    a("- Operator: same as J08 joint-corridor-v3 — atomic **3–5 job** joint-`path_map_lb` corridor, **sequence-preserving** (keep the *start* sequence), then start-sequence LS + AGV k≥3 flips")
    a("- J07 vs J08: 8 jobs / 19 ops vs 6 jobs / 20 ops; k=3–5 alternative-map count is **smaller** on J07 (~25.8M vs ~562M), so this is a strict copy, not a reduced +1 variant")
    a(f"- Decode cap: {DECODE_CAP} lowest-LB maps; polish cut Cmax≤{POLISH_CMAX_CUT:.0f} (cap {POLISH_CAP})")
    a(f"- Overall **best {overall_best}** / Exact-hit starts **{payload['n_starts_hit81']}/{payload['n_starts']}** / reached 81: **{reached}**")
    a(f"- Starts improved vs their incumbent: **{payload['n_improved']}/{payload['n_starts']}**")
    a(f"- Six-seed mean (untouched seed 1 = 81 + five residual bests): **{payload['six_seed_mean']:.4f}** vs published v4.1 **{V41_SIX_SEED_MEAN}** (improved: **{payload['six_seed_mean_improved']}**)")
    a(f"- PDF rebuild: **{'yes' if payload.get('pdf_rebuilt') else 'no'}**. Table II **not** rewritten.")
    a(f"- Wall: {payload['wall_s']:.2f}s")
    a(f"- Workers: {payload['workers']}")
    a("")
    a("## Headline")
    a("")
    a(payload["headline"])
    a("")
    a("## Per-start results")
    a("")
    a("| tag | start Cmax | best | mean polished | Exact-hit | ≤81 | ≤82 | τ | maps | wall (s) |")
    a("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for s in starts:
        a(
            f"| {s['tag']} | {s['start_cmax_verified']} | {s['best']} | "
            f"{s.get('mean_polished', '')} | {s.get('hits_81', s.get('exact_hit', ''))} | "
            f"{s.get('n_le81', '')} | {s.get('n_le82', '')} | {s.get('tau', '')} | "
            f"{s.get('n_maps', s.get('n_collected', ''))} | {s.get('wall_s', 0):.1f} |"
        )
    a("")
    for s in starts:
        a(f"### {s['tag']} (start {s['start_cmax_verified']})")
        a("")
        a(f"- Start file: `{s.get('start_chrom', '')}` (decoded **{s['start_cmax_verified']}**)")
        a(f"- τ = **{s.get('tau', '')}** (collected **{s.get('n_maps', s.get('n_collected', ''))}** maps)")
        a(
            f"- Screen best **{s.get('screen_best', (s.get('screen') or {}).get('best', ''))}**; "
            f"n≤81/82/84/86/90/95/100 = {s.get('screen_hist', '')}"
        )
        a(
            f"- Polish best **{s['best']}**, mean **{s.get('mean_polished', '')}**, "
            f"Exact-hit **{s.get('hits_81', '')}**, ≤81 **{s.get('n_le81', '')}**, ≤82 **{s.get('n_le82', '')}**"
        )
        a(f"- Improved vs start: **{s.get('improved_vs_start', '')}**")
        a("")
        top = s.get("top_maps") or s.get("top_rows") or []
        if top:
            a("| rank | k | jobs changed | LB | screen | polished | hit81 |")
            a("|---:|---:|---|---:|---:|---:|---|")
            for i, row in enumerate(top[:10], 1):
                a(
                    f"| {i} | {row.get('k', '')} | {row.get('jobs_changed', row.get('jobs', ''))} | "
                    f"{row.get('lb', '')} | {row.get('screen', row.get('c_screen', ''))} | "
                    f"{row.get('polished', row.get('c_polished', ''))} | {row.get('hit81', '')} |"
                )
            a("")
    a("## Six-seed protocol mean")
    a("")
    a("- Published v4.1 six-seed mean: **81.8333** (Exact-hit 1/6; seed 1 = 81, seeds 2/3/4/5/42 = 82)")
    a(f"- After this residual run: **{payload['six_seed_mean']:.4f}** (seed 1 still 81, not re-searched)")
    a(f"- Residual seeds that reached Exact 81: **{payload['n_starts_hit81']}/{payload['n_starts']}**")
    a("")
    a("## Verdict")
    a("")
    a(payload["verdict"])
    a("")
    a("## Honesty")
    a("")
    a("- Pure-meta, Exact-oracle-free. Exact/CP 81, hit81-v1, hitrate-v2, and path-GRASP 81 chromosomes were not read during search, were not transplanted, and were not used to rank or prune maps.")
    a("- Official `results/fjsp-agv-lns-v41-multiseed.json` has Cmax only; residual starts were recovered by re-running the same LNS3+v4.1 pipeline and kept only after re-decode to **82**.")
    a("- Seed 1 (already Exact 81) was not loaded as a start or guide.")
    a("- Sequence-preserving: remaps keep the *start* sequence for screening; LS mutates that sequence only (no list-schedule / dispatching restarts).")
    a("- Table II frozen. PDF **no** (this run does not rebuild the submission PDF).")
    a("- No EasyChair submit. No PR #1 merge. No AutoDL. Box-only.")
    a("- Self reimplementation; not Han official. Exact Jobset07 OPTIMAL 81 (Bilge Layout1).")
    a("")
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--extract-only", action="store_true")
    args = parser.parse_args()
    global WORKERS
    WORKERS = max(1, int(args.workers))

    inst = load_nsga_instance(BILGE, JOBSET, LAYOUT)
    generated = _now()
    print(
        f"=== J07 protocol residual v1 start {generated} workers={WORKERS} ===",
        flush=True,
    )
    starts = extract_residual_starts(inst)
    for tag, path in starts:
        if not path.is_file():
            raise SystemExit(f"missing start {tag}: {path}")
        if path.resolve() in {p.resolve() for p in FORBIDDEN if p.exists()}:
            raise SystemExit(f"refusing forbidden start {path}")
        raw = json.loads(path.read_text())
        if float(raw.get("cmax", 999)) <= EXACT_TARGET + 1e-9:
            raise SystemExit(f"refusing Exact-81 start {path}")
    if args.extract_only:
        print("extract-only done", flush=True)
        return

    t0 = time.perf_counter()
    results = []
    overall_best = None
    overall_chrom = None
    n_hit = 0
    n_improved = 0
    for tag, path in starts:
        print(f"\n########## {tag} ##########", flush=True)
        one = run_one_start(path, tag)
        results.append(one)
        if one.get("improved_vs_start"):
            n_improved += 1
        if one.get("best") is not None and (overall_best is None or one["best"] + 1e-12 < overall_best):
            overall_best = one["best"]
            overall_chrom = one.get("best_chrom")
        if bool(one.get("reached_81") or (one.get("best") is not None and one["best"] <= EXACT_TARGET + 1e-9)):
            n_hit += 1

    wall = time.perf_counter() - t0
    reached = n_hit > 0
    residual_bests = [float(s["best"]) for s in results]
    mean6 = six_seed_mean(residual_bests)
    mean_improved = bool(mean6 + 1e-12 < V41_SIX_SEED_MEAN)
    if overall_chrom:
        OUT_BEST.write_text(json.dumps(overall_chrom, indent=2) + "\n", encoding="utf-8")

    if reached:
        headline = (
            f"Corridor from the five v4.1 residual **82** seeds hit Exact **81** "
            f"(pure-meta, no CP seed, seed 1 not used). best **{overall_best}**, "
            f"Exact-hit starts **{n_hit}/{len(results)}**, six-seed mean "
            f"**{mean6:.4f}** vs published **{V41_SIX_SEED_MEAN}**."
        )
        verdict = (
            f"{n_hit}/{len(results)} residual seeds reached Exact 81. "
            f"Six-seed mean (including untouched seed 1 = 81) is **{mean6:.4f}**. "
            "Table II frozen. PDF **no**."
        )
    elif n_improved:
        headline = (
            f"Corridor from the five v4.1 residual **82** seeds improved at least one start "
            f"(overall best **{overall_best}**, Exact-hit **0/{len(results)}**). "
            f"Six-seed mean **{mean6:.4f}** vs published **{V41_SIX_SEED_MEAN}**."
        )
        verdict = (
            f"Improved {n_improved}/{len(results)} residual starts (overall best **{overall_best}**) "
            "but did not hit Exact 81. Table II frozen. PDF **no**."
        )
    else:
        headline = (
            f"Corridor from the five v4.1 residual **82** seeds did **not** improve "
            f"the incumbents (best **{overall_best}**, Exact-hit **0/{len(results)}**). "
            f"Six-seed mean remains **{mean6:.4f}**."
        )
        verdict = (
            "No residual close today. Six-seed v4.1 mean stays 81.8333. "
            "Table II frozen. PDF **no**."
        )

    slim = []
    for s in results:
        sc = dict(s)
        for k in list(sc):
            if k in {"maps", "collected", "polished_rows", "all_maps", "hist"}:
                sc.pop(k, None)
        slim.append(sc)

    payload = {
        "generated": generated,
        "finished": _now(),
        "script": "scripts/fjsp_agv_j07_protocol_residual_v1.py",
        "instance": "Jobset07+Layout1",
        "workers": WORKERS,
        "wall_s": wall,
        "n_starts": len(results),
        "n_starts_hit81": n_hit,
        "n_improved": n_improved,
        "overall_best": overall_best,
        "reached_81": reached,
        "residual_bests": residual_bests,
        "six_seed_values": [V41_SEED1_CMAX] + residual_bests,
        "six_seed_mean": mean6,
        "six_seed_mean_published": V41_SIX_SEED_MEAN,
        "six_seed_mean_improved": mean_improved,
        "pdf_rebuilt": False,
        "table_ii_rewritten": False,
        "headline": headline,
        "verdict": verdict,
        "starts": slim,
        "honesty": (
            "Table II not rewritten. PDF not rebuilt. Seed 1 Exact 81 and CP/hit81 "
            "chromosomes were not used during search. Residual starts recovered from a "
            "deterministic v4.1 re-run and verified to re-decode to 82."
        ),
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    write_md(payload)
    print(
        f"=== J07 protocol residual v1 done best={overall_best} hit81={n_hit}/{len(results)} "
        f"improved={n_improved} six_seed_mean={mean6:.4f} wall={wall:.1f}s md={OUT_MD} ===",
        flush=True,
    )


if __name__ == "__main__":
    main()
