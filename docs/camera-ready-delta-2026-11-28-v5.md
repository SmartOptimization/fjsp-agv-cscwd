# Camera-ready delta — 2026-11-28 v5

**Stamp:** 2026-11-28 14:31:40 CST Asia/Shanghai  
**Named PDF:** `docs/ieee-build/cscwd-fjsp-agv-keyrev-named.pdf`  
**CreationDate:** 2026-11-28 14:31:40 CST Asia/Shanghai  
**Pages:** 6 (letter, IEEEtran conference)  
**md5:** `bb4e55a4ce7482eff1ea85369b4412a3`  
**Blind PDF:** `docs/ieee-build/cscwd-fjsp-agv-keyrev-blind.pdf` (CreationDate 2026-11-28 14:31:41 CST, md5 `7777e7b326fd95246b15c7c05d2ed9c6`, 6 pages, letter). Blind differs only in the author block.  
**No** `\enlargethispage`. **No** overfull boxes. Acknowledgment: “The author,” including the Grok Bot disclosure. DOI links: `hidelinks`.

This file supersedes `docs/camera-ready-delta-2026-11-28-v4.md`. The live v4 PDF (CreationDate 2026-11-28 10:57:45 CST, md5 `d6d0d58f122c7789f27ffe1e1286caea` / `868b7c4abca806b248ab1fedb3296010`) was archived at `docs/ieee-build/archive-2026-11-28-1057-v4/` and `docs/submission-package/archive-2026-11-28-1057-v4/` and must **not** be submitted as v5. Earlier premature/7-page/v3 compiles remain archived and must not be submitted.

**Proposed method (unchanged from verified v4):** TR-LNS is the `tr_lns` configuration: a two-layer encoding $(S,M)$, earliest-delivery AGV assignment in the decoder (ties: smaller vehicle index; greedy, not globally optimal), and a job-level machine-route neighborhood with probability 0.30 (uniform selection among critical-path jobs; at most 64 enumerated or sampled routes; every decode charged to the budget; accept only a strict makespan improvement). New route-selection, triggering, and screening flags exist in the code but were **not** adopted after a null Layout1 screen. Title and algorithm name follow Scheme A. There is no searchable AGV gene in the proposed search. The 28 EX tables were **not** rerun.

## Official-method decision

1. Layout1 flag screen, `results/fair_v5_screen/` (7 Layout1 EX × seeds {1,2,42} × `tr_lns`, `tr_lns_bottleneck`, `tr_lns_adapt`, `tr_lns_combo`; workers ≤ 2). Finished 2026-11-28 14:25 CST Asia/Shanghai, 84/84 feasible, `n_errors=0`, elapsed 295.3 s. Unweighted average of seven instance means: v4 `tr_lns` 77.57, bottleneck 77.81, adapt 77.81, combo 77.86. Wilcoxon vs v4: bottleneck 2/4/1 p=0.25; adapt 3/2/2 p=0.3125; combo 3/4/0 p=0.125. Adapt found Jobset08 best 96 on this 3-seed screen (v4 97) but was worse overall (and worse on Jobset02: 78 vs 74) and was not promoted. **No variant was stably better.** The 28×10 confirmation was therefore not run, and the official method remains verified v4 `tr_lns`.

2. Mid-size FAST Brandimarte, `results/fair_v5_midsize/` (Mk01, Mk02, Mk04, Mk05, Mk07, Mk03; 2 AGVs — a documented assumption, not stated in the FAST job headers; budget 110,000 evaluations, seeds {1–5}; methods GA, conventional LNS, V2 `tr_lns_dyn`, V4 `tr_lns`; workers ≤ 2). Finished 2026-11-28 14:18 CST Asia/Shanghai, 120/120 feasible, `n_errors=0`, elapsed 3101.4 s. Some runs used 109,996–110,000 evaluations when fewer than 10 evaluations remained. Best/mean (wall s):

