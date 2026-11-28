# Camera-ready delta — 2026-11-28 v4

**Stamp:** 2026-11-28 10:57:45 CST Asia/Shanghai  
**Named PDF:** `docs/ieee-build/cscwd-fjsp-agv-keyrev-named.pdf`  
**CreationDate:** 2026-11-28 10:57:45 CST  
**Pages:** 6 (letter, IEEEtran conference)  
**md5:** `d6d0d58f122c7789f27ffe1e1286caea`  
**Blind PDF:** `docs/ieee-build/cscwd-fjsp-agv-keyrev-blind.pdf` (CreationDate 2026-11-28 10:57:46 CST, md5 `868b7c4abca806b248ab1fedb3296010`, 6 pages, letter). Blind differs only in the author block.  
**No** `\enlargethispage`. **No** overfull boxes. Acknowledgment: “The author.” DOI links: `hidelinks`.

This file supersedes `docs/camera-ready-delta-2026-11-27-v3.md`. The live v3 PDF at the named path (CreationDate 2026-11-28 00:44:11 CST, md5 `ebd12c7b80f88b3d447136e3c348b6b8`) was archived at `docs/ieee-build/archive-2026-11-28-0044-v3/` and in `docs/submission-package/archive-2026-11-28-0044-v3/` and must **not** be submitted as v4. Earlier premature/7-page compiles remain archived and must not be submitted.

**Proposed method:** TR-LNS is the `tr_lns` configuration: a two-layer encoding $(S,M)$, earliest-delivery AGV assignment in the decoder (ties: smaller vehicle index; greedy, not globally optimal), and a job-level machine-route neighborhood with probability 0.30 (at most 64 routes; every decode charged to the budget; accept only a strict makespan improvement). Title and algorithm name follow Scheme A. There is no searchable AGV gene in the proposed search.

## Code audit (why official dynamic runs were redone)

See `docs/v4-code-audit-2026-11-28.md`. The dynamic decoder already ignored $A$, but v3 still wasted AGV enumerations in joint repair, `_eval_sched` could override dynamic mode back to position, and GA/elite used inert $A$. Those bugs were fixed; position-based behaviour was left unchanged so V1 (and V3) remain valid. Because budget accounting under dynamic mode changed, V2/V4 and the same-decoder baselines were newly run. LNS already modifies $S$; no new sequence operator was added.

## Reused vs newly run CSVs

Protocol throughout: 110,000 decoder evaluations, seeds `{1–9, 42}`, workers ≤ 2, all rows `feasible=1`, `n_errors=0`. Do not overwrite `results/fair_p0/`, `results/fair_p1/`, or `results/fair_p1_baselines/`.

| Cell | Configuration | CSV | Status |
|---|---|---|---|
| V1 | position decoder, no job-route (`tj_lns`) | `results/fair_p0/runs.csv` | **reused** (mtime 2026-11-27 21:02 CST) |
| V2 | earliest-delivery, no job-route (`tr_lns_dyn`) | `results/fair_v4/runs.csv` | **new**, 280 rows, finished 2026-11-28 09:11:43 CST with V4 |
| V3 | position decoder + job-route (`tr_lns_route_pos`) | `results/fair_p1_ablation/runs.csv` | **new**, 280/280, finished 2026-11-28 09:40:10 CST |
| V4 (proposed) | earliest-delivery + job-route (`tr_lns`) | `results/fair_v4/runs.csv` | **new**, 280 rows, 560/560 file finished 2026-11-28 09:11:43 CST |
| GA, conventional LNS | earliest-delivery, no job-route | `results/fair_v4_baselines/runs.csv` | **new**, 560/560, finished 2026-11-28 10:50:28 CST |

The v3 official CSV (`results/fair_p1/`, `tj_lns_dyn_route`, 1.6039%/5.0594%) and v3 baselines (`results/fair_p1_baselines/`) are archives only. Their numbers were **not** copied into the v4 tables.

## Official numbers (recomputed from the completed CSVs)

RPD is unweighted over the 28 IVNDGA values in Jia et al. (2025) Table 6. Hits vs Jia count instance–seed pairs out of 280. Layout1 hits are versus the CP-SAT optimum, out of 70.

| Method | Best / Mean RPD | vs Jia (best) | Jia hits | L1 inst, hits | Time (s) |
|---|---|---|---|---|---|
| GA | 2.11% (7.12%), i.e. 2.1071 / 7.1191 | 0 / 15 / 13 | 25/280 | 6/7, 10/70 | 11.50 (L1 11.42) |
| LNS | 1.87% (4.59%), i.e. 1.8670 / 4.5871 | 0 / 16 / 12 | 49/280 | 6/7, 18/70 | 11.39 (L1 7.48) |
| TR-LNS (V4) | 1.51% (4.20%), i.e. 1.5059 / 4.1997 | 0 / 17 / 11 | 60/280 | 6/7, 23/70 | 12.37 (L1 9.83) |
| V2 | 1.67% (4.23%), i.e. 1.6750 / 4.2329 | 0 / 16 / 12 | 60/280 | 6/7, 20/70 | 9.67 (L1 7.51) |
| V3 | 2.31% (6.14%), i.e. 2.3072 / 6.1433 | 0 / 11 / 17 | 36/280 | 5/7, 20/70 | 10.29 (L1 7.44) |
| V1 | 2.63% (6.36%), i.e. 2.6272 / 6.3599 | 0 / 10 / 18 | 27/280 | 6/7, 17/70 | 6.95 (L1 6.81) |

