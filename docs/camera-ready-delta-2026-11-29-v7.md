# Camera-ready delta — 2026-11-29 v7

**Stamp:** 2026-11-29 02:19:57 CST Asia/Shanghai  
**Named PDF:** `docs/ieee-build/cscwd-fjsp-agv-keyrev-named.pdf`  
**CreationDate:** 2026-11-29 02:19:57 CST Asia/Shanghai  
**Pages:** 6 (letter, IEEEtran conference)  
**md5:** `317e8fe7e58d22b4d7d58203b4be3776`  
**Blind PDF:** `docs/ieee-build/cscwd-fjsp-agv-keyrev-blind.pdf` (CreationDate 2026-11-29 02:20:28 CST, md5 `5920ab6d92d7fc67db367fdb6d4fc7e3`, 6 pages, letter). Blind differs only in the author block.  
**No** `\enlargethispage`. **No** overfull boxes. The v5 Grok Bot Acknowledgment is **restored**. DOI links: `hidelinks`. Fig. 1 wording is a local optimum with respect to single-operation machine reassignment.

This file supersedes `docs/camera-ready-delta-2026-11-28-v6.md`. The live v6 PDF (CreationDate 2026-11-28 21:37:03 CST, md5 `5f8a67423a395b7c9814d199ef17183f` / `26bd10c1fdd600d4cb8d67a375e3fb7f`) was archived at `docs/ieee-build/archive-2026-11-28-2137-v6/` and `docs/submission-package/archive-2026-11-28-2137-v6/` and must **not** be submitted as v7. Those v6 archives were left intact. Earlier v5/v4/v3/premature/7-page compiles remain archived.

**Proposed method:** TR-LNS remains the `tr_lns` configuration: two-layer encoding $(S,M)$, earliest-delivery AGV assignment, job-level machine-route neighbourhood with probability 0.30 (uniform critical-job selection, at most 64 routes, full-decoder scoring). The already-screened joint neighbourhood was **not** promoted.

v7 is a correctness and evidence polish, not a new algorithm. The tight critical-path rule and the walking-`current` SA/elite fix **do** change official search, so official tables were rerun. The new headlines are slightly worse than v6 under the evaluation budget and are reported honestly. The correctness fixes were **not** rolled back to recover v6 numbers.

## Official 28 EX (new CSVs: `results/fair_v7/runs.csv`, 840/840, n_errors=0, finished 2026-11-28 23:39 CST)

Versus Jia Table 6, unweighted mean of 28 instance RPDs, 110,000 evaluations, seeds {1–9, 42}:

- GA (reused from `results/fair_v4_baselines/`, witness `results/v7_diag/ga-reuse-witness.json`): Best 2.11% Mean 7.12% hits 25/280 L1 10/70 (6/7) wall 11.50 s
- LNS: Best 1.86% Mean 4.58% hits 54/280 L1 21/70 (6/7) wall 10.43 s
- V2: Best 1.94% Mean 4.54% hits 51/280 L1 23/70 (5/7) wall 7.66 s
- TR-LNS: Best 1.83% Mean 4.48% hits 49/280 L1 22/70 (5/7) wall 7.53 s (mean 7.532256 s)

Versus Jia: TR-LNS 0 better / 13 ties / 15 worse. Wilcoxon on 28 instance means, alternative TR-LNS smaller than LNS: 14/1/13 $p=0.308$ (n.s.); jobset-grouped 4/0/3 $p=0.258$. Versus V2: 15/2/11 $p=0.105$ (n.s.). TR-LNS Jobset07 Layout1 best is 82, not the certified 81. Jobset08 bests LNS/V2/TR-LNS: L1 95/98/97, L2 84/86/84, L3 87/85/88, L4 107/107/107. If EX72 uses the later published record of 60, TR-LNS Best/Mean RPD becomes 1.89%/4.55%.

**Versus v6 (do not hide):** v6 TR-LNS was 1.51%/4.20% 0/17/11 60/280 L1 23/70 12.37 s, Wilcoxon vs LNS $p=0.00166$. v7 official quality is slightly worse and the vs-LNS test is no longer significant.

## Ablation (new CSVs: `results/fair_v7_ablation/runs.csv`, 560/560, n_errors=0, finished 2026-11-29 00:21 CST)

V1 is same-shell `tr_lns_pos` (not a reuse of historical `tj_lns`). V1 2.81%/6.84% 18/280 L1 9/70 wall 10.18 s; V3 2.69%/6.54% 28/280 L1 16/70 wall 7.41 s. V4 vs V1 means 28/0/0 $p=1.87\times 10^{-6}$. Earliest-delivery assignment still accounts for most of the V1→V4 drop.

## Mid-size (new CSVs: `results/fair_v7_midsize/runs.csv`, 120/120, n_errors=0, finished 2026-11-29 01:12:31 CST)

Unweighted mean of per-instance NDs: LNS 0.50%, TR-LNS 1.44%, V2 1.85%, GA 2.57%. LNS remains best on ND. TR-LNS ND is better than V2 on this rerun (unlike v5). Mean walls: GA 44.5 s, LNS 61.9 s, V2 47.5 s, TR-LNS 48.5 s. Two Mk03 LNS seeds took about 290 s and raise the LNS average. Layout1-style table with std is in `results/fair_v7_midsize/summary.md`. Mid-size GA was rerun in the v7 suite (means match v5, as expected).

