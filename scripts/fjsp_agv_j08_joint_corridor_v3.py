#!/usr/bin/env python3
"""J08 joint-corridor v3: same Exact-oracle-free atomic 3-5 job joint-path_map_lb
corridor as v2, but starting from unused path-GRASP 96 elites (seeds 13/23/43),
not the already-tried Table II seed-42 LNS 95 and not the struct-v3 93.

Honesty: the Exact 91 / CP chromosome and the struct-v3 93 chromosome are
never loaded, seeded, or used as a guide, warm start, Hamming target, or
search oracle. Joint remaps are ranked only by the simultaneous path_map_lb.
Sequence-preserving LS uses each *start* sequence.

PDF rebuild only if pure-meta best==91 from a non-93 start. Table II frozen.
No EasyChair / no PR #1 / no Mk01 thrash / no Deroussi Exact / box-only.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import fjsp_agv_j08_joint_corridor_v1 as v1
import fjsp_agv_j08_joint_corridor_v2 as v2

TZ = ZoneInfo("Asia/Shanghai")
OUT_JSON = ROOT / "results/fjsp-agv-j08-joint-corridor-v3.json"
OUT_MD = ROOT / "results/fjsp-agv-j08-joint-corridor-v3.md"
OUT_BEST = ROOT / "results/_j08_joint_corridor_v3_best.json"
LOG = ROOT / "results/_j08_joint_corridor_v3.log"

# Default starts: unused path-GRASP 96 elites (not seed-42 95, not 93/91).
DEFAULT_STARTS = [
    ("pathgrasp-seed13-96", ROOT / "results/_j08_pathgrasp_s13_96_chrom.json"),
    ("pathgrasp-seed23-96", ROOT / "results/_j08_pathgrasp_s23_96_chrom.json"),
    ("pathgrasp-seed43-96", ROOT / "results/_j08_pathgrasp_s43_96_chrom.json"),
]

# Optional v4.1 protocol leftovers (skip seed 42; already tried in v2).
PROTOCOL_STARTS = [
    ("protocol-v41-seed1-102", ROOT / "results/_j08_v41_s1_102_chrom.json"),
    ("protocol-v41-seed2-99", ROOT / "results/_j08_v41_s2_99_chrom.json"),
    ("protocol-v41-seed3-102", ROOT / "results/_j08_v41_s3_102_chrom.json"),
    ("protocol-v41-seed4-100", ROOT / "results/_j08_v41_s4_100_chrom.json"),
    ("protocol-v41-seed5-102", ROOT / "results/_j08_v41_s5_102_chrom.json"),
]

FORBIDDEN = {
    ROOT / "results/_j08_struct_v3_best.json",
    ROOT / "results/_j08_meta93_chrom.json",
}


def _now() -> str:
    return datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S %Z")


def _set_workers(n: int) -> None:
    n = max(1, int(n))
    v1.WORKERS = n
    v2.WORKERS = n


def write_md(payload: dict) -> None:
    a = payload.setdefault("_md_lines", [])
    a.clear()

    def add(line: str = "") -> None:
        a.append(line)

    starts = payload["starts"]
    overall_best = payload["overall_best"]
    reached = payload["reached_91"]
    add("# Jobset08 joint-corridor v3 (oracle-free, from path-GRASP 96 elites)")
    add()
    add(f"- Generated: **{payload['generated']}** (Asia/Shanghai)")
    add("- Script: `scripts/fjsp_agv_j08_joint_corridor_v3.py`")
    add("- Instance: Jobset08+Layout1")
    add("- Default starts: unused path-GRASP **96** elites (seeds 13/23/43 from `results/_j08_pathmap_elite_chroms_v1.json`)")
    add("- Table II seed-42 LNS 95 / struct-v3 93 / Exact 91 chromosomes: **not loaded, not seeded, not used as a search oracle, warm start, or Hamming/Kendall-τ target**")
    add("- Operator: same as v1/v2 — atomic **3–5 job** joint-`path_map_lb` corridor, **sequence-preserving** (keep the *start* sequence), then start-sequence LS + AGV k≥3 flips")
    add(f"- Decode cap: {v1.DECODE_CAP} lowest-LB maps; polish cut Cmax≤{v2.POLISH_CMAX_CUT:.0f} (cap {v2.POLISH_CAP})")
    add(f"- Overall **best {overall_best}** / Exact-hit starts **{payload['n_starts_hit91']}/{payload['n_starts']}** / reached 91: **{reached}**")
    add(f"- Starts improved vs their incumbent: **{payload['n_improved']}/{payload['n_starts']}**")
    add(f"- PDF rebuild: **{'yes' if payload.get('pdf_rebuilt') else 'no'}**. Table II **not** rewritten.")
    add(f"- Wall: {payload['wall_s']:.2f}s")
    add(f"- Workers: {payload['workers']}")
    add()
    add("## Headline")
    add()
    if reached:
        add(
            f"Corridor from path-GRASP 96 elites hit Exact **91** "
            f"(pure-meta, no CP seed, not the v1 93 start). best **{overall_best}**, "
            f"hits **{payload['n_starts_hit91']}/{payload['n_starts']}**."
        )
    elif overall_best + 1e-9 < 96.0:
        add(
            f"Corridor from path-GRASP 96 elites improved the unused 96 starts "
            f"(overall best **{overall_best}**, Exact-hit **0/{payload['n_starts']}**). "
            "The 91 close remains the v1 93-start result (**1/103**)."
        )
    else:
        add(
            f"Corridor from unused path-GRASP **96** elites did **not** improve "
            f"the incumbents (best **{overall_best}**, Exact-hit **0/{payload['n_starts']}**). "
            "The 91 close remains the v1 93-start result (**1/103**)."
        )
    add()
    add("## Per-start results")
    add()
    add("| tag | start Cmax | best | mean polished | Exact-hit | ≤93 | τ | maps | wall (s) |")
    add("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for s in starts:
        add(
            f"| {s['tag']} | {s['start_cmax_verified']} | {s['best']} | "
            f"{s.get('mean_polished', '')} | {s.get('exact_hit', s.get('hits', ''))} | "
            f"{s.get('n_le93', s.get('le93', ''))} | {s.get('tau', '')} | "
            f"{s.get('n_maps', s.get('maps_collected', ''))} | {s.get('wall_s', s.get('wall', 0)):.1f} |"
        )
    add()
    for s in starts:
        add(f"### {s['tag']} (start {s['start_cmax_verified']})")
        add()
        add(f"- Start file: `{s.get('start_chrom', '')}` (decoded **{s['start_cmax_verified']}**)")
        add(f"- τ = **{s.get('tau', '')}** (collected **{s.get('n_maps', s.get('maps_collected', ''))}** maps)")
        add(
            f"- Screen best **{s.get('screen_best', s.get('screen_cmax', ''))}**; "
            f"n≤91/93/95/96/100/110 = {s.get('screen_hist', s.get('n_screen_bands', ''))}"
        )
        add(
            f"- Polish best **{s['best']}**, mean **{s.get('mean_polished', '')}**, "
            f"Exact-hit **{s.get('exact_hit', s.get('hits', ''))}**, ≤93 **{s.get('n_le93', '')}**"
        )
        add(f"- Improved vs start: **{s.get('improved_vs_start', '')}**")
        add()
        top = s.get("top_maps") or s.get("top") or []
        if top:
            add("| rank | k | jobs changed | LB | screen | polished | hit91 |")
            add("|---:|---:|---|---:|---:|---:|---|")
            for i, row in enumerate(top[:10], 1):
                add(
                    f"| {i} | {row.get('k', '')} | {row.get('jobs_changed', row.get('jobs', ''))} | "
                    f"{row.get('lb', '')} | {row.get('screen', row.get('screen_cmax', ''))} | "
                    f"{row.get('polished', row.get('best', ''))} | {row.get('hit91', '')} |"
                )
            add()
    add("## Verdict")
    add()
    if reached:
        add("Protocol/path-GRASP elite close: Exact 91 from a non-93 start. Table II still frozen unless a later wrap rewrites it.")
    elif any(s.get("improved_vs_start") for s in starts):
        add(
            f"Improved at least one unused 96/protocol start (overall best **{overall_best}**). "
            "Leave the published 91 claim as the rare v1 start-from-93 result. Table II frozen. PDF **no**."
        )
    else:
        add("No close from the unused path-GRASP 96 elites today. Leave the published 91 claim as the rare v1 start-from-93 result. Table II frozen. PDF **no**.")
    add()
    add("## Honesty")
    add()
    add("- Pure-meta, Exact-oracle-free. The Exact/CP 91 chromosome and the struct-v3 93 chromosome were not read during search, were not transplanted, and were not used to rank or prune maps.")
    add("- Starts are path-GRASP elites (and optionally v4.1 protocol elites), **not** the struct-v3 93 chromosome used in joint-corridor-v1, and not the already-tried seed-42 LNS 95 start of v2.")
    add("- Sequence-preserving: remaps keep the *start* sequence for screening; LS mutates that sequence only (no list-schedule / dispatching restarts).")
    add("- Table II frozen. PDF only if a non-93 start hits Exact 91.")
    add("- No EasyChair submit. No PR #1 merge. No Mk01 thrash. No Deroussi Exact. No AutoDL. Box-only.")
    add("- Self reimplementation; not Han official. Exact Jobset08 OPTIMAL 91 (Bilge Layout1).")
    add()
    OUT_MD.write_text("\n".join(a) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--also-protocol", action="store_true", help="Also run v4.1 protocol leftovers (seeds 1-5)")
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    _set_workers(args.workers)

    starts = list(DEFAULT_STARTS)
    if args.also_protocol:
        starts.extend(PROTOCOL_STARTS)

    for tag, path in starts:
        if not path.is_file():
            raise SystemExit(f"missing start {tag}: {path}")
        if path.resolve() in {p.resolve() for p in FORBIDDEN if p.exists()}:
            raise SystemExit(f"refusing forbidden start {path}")

    t0 = time.perf_counter()
    generated = _now()
    print(f"=== joint-corridor v3 start {generated} workers={v2.WORKERS} n_starts={len(starts)} ===", flush=True)

    results = []
    overall_best = None
    overall_chrom = None
    n_hit = 0
    n_improved = 0
    for tag, path in starts:
        # Refuse any accidental 93/91 file
        raw = json.loads(path.read_text())
        if float(raw.get("cmax", 999)) <= 93.0 + 1e-9 and "struct" in str(raw.get("source", "")).lower():
            raise SystemExit(f"refusing 93-source start {path}")
        print(f"\n########## {tag} ##########", flush=True)
        one = v2.run_one_start(path, tag)
        results.append(one)
        if one.get("improved_vs_start"):
            n_improved += 1
        if one.get("best") is not None and (overall_best is None or one["best"] + 1e-12 < overall_best):
            overall_best = one["best"]
            overall_chrom = one.get("best_chrom")
        reached_one = bool(one.get("reached_91") or (one.get("best") is not None and one["best"] <= 91.0 + 1e-9))
        if reached_one:
            n_hit += 1
            # Keep going so all starts are reported, but the headline is already a hit.

    wall = time.perf_counter() - t0
    reached = n_hit > 0
    if overall_chrom:
        OUT_BEST.write_text(json.dumps(overall_chrom, indent=2), encoding="utf-8")

    # Drop bulky per-map arrays if present, keep summaries + top maps.
    slim = []
    for s in results:
        sc = dict(s)
        for k in list(sc):
            if k in {"maps", "collected", "polished_rows", "all_maps"}:
                sc.pop(k, None)
        slim.append(sc)

    payload = {
        "generated": generated,
        "finished": _now(),
        "script": "scripts/fjsp_agv_j08_joint_corridor_v3.py",
        "workers": v2.WORKERS,
        "wall_s": wall,
        "n_starts": len(results),
        "n_starts_hit91": n_hit,
        "n_improved": n_improved,
        "overall_best": overall_best,
        "reached_91": reached,
        "pdf_rebuilt": False,
        "table_ii_rewritten": False,
        "starts": slim,
        "honesty": (
            "Table II not rewritten. PDF only if reached_91 from a non-93 start. "
            "Exact 91 / struct-v3 93 chromosomes not used during search."
        ),
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    write_md(payload)
    print(
        f"=== joint-corridor v3 done best={overall_best} hit91={n_hit}/{len(results)} "
        f"improved={n_improved} wall={wall:.1f}s md={OUT_MD} ===",
        flush=True,
    )
    # Print compact keys actually present on first start (debug).
    if results:
        print("start_keys", sorted(results[0].keys()), flush=True)


if __name__ == "__main__":
    main()
