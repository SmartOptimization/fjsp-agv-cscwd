# v10 work status (Asia/Shanghai, CST)

## Time-budget experiment (P0, launched)

- Runner: `scripts/fjsp_agv_fair_v10_timebudget.py`
- Output: `results/fair_v10_timebudget/` (does **not** overwrite `results/fair_v7*`)
- Protocol: GA, Conventional LNS, V2 (`tr_lns_dyn`), TR-LNS; 28 EX; seeds `{1,…,9,42}`; one 60 s trajectory per (method, instance, seed); safety cap 10,000,000 evaluations (the 300,000 cap of the short T=7.532256 s study would bind and is not used)
- Workers: 2
- PID: see `results/fair_v10_timebudget/run.pid`
- Launched: 2026-11-29 18:34 CST
- Estimated finish: 2026-11-30 03:54 CST (1120 × 60 s / 2 ≈ 9.33 h)
- Smoke test (Jobset01 Layout1 seed 42, 3 s): all four methods stopped at 3.00–3.21 s, `hit_cap=0`, timestamped incumbents written
- After the campaign completes: `scripts/run_v10_timebudget_analyze.sh` (uses `/tmp/scipy-venv` for Matplotlib) writes cuts, TTT (misses censored), `fig-convergence.pdf`, and `fig-box-paired.pdf`

Resume is supported; failed rows are retried. Do not kill this job. Do not start VND/CTR while these 2 workers are busy.

## Paper (WIP, not a verified submission package yet)

- Sources: `docs/ieee-build/wip-v10/` (do **not** overwrite verified v9 PDFs or v9 archives)
- Fig. 1 (matrix+Gantts) deleted; EX52 example is prose in Section IV-E; xrefs in Introduction, Settings, and Conclusion point to that section
- Section V reorganized (A–E); diagnosis is a compact table; CP-SAT subsection compressed; requested wording fixes applied
- IEEEtran conference 1.8b, md5 `5b2e4fa15b0f7eabb840ebf67df4c0f7`, no geometry/setspace/body-font shrink/`\enlargethispage` in the paper
- First wip named compile (without the new figures): 6 pages letter, NimbusRomNo9L body; undefined `fig:conv` / `fig:boxdiff` until the trajectories exist
- Jia/Han use Art. no.; NSGA repo year 2026 is the first-post year (created Apr. 2026)

## GitHub

Live raw README and About already showed TR-LNS and 1.83%/4.48% (the reviewer’s 1.51%/4.20% and TJ-LNS view was stale). Tag `v9` peels to `61cfd75`; `https://github.com/SmartOptimization/fjsp-agv-cscwd/releases/tag/v9` and `/tree/v9` return HTTP 200. The Releases API has no formal Release object (404), but the tag page renders the annotation. Workspace README now links the tag, the 28-EX detail table, and the EX52 example.

## Not started / not finished

- 10/30/60 s numbers and publication figures (waiting for the 60 s campaign)
- 180 s horizon (not launched; 60 s preferred under the nearer deadline)
- Mid-size 60 s trajectories (only if 28-EX finishes with time left)
- Jia-inspired / Critical-Path VND (P1; would compete with the 2 workers)
- CTR (P2; leftover only)
- Meng Table VIII full text (not invented)
- Verified v10 PDFs, zips, ff-only push of the package, and tag `v10` (only after PDFs are verified)
- Tags `v9` and `v8-final` must stay put

## 2026-11-30 10:10 CST checkpoint (daily optimize; do not kill)

Local 60 s campaign is still running; this is a resume/restart from 2026-11-30 06:18 CST (pids 183325 / 183329 / 183330, 2 workers), not the 11-29 18:34 launch that had been estimated to finish 03:54 CST.

- Progress at ~10:09 CST: 392/1120 rows in `results/fair_v10_timebudget/runs.csv`, n_errors=0. Elapsed ~3h51m. Rough ETA ~17:18 CST if the current rate holds.
- Current instance: Jobset04 Layout2 (GA/LNS/V2 done; TR-LNS started). Official 28-EX order is Jobset01/02/04/05/07/08/09 × Layout1–4.
- Do not start a second CPU campaign or VND/CTR while these workers are busy. A 10:50 CST pickup routine will recheck completion.

Interim quality on the 9 fully finished instances (Jobset01 all layouts, Jobset02 all layouts, Jobset04 Layout1; 10 seeds). 60 s trajectory cuts agree with CSV finals for LNS and TR-LNS (V2 had 2 post-cut improvements only). Unweighted vs Jia Table 6:

- TR-LNS 60 s: best/mean RPD 0.36%/0.86%, hits 66/90, versus v7 official 110k 0.56%/2.34% hits 33/90 and v7 wall-time T≈7.53 s 0.56%/2.15% hits 39/90 on the same 9 instances.
- LNS 60 s is slightly ahead of TR-LNS here: 0.00%/0.55%, hits 75/90. Harder jobsets (05, 07–09) are not done; do not claim TR-LNS superiority from this prefix.
- Largest Cmax mean drop vs v7 official TR-LNS: Jobset01 Layout2 59.50 → 57.10 (Δ−2.40); first Jia hit (best 57 → 56). Jobset02 Layout1/3/4 means 75.80/68.60/86.20 → 74.30/67.30/84.70.
- Jobset02 Layout2 remains a miss for TR-LNS (best 63 vs Jia 61); LNS hit 61 once (mean 62.80).
- Versus the third-party NSGA-II re-run (6 seeds, 10k FE) on the three completed Layout1 instances: TR-LNS/LNS 60 s means 70.00, 74.30, 72.00 vs NSGA 72.50, 80.67, 76.33. Budgets are not comparable; this is a magnitude check only.

A minority of runs overshoot the 60 s wall (median still ≈60.2 s; a few walls >3 min, one LNS Jobset01 Layout3 seed 6 wall 605 s). Last incumbents usually occurred well before 60 s, so 60 s-cut Cmax is usable; paper tables must use trajectory cuts, not raw CSV walls. Do not rebuild verified v9 PDFs or tag v10 from this partial prefix.

## 2026-11-30 official AutoDL campaign and staged v10 package (Asia/Shanghai)

The official 28-instance 60 s campaign is the AutoDL copy, independently verified:

- `results/fair_v10_timebudget_autodl/runs.csv` md5 `fee3936e79d35355bd6d0205abe581d5`, 129732 bytes, 1120/1120 unique keys, duplicates=0, n_errors=0, hit_cap=0, 1120 trajectories. Job finished 10:39:15 CST; last row Jobset09 Layout4 tr_lns seed=42 best=87.0 wall=60.2547.
- Tarball: `results/fair_v10_timebudget_autodl.tgz`.
- Analysis (do not write the live local dir): `results/fair_v10_timebudget_merged/`. Local PID 183325 was still running and was not killed; local had 0 keys missing from AutoDL. AutoDL values were kept on all overlapping keys (13 best-value disagreements recorded in `MERGE-NOTE.md`).

Cuts, Wilcoxon, TTT, and figures: see `results/fair_v10_timebudget_merged/HEADLINES.md`. At 60 s, LNS 0.56%/2.23% (129/280) is ahead of TR-LNS 0.93%/2.55% (115/280); the paper does not claim overall superiority over LNS.

Staged 6-page IEEEtran conference PDFs (letter, NimbusRomNo9L body, no geometry/setspace/`\enlargethispage`, no Overfull boxes) live in `docs/ieee-build/wip-v10/` and `docs/submission-package/staging-v10/`. Live v9 PDFs and recommended v9 zips were not replaced. Tag `v10` is not created here; tags `v9` and `v8-final` were not moved.