With EX72 reference 60: V4 1.57% (4.26%), i.e. 1.5684 / 4.2646.

Paired Wilcoxon signed-rank (alternative that the first method is smaller) on the 28 per-instance mean makespans:

- V4 vs V1: mean 28/0/0, p=1.884×10^{-6}; best 14/12/2, p=0.00323
- V4 vs V2: mean 13/2/13, p=0.4949 (not significant); best 4/22/2, p=0.3749
- V4 vs LNS: mean 17/5/6, p=0.00166; best 5/23/0, p=0.01922
- V4 vs GA: mean 25/0/3, p=3.604×10^{-6}; best 9/14/5, p=0.2149

Jobset08 proposed bests: 97 / 85 / 86 / 106 versus Jia 91 / 80 / 84 / 101. V1 Jobset08 Layout1 best was **95**; v3 official was 96. Layout1 Best RPD moves from 0.63% (V1) to 0.94% (V4) because of that 95→97 regression. The other best-value regression vs V1 is Jobset05 Layout4, 67 vs 66. All 28 per-instance means improve vs V1. Still **0** values better than Jia. Do not claim state-of-the-art.

Honesty the paper states: most of the mean-RPD gain from V1 to V4 is already in V2. Job-route alone (V3) is a modest Best-RPD change and a mixed mean effect vs V1 (17/1/10); V3 reaches only 5 of 7 Layout1 optima (Jobset05 Layout1 best 61 vs 59) and its Layout1 mean RPD is worse (4.44% vs 4.04%). The route operator remains the distinctive neighborhood (Fig. 1; 17 vs 16 ties with IVNDGA; 23 vs 20 Layout1 hits) but is not the main source of the 2.63%→1.51% drop.

Fig. 1 (kept): Jobset05+Layout2, earliest-delivery decoder, incumbent 57, all 26 single-operation neighbours strictly worse, job-5 route $(M_2,M_2)\to(M_4,M_4)=56$. JSON: `results/literature/fig1-dynamic-verified.json`.

## Writing and packaging in this 6-page build

- Scheme A title and TR-LNS; two-layer $(S,M)$; mathematical earliest-delivery assignment; job-route subsection and Algorithm 2 branch; no “official configuration/decoder/TJ-LNS” wording.
- Abstract, Table I (Layout1 GA/LNS/TR-LNS), Table II ($2\times 2$), Table III (28-instance TR-LNS vs Jia), Table IV (all-28 GA/LNS/TR-LNS), and the discussion paragraph are filled from the new CSVs. Abstract/table numbers were checked against `results/fair_v4/summary.md` and the baseline summary.
- CPU/OR-Tools wording was checked on the box: Linux KVM, Intel Xeon processor, 8 cores at 2.40 GHz, Python 3.13.5, OR-Tools 9.15.6755, two concurrent processes. No CPU SKU was invented.
- Tables: `docs/ieee-build/fair-v4-tables.tex` and `fair-v4-discussion.tex`.
- Freeze copies: `docs/ieee-build/cscwd-fjsp-agv-freeze{,-named,-blind}.{pdf,tex}`.
- Submission package: `docs/submission-package/` (current PDFs dated 10:57:45–10:57:46 CST, four zips including `fair-v4-tables.tex` and `fair-v4-discussion.tex`). The v3 00:44/00:45 PDFs and 00:51/00:55 zips were copied to `docs/submission-package/archive-2026-11-28-0044-v3/`.

## Remaining gaps (not solved in this package)

- Meng 2025 Table VIII and Yao 2025’s 15 proved EX instances were not read (full PDFs were not obtained).
- No mid-size public instances with a verified published travel matrix were added: Brandimarte copies under the third-party NSGA parser have a previously documented travel-parsing defect, and no alternative mid-size matrix was invented.
- The proposed method still does not improve on any published IVNDGA value, and Jobset08 Layout1 remains at 97 rather than the certified 91 or the V1 best of 95.
- V4 vs V2 is not significant on per-instance means; a reader may judge the route operator’s empirical contribution modest outside Fig. 1 and the hit-rate edge.

## Do not

- Do not submit to EasyChair from an agent.
- Do not merge `Maxwellabc/fjsp-agv-cscwd` PR #1.
- Do not deliver the v3 00:44 CST PDF, the 23:14 CST PDF, or the 00:28 CST (7-page) PDF as the revision.