## Same-wall-time (new CSVs: `results/fair_v7_walltime/runs.csv`, 840/840, n_errors=0)

$T=7.532256$ s, the official TR-LNS mean wall on the 28 EX evaluation-budget set. Methods LNS / V2 / TR-LNS, budget cap 300,000, workers 2. Labelled separately; **not** folded into official evaluation-budget tables.

The first wall-time job wrote 830/840 rows and exited after Jobset09 Layout4 V2 (CSV mtime 2026-11-29 02:16:54 CST). All 10 missing rows were TR-LNS on Jobset09 Layout4, seeds {1–9, 42}. They were resumed at 02:55–02:56 CST with the same command (`--wall-s 7.532256 --budget 300000 --workers 2`); the runner reported `done=830 pending=10` and appended only those 10 rows (the first 830 rows are bit-identical to a pre-resume backup; the defective 01:18 incomplete CSV was not mixed in). Complete file: 840/840 unique feasible rows, `n_errors=0`. Best/Mean RPD, hits, and Wilcoxon were recomputed on the complete CSV; they did not change from the figures already in the 02:19 PDF.

- LNS: Best 1.86% Mean 4.48% hits 56/280 L1 21/70 (6/7) wall 7.851 s (min 7.722, max 8.206) evals 116066
- V2: Best 1.85% Mean 4.48% hits 54/280 L1 24/70 (5/7) wall 7.743 s (min 7.654, max 7.990) evals 113822
- TR-LNS: Best 1.67% Mean 4.36% hits 59/280 L1 24/70 (5/7) wall 7.740 s (min 7.654, max 8.073) evals 113711

Wilcoxon on 28 instance means, alternative TR-LNS smaller: vs LNS 15/1/12 $p=0.277$ (n.s.); vs V2 17/4/7 $p=0.042$; jobset-grouped tests n.s. ($p=0.352$ and $p=0.227$). Last-iteration overshoot is about 0.21 s for V2/TR-LNS and 0.32 s for LNS; $T$ was not loosened. An earlier defective attempt (LNS timer started after v1 warmup) was stopped, archived at `results/fair_v7_walltime/incomplete-20261129-011832/`, and is not mixed with the official wall-time CSV.

## Operator diagnosis (diagnostic only: `results/v7_diag/operator-behavior-full.json`)

461 official incumbents/finals from snapshots covering all 28 instances (193 of 280 official TR-LNS snap files). 455 (98.7%) were local optima with respect to single-operation machine reassignment; the route operator escaped 6 of them (1.3%), mean improvement 1 makespan unit. These bests are **not** folded into official tables. Snap coverage leftover: 87/280 official TR-LNS snap files were not written.

## Paper changes relative to v6

- Official, ablation, mid-size, and wall-time tables and discussion updated from v7 CSVs.
- Abstract/conclusion use the new official headlines (4.48% / 1.83%, mid ND 0.50% / 1.44%) and do not recycle v6 1.51%/4.20% or $p=0.00166$.
- Comparison Fig. 2 regenerated from the official/ablation/mid-size CSVs.
- v5 Grok Bot Acknowledgment restored verbatim.
- Fig. 1 wording frozen as a local optimum with respect to single-operation machine reassignment.
- Tight critical-path rule and walking `current` documented in Section IV / Algorithm 2; evaluation counting and reachable post-loop intensify match the code.
- Layout1 per-instance table moved to `results/fair_v7/table-layout1.md` to hold the 6-page limit; Layout1 hit totals remain in the text.

## Meng / Yao

Full papers still not obtained. IVNDGA Table 6 remains the primary literature column. Do not write that Meng proved EX71/81/72/82/73/83/74/84 optimal.

## Package

- Named/blind PDFs and freeze copies as above.
- Zips in `docs/submission-package/`.
- v7 archive: `docs/ieee-build/archive-2026-11-29-0219-v7/` and `docs/submission-package/archive-2026-11-29-0219-v7/`.
- v6 21:37 archives left intact.
- **No EasyChair submit. No PR#1 merge. No force-push.**

## Leftover risks

- Official evaluation-budget TR-LNS is worse than v6 (1.83%/4.48% vs 1.51%/4.20%) and vs-LNS is no longer significant — reported honestly, not hidden, and not rolled back.
- 87/280 official TR-LNS snap files are missing (operator-diag coverage leftover, not official-table leftover).
- Same-wall-time last-iteration overshoot of about 0.21–0.32 s (LNS mean wall 7.85 s vs $T=7.53$ s).
- Mid-size LNS mean wall is inflated by two ~290 s Mk03 seeds.
- Mk08–Mk10 and Chambers–Barnes were not run.
- Meng 2025 and Yao 2025 full papers remain unread.
- A published MkT03 record of 313 did not replay here.
- CSCWD 2027 anonymity is still UNKNOWN (named is the default package; a matching blind package is kept).
- Jobset08 Exact 91 is still not reached by any reported method (bests 95/98/97 on Layout1).