| Instance | ops / m | GA | LNS | V2 | V4 |
|---|---|---|---|---|---|
| Mk01 | 55 / 6 | 189 / 196.4 (25.5) | 190 / 198.4 (24.1) | 190 / 198.4 (24.3) | 189 / 196.4 (24.1) |
| Mk02 | 58 / 6 | 146 / 153.6 | 141 / 143.6 | 139 / 144.8 | 138 / 147.2 |
| Mk04 | 90 / 8 | 267 / 276.0 | 278 / 280.8 | 278 / 280.8 | 278 / 280.2 |
| Mk05 | 106 / 4 | 336 / 344.6 | 334 / 348.0 | 334 / 346.0 | 338 / 348.8 |
| Mk07 | 100 / 5 | 325 / 342.8 | 313 / 329.6 | 319 / 335.0 | 314 / 333.4 |
| Mk03 | 150 / 8 | 410 / 434.4 | 421 / 437.0 | 432 / 441.6 | 430 / 449.4 |

Unweighted average of six instance bests/means/walls: GA 278.83 / 291.30 / 52.26 s; LNS 279.50 / 289.57 / 50.36 s; V2 282.00 / 291.10 / 50.87 s; V4 281.17 / 292.57 / 53.08 s. Wilcoxon on six instance means (first smaller): V4 vs V2 3/0/3 p=0.8438; V4 vs LNS 2/0/4 p=0.9219; V4 vs GA 2/1/3 p=0.5625; LNS vs V2 3/2/1 p=0.1875. V4 vs V2 mean deltas: Mk01 −2.0, Mk02 +2.4, Mk04 −0.6, Mk05 +2.8, Mk07 −1.6, Mk03 +7.8. On the 30 TR-LNS runs the route operator used 30.4 calls and 1.29% of the evaluations, with a 6.0% strict-improvement rate, mean summed improvement 11.03, and 1.43 multi-operation improvements per run (`n_escape_checked=0`). **Conclusion:** job-route reconstruction does **not** have a clearer edge on these mid-size FAST Mk instances than on the 28 EX set; V4 has the worst unweighted mean of means. Mid-size figures are intra-method only.

Mk08–Mk10 were reserved and not run. A same-wall-time V2 vs official TR-LNS comparison was not run (leftover risk).

## Reused vs newly run CSVs

Do **not** overwrite `results/fair_v4*`, `results/fair_p0/`, or `results/fair_p1*`.

| Cell | Configuration | CSV | Status |
|---|---|---|---|
| V1–V4 and 28 EX GA/LNS | as in v4 | `results/fair_v4/`, `fair_v4_baselines/`, `fair_p1_ablation/`, `fair_p0/` | **reused**; official EX tables unchanged |
| Mid-size | GA, LNS, V2, V4 on six FAST Mk instances | `results/fair_v5_midsize/runs.csv` | **new**, 120/120, 2026-11-28 14:18 CST |
| Layout1 screen | v4 vs bottleneck / adapt / combo | `results/fair_v5_screen/runs.csv` | **new**, 84/84, 2026-11-28 14:25 CST |

## Official 28 EX headlines (unchanged from v4)

Unweighted 28-instance means versus Jia IVNDGA Table 6: GA 2.11%/7.12% 25/280 L1 10/70 11.50 s; LNS 1.87%/4.59% 49/280 L1 18/70 11.39 s; TR-LNS V4 1.51%/4.20% 0 better / 17 ties / 11 worse, 60/280 L1 23/70 12.37 s. With the published EX72 feasible record 60, 1.57%/4.26%. V1 2.63%/6.36% 17/70; V2 1.67%/4.23% 20/70; V3 2.31%/6.14% 20/70. V4 vs LNS means 17/5/6, one-sided Wilcoxon p=0.00166; jobset-grouped 5/1/1 p=0.03125. V4 vs V2 means 13/2/13 p=0.4949 (n.s.); jobset-grouped 4/1/2 p=0.5 (still n.s.). 0 instance better than Jia. Jobset08 Layout1 best remains 97.

