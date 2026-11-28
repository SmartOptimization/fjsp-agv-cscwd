# v7 STATUS (do not deliver a partial PDF)

Last updated as official EX reruns started (2026-11-28 ~22:37 CST Asia/Shanghai).

## Done
- Tight critical-path rule in `src/fjsp_agv/critical.py` (0 mismatches vs reference).
- SA walking `current` separated from elite pool in `src/fjsp_agv/lns_v3.py`.
- Budget: stop after route exhaustion, no unevaluated accept, charge destroy decode, post-loop intensify reachable, no extra job-route re-decode.
- Official search behavior changed: 28 EX + mid-size MUST be rerun into `results/fair_v7*` (do not overwrite v4/v5/v6 CSVs or v6 21:37 archives).
- Paper wording started: v5 Acknowledgment restored, IV-C matches tight rule, Algorithm 2 describes the walk, Fig. 1 wording uses “local optimum with respect to single-operation machine reassignment”, abstract toward reviewer draft, lab-log phrases cleaned.
- Figure generator `scripts/fjsp_agv_v7_figures.py` dry-ran on v4/v5 CSVs (must regenerate from v7 CSVs before packaging).
- Official 28 EX job running: `scripts/fjsp_agv_fair_v7.py --suite official --workers 2 --snap --methods lns,tr_lns_dyn,tr_lns` (pid recorded in chain).
- Chain `scripts/fjsp_agv_fair_v7_chain.sh` waits for official, then ablation (V1/V3), then mid-size.

## Not done (package only after these)
- Official 840 EX rows complete; then ablation 560; then mid-size 120.
- Same-wall-time LNS/V2/TR-LNS (`--suite walltime --wall-s T`) using mean official TR-LNS wall time.
- Operator-behavior diagnosis on snaps (`scripts/fjsp_agv_v7_operator_diag.py`); diagnostic only.
- GA reuse witness, or include GA in a later official add-on (GA does not use critical/lns_v3).
- Update tables/abstract/conclusion from v7 CSVs only; regenerate figures; compile named+blind 6-page letter in a WIP dir; freeze, zips, delta, ff-only push.
- Do not replace live v6 PDFs until Pages=6 and numbers match CSVs. Do not send PDF to the user.


## 2026-11-29 01:30 CST checkpoint
- Official/ablation/mid-size finished. Wall-time pid 2923961 still running (`--wall-s 7.532256`).
- WIP named compile in `docs/ieee-build/wip-v7/` is 6 pages (CreationDate 01:28 CST) with v7 official/ablation/mid-size numbers, Fig. 2, restored Acknowledgment, and operator-diagnosis sentence. Live keyrev PDFs remain v6 (md5 5f8a6742... / 26bd10c1...). Wall-time paragraph not yet inserted. Do not replace live PDFs until wall-time is in and the WIP is re-verified at 6 pages.


## 2026-11-29 02:20 CST v7 package

Verified 6-page named+blind letters. Live keyrev PDFs replaced only after Pages=6, no overfull boxes, no `\\enlargethispage`, tables matched v7 CSVs including wall-time, Acknowledgment restored, Fig. 1 wording frozen.

- Named: `docs/ieee-build/cscwd-fjsp-agv-keyrev-named.pdf` CreationDate 2026-11-29 02:19:57 CST, 6 pages, md5 `317e8fe7e58d22b4d7d58203b4be3776`
- Blind: `docs/ieee-build/cscwd-fjsp-agv-keyrev-blind.pdf` CreationDate 2026-11-29 02:20:28 CST, 6 pages, md5 `5920ab6d92d7fc67db367fdb6d4fc7e3`
- v6 21:37 archives left intact (md5 `5f8a67423a395b7c9814d199ef17183f` / `26bd10c1fdd600d4cb8d67a375e3fb7f`)
- Wall-time was incomplete at package time (830/840; 10 missing Jobset09 Layout4 TR-LNS seeds). Resumed 02:55–02:56 CST; complete 840/840, n_errors=0. Recomputed headlines (unchanged RPD/hits/Wilcoxon): TR-LNS 1.67%/4.36% 59/280 wall 7.740 s evals 113711; LNS 1.86%/4.48% 56/280; V2 1.85%/4.48% 54/280.


## 2026-11-29 02:56 CST wall-time complete

`results/fair_v7_walltime/runs.csv` is now 840/840 unique feasible rows, n_errors=0. The first 830 rows are unchanged from the 02:16:54 CST file (backup `results/fair_v7_walltime/backup-830-20261129-0255/`). The 10 Jobset09 Layout4 TR-LNS seeds were appended at 02:55–02:56 CST (`done=830 pending=10`, elapsed 38.7 s). Best/Mean RPD and hits recomputed on the complete CSV are still TR-LNS 1.67%/4.36% 59/280, LNS 1.86%/4.48% 56/280, V2 1.85%/4.48% 54/280; Wilcoxon vs LNS 15/1/12 p=0.277, vs V2 17/4/7 p=0.042. TR-LNS mean wall/evals on the complete file are 7.740 s and 113711 (the incomplete package had quoted 7.742 s and 113362). The 02:19/02:20 6-page PDFs already print the unchanged RPD/hits/Wilcoxon figures and were not rebuilt.
