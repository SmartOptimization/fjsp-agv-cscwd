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