## Paper fixes relative to v4

- Jia et al. (2025) Section 3.1 is described as the non-first-operation rule $a^*=\arg\min_a |F_a + t_{l_a,u} - R_j|$ (vehicle whose predicted arrival at the pickup is closest to the job-ready time), not as a simple earliest-idle $F_a$ rule. This paper’s rule is earliest-delivery $a^*=\arg\min_a D_a$ with $D_a = \max\{F_a+t_{l_a,u}, R_j\} + t_{u,v}$.
- Fig. 1 is the full 3×3 job-5 route-evaluation matrix under the official dynamic decoder (Jobset05 / Layout2): incumbent $(M_2,M_2)=57$; unique improving cell $(M_4,M_4)=56$; remaining cells 73, 75, 73 / 63, 65 / 66, 66. The 26 whole-schedule single-operation neighbours are strictly worse and are distinguished from the job-5 matrix. Witnesses: `results/literature/fig1-dynamic-matrix.json`, `fig1-dynamic-verified.json`.
- Algorithm 2 states best-so-far updates from route reconstruction, budget-exhaustion exit, elite-pool parent selection (pool[0] with probability 0.55, otherwise uniform from the better half) and insertion, and the definite rebind trigger (during search, leftover $>50$ and stagnation a positive multiple of 7, budget $\min(\mathrm{left},800)$; leftover-budget rebind after the loop if leftover $>40$). Destroy marks operations and writes a provisional eligible machine; it does not clear the gene.
- RPD is defined in Section V. Stacked V-B/C/D headings are fixed by interleaving discussion in `fair-v5-tables.tex`. The standalone CP-SAT table was compressed to prose. Phrases “no alternative mid-size matrix was invented” and “not a claim of byte-level identity” were removed.
- Limitations state the FAST data scope and the 2-AGV assumption objectively, and note that a published MkT03 record of 313 did not replay to that value on this parse (position 914 / dynamic 474). Conclusion states the quantitative EX and mid-size findings and the limited additional contribution of route reconstruction.
- Meng 2025 and Yao 2025 full papers were not obtained (ResearchGate 403 / paywall). IVNDGA Table 6 remains the primary literature column. Do not write that Meng proved EX71/81/72/82/73/83/74/84 optimal.

## Parser / data

FAST originals: `data/fast_fjspt_original/` (download required a Referer). Parser: `src/fjsp_agv/fast_fjspt.py` (`pdftotext -raw`). Canonical parsed files: `data/fast_fjspt_parsed/`. Verification: `docs/v5-notes/fast-fjspt-parse-verification.md`. The FAST header third field is average flexibility, not the AGV count; parsed files write `n_agvs=2`. Layouts 14 and 17 were rejected. Third-party NSGA `Layout.txt` is the FAST 15-machine matrix applied to every Mk file.

## Package

- Named/blind PDFs and freeze copies as above (md5-identical).
- Zips in `docs/submission-package/`: `cscwd2027-named.zip`, `cscwd2027-blind.zip`, `cscwd2027-fjsp-agv-named.zip`, `cscwd2027-fjsp-agv-blind.zip`.
- v5 archive: `docs/ieee-build/archive-2026-11-28-1431-v5/` and `docs/submission-package/archive-2026-11-28-1431-v5/`.
- **No EasyChair submit. No PR#1 merge. No force-push.**

## Leftover risks

- Same-wall-time V2 vs TR-LNS was not run.
- Mk08–Mk10 and the Chambers and Barnes extensions were not run.
- Meng 2025 and Yao 2025 full papers remain unread; proved-optimal status is not claimed from those sources.
- A Meng GitHub MkT03 record of 313 did not replay under this decoder (474 dynamic / 914 position); mid-size numbers are intra-method only. MKT05 replay was not completed.
- A three-way AGV-assignment comparison (position / Jia shortest-idle / earliest-delivery) inside the same LNS shell was not added as a new table.
