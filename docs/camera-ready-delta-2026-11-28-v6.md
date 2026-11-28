# Camera-ready delta — 2026-11-28 v6

**Stamp:** 2026-11-28 21:37:03 CST Asia/Shanghai  
**Named PDF:** `docs/ieee-build/cscwd-fjsp-agv-keyrev-named.pdf`  
**CreationDate:** 2026-11-28 21:37:03 CST Asia/Shanghai  
**Pages:** 6 (letter, IEEEtran conference)  
**md5:** `5f8a67423a395b7c9814d199ef17183f`  
**Blind PDF:** `docs/ieee-build/cscwd-fjsp-agv-keyrev-blind.pdf` (CreationDate 2026-11-28 21:37:04 CST, md5 `26bd10c1fdd600d4cb8d67a375e3fb7f`, 6 pages, letter). Blind differs only in the author block.  
**No** `\enlargethispage`. **No** overfull boxes. **No** Grok Bot / AI acknowledgment (removed at the author's request). DOI links: `hidelinks`.

This file supersedes `docs/camera-ready-delta-2026-11-28-v5.md`. The live v5 PDF (CreationDate 2026-11-28 14:31:40 CST, md5 `bb4e55a4ce7482eff1ea85369b4412a3` / `7777e7b326fd95246b15c7c05d2ed9c6`) was archived at `docs/ieee-build/archive-2026-11-28-1431-v5/` and `docs/submission-package/archive-2026-11-28-1431-v5/` and must **not** be submitted as v6. Earlier v4/v3/premature/7-page compiles remain archived.

**Proposed method (unchanged from verified v4/v5):** TR-LNS is the `tr_lns` configuration: two-layer encoding $(S,M)$, earliest-delivery AGV assignment, job-level machine-route neighbourhood with probability 0.30 (uniform critical-job selection, at most 64 routes, full-decoder scoring, strict improvement only). The 28 EX tables were **not** rerun.

## Official-method decision

A joint job-level route-and-sequence neighbourhood (`use_job_route_seq`, default off so official `tr_lns` stays bit-compatible) was implemented and screened, not promoted. See `docs/v6-notes/joint-screen-decision.md` and `results/fair_v6_screen/` (72/72, `n_errors=0`, seeds {11,17,23}, budget 110,000, eight mixed cells). Unweighted mean of instance means: joint 83.50, V2 83.63, TR-LNS 83.83. Wilcoxon: joint vs TR-LNS 4/1/3 p=0.242; joint vs V2 5/0/3 p=0.438. Joint helped three Jobset08 layouts but regressed on EX11 and EX52 and did not beat V2 on EX94. Promotion required a stable gain over both V2 and current TR-LNS; that bar was not met. No 28×10 or mid-size confirmation was run.

## Diagnosis (see `docs/v6-notes/p0-diagnosis.md`)

- **Critical path:** yes, a real tightness bug. Official backtrack marks the previous AGV task whenever transport binds, including when job ready strictly dominates pickup. On 120 random schedules, 76 cases had at least one false AGV predecessor; official critical sets were on average 1.63 operations larger than a tight backtrack (Jaccard 0.87). Official `critical.py` was left unchanged for bit-compatibility.
- **SA vs elite pool:** yes, a real conflict. A worse SA-accepted move is immediately evicted from the capped elite pool in 56% of cases (six instrumented 110k runs, seed 11). Parent-improving accepts in the main loop are rare (1–4 per run). The search does not walk a single current solution; the next parent is usually the historical elite.
- **Jobset08:** structural, all four layouts. Exact 91 on Layout1 is **attainable** under official $(S,M)$ + earliest-delivery (dynamic decode of `results/_j08_cp_chrom.json` is 91). The particular CP schedule differs in two AGV assignments but not in start times. Official residuals (best RPD 6.59/6.25/2.38/4.95% on L1–L4) are a search failure, not an encoding ceiling. The gap is a coordinated multi-job path+sequence jump; isolated one-job route or joint calls from a 97 elite did not improve. V2 is not systematically worse than V4 on these four cells.
- **Representability vs attainability:** distinguished as above. Layouts 2–4 were not given new CP-SAT proofs; Jia remains the literature column.
- **Budget:** official CSVs use 109,991–110,000 evaluations. The v2/GA prefix is about 40,500 of 110,000 (~37%). Job-route uses a modest slice of the remainder (~1.3k–3.4k on the instrumented runs).

## Official 28 EX headlines (unchanged)

GA 2.11%/7.12% 25/280; LNS 1.87%/4.59% 49/280; TR-LNS 1.51%/4.20% 0/17/11 60/280 L1 23/70 12.37 s. V2 1.67%/4.23%. V4 vs LNS p=0.00166; V4 vs V2 13/2/13 p=0.4949 (n.s.).

## Mid-size (unchanged CSVs; new reporting)

`results/fair_v5_midsize/` (2 AGVs, 110k, 5 seeds). Per-instance normalized deviation of the mean from the best mean among GA, LNS, V2, and TR-LNS: LNS 0.72%, V2 1.22%, TR-LNS 1.64%, GA 1.83%. Raw averages of heterogeneous makespans are no longer the headline. Mk08–Mk10 were not run.

## Paper changes relative to v5

- Official algorithm and 28 EX tables unchanged.
- Mid-size Table V last row is ND rather than an unweighted average of raw makespans; the discussion matches.
- A brief, honest sentence records that the joint screen was not adopted.
- Abstract/introduction/conclusion position the work as a transport-aware neighbourhood plus systematic experiments, without hiding the mid-size or ablation findings.
- Grok Bot acknowledgment removed.
- Jia wording, Fig. 1 3×3 matrix, Algorithm 2, RPD definition, and FAST/2-AGV limitations are as in v5.

## Meng / Yao

Full papers still not obtained (ResearchGate 403 / paywall). IEEE abstracts were seen; Table VIII instance names and proved-optima lists were not verified from the full text. IVNDGA Table 6 remains the primary column. GitHub feasible records EX72=60 and EX84=101 stay separate if used. Do not write that Meng proved EX71/81/72/82/73/83/74/84 optimal.

## Package

- Named/blind PDFs and freeze copies as above.
- Zips in `docs/submission-package/`.
- v6 archive: `docs/ieee-build/archive-2026-11-28-2137-v6/` and `docs/submission-package/archive-2026-11-28-2137-v6/`.
- **No EasyChair submit. No PR#1 merge. No force-push.**

## Leftover risks

- Same-wall-time V2 vs TR-LNS was not run.
- Mk08–Mk10 and Chambers–Barnes were not run.
- Meng 2025 and Yao 2025 full papers remain unread.
- A published MkT03 record of 313 did not replay here (dynamic 474 / position 914).
- A three-way AGV-assignment comparison (position / Jia shortest-idle / earliest-delivery) was not added as a table.
- The official critical-path tightness bug and the SA/elite conflict were diagnosed but not changed in the official search, to keep v4/v5 `tr_lns` bit-compatible.
- Isolated joint calls from a Jobset08 Layout1 elite of 97 did not reach 91; the coordinated multi-job jump remains open.
