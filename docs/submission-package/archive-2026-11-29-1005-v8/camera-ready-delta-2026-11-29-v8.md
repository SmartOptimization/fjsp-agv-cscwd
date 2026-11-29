# Camera-ready delta — 2026-11-29 v8-final (CST Asia/Shanghai)

v8-final submission package for CSCWD 2027. No official algorithm change; no large new experiments; official method remains verified `tr_lns`. v7 archives (`docs/ieee-build/archive-2026-11-29-0219-v7/`, named md5 `317e8fe7e58d22b4d7d58203b4be3776`) and v6 21:37 archives (`5f8a67423a395b7c9814d199ef17183f` / `26bd10c1fdd600d4cb8d67a375e3fb7f`) were left intact. Built in `docs/ieee-build/wip-v8/` first; live keyrev PDFs replaced only after Pages=6, letter, no overfull boxes, no `\enlargethispage`, numbers matching complete CSVs, Acknowledgment present, and Fig. 1 wording remaining “a local optimum with respect to single-operation machine reassignment.”

## Recomputed headlines (raw CSVs; Pratt Wilcoxon)

All figures below were regenerated from `results/fair_v7/runs.csv` (840/840, `n_errors=0`), `results/fair_v7_ablation/runs.csv` (560/560), `results/fair_v7_midsize/runs.csv` (120/120), `results/fair_v7_walltime/runs.csv` (840/840), and reused `results/fair_v4_baselines/` GA (witness `results/v7_diag/ga-reuse-witness.json`). They match the parent-verified v7 numbers. Official tables were not rerun.

- Official 110k: GA 2.11%/7.12% 25/280 L1 10/70 wall 11.50 s; LNS 1.86%/4.58% 54/280 L1 21/70 10.43 s; V2 1.94%/4.54% 51/280 L1 23/70 7.66 s; TR-LNS 1.83%/4.48% (exact 1.8311%/4.4849%) 0/13/15 49/280 L1 22/70 wall 7.532256 s; EX72=60 dagger 1.89%/4.55% (1.8925%/4.5498%). J08 bests LNS/V2/TR-LNS: 95/98/97, 84/86/84, 87/85/88, 107/107/107. J07 L1 TR-LNS best 82, not 81.
- Wilcoxon, one-sided, `zero_method="pratt"` (paper, tables script, and wall-time script now agree; the previous official tables script used `wilcox`, which gave 0.303/0.097). Official TR-LNS vs LNS 14/1/13 p=0.308, vs V2 15/2/11 p=0.105, jobset-grouped vs LNS p=0.258. Wall-time vs LNS 15/1/12 p=0.277, vs V2 17/4/7 p=0.042 (Pratt; `wilcox` would be 0.056). Jobset-grouped wall-time tests are n.s. (p=0.352 and p=0.227). The p=0.042 result is limited evidence; the paper does not claim overall superiority over LNS and notes multiplicity / instance correlation in one clause.
- Wall-time 840/840: LNS 1.86%/4.48% 56/280 wall 7.851 ev 116066; V2 1.85%/4.48% 54/280 7.743 ev 113822; TR-LNS 1.67%/4.36% 59/280 7.740 ev 113711. Overshoot ~0.21 s V2/TR-LNS, ~0.32 s LNS. T=7.532256 s, cap 300,000 (no run reached the cap; max ev ~148k).
- Mid-size ND: LNS 0.50%, TR-LNS 1.44%, V2 1.85%, GA 2.57%. LNS mean wall inflated by two Mk03 seeds (~290.8 s and ~293.8 s).
- Operator diagnosis (existing JSON; not rerun): 455/461 (98.7%) single-op local optima; 6 escapes (1.32%), mean improve 1; 193/280 official TR-LNS snap files. Diagnostic bests are not folded into official tables.

## v6 → v7 official mean wall (12.37 s → 7.53 s)

Both campaigns used a 110,000-evaluation budget and `workers=2` on the same class of Linux-box hardware (v4 official TR-LNS finished 2026-11-28 09:11 CST, elapsed 3088 s; v7 official finished 2026-11-28 23:38 CST, elapsed 3590.9 s). Mean evaluations remain ~109,998–110,000. This is not a change of the official stop rule or a reduction of the evaluation budget.

The drop in the *mean* wall is a heavy-tail effect, not a typical-run speedup. v4/v6 official TR-LNS median wall was 7.95 s (p90 9.14 s); v7 median is 7.42 s (p90 9.04 s). The paired per-run wall ratio v7/v4 has median 0.986. Excluding the eight v4 TR-LNS runs with wall ≥20 s, the v4 mean falls to 7.64 s, close to the v7 mean of 7.53 s. The v4 mean was inflated by a handful of same-budget outliers that did not recur for official TR-LNS in v7 (v7 TR-LNS max 10.3 s):

- Jobset04 Layout3 seeds 5 and 6: 332.0 s and 331.6 s (110,000 evals)
- Jobset09 Layout2 seeds 8 and 9: 250.5 s and 250.2 s
- Jobset07 Layout1 seeds 4 and 3: 88.8 s and 88.6 s

v7 conventional LNS still has a similar tail (two Mk-style EX outliers at 252.9 s and 252.6 s on Jobset04 Layout3, plus 136 s and 63 s pairs), so the hardware was not uniformly ~40% faster. A precise per-iteration cause for those v4 TR-LNS tails was not profiled; possible contributors include the tighter critical-path rule reducing expensive critical-set work, but that is not claimed as a demonstrated cause. Timer start was not the stop rule on the official 110k protocol (wall is measured).

## Same-wall-time protocol (documented in the paper)

- Timer `t_wall0` starts at the beginning of `run_lns_v2` / `run_lns_v3`, including the conventional-LNS prefix, and is passed into the LNS3 bootstrap.
- It is checked before the warm-start loop, before elite diversification, and at the start of each subsequent main-loop iteration; it is not checked inside a ruin or repair, so the last iteration may overshoot T.
- The official 110,000-evaluation cap is *not* the stopping rule here. A cap of 300,000 evaluations also applies; no run reached it.
- Actual means: LNS wall 7.851 s / 116,066 evals; V2 7.743 s / 113,822; TR-LNS 7.740 s / 113,711.
- Why fixed-time TR-LNS can look better than the 110k-eval run: the same algorithm and decoder are used. T is the official TR-LNS mean wall, so cheaper instances receive more than 110k evaluations and slower ones receive fewer (correlation between official mean wall and wall-time evals: −0.90; 14 of 16 instances with official wall < T got more than 110k evals; 11 of 12 with official wall > T got fewer). This per-instance reallocation, not a change of algorithm, is the natural explanation. Instance-mean Cmax improved on 13, tied on 12, and worsened on 3.

## Algorithm 2 vs code (pseudocode only; no algorithm change)

- Reserved leftover is 40 evaluations (`if left <= 40: break`), reserved for post-loop intensification of the incumbent.
- A last evaluated improving neighbour updates the global incumbent immediately (route operator and accepted ruin). If the route operator exhausts B, the search stops and returns the best evaluated solution; a neighbour that was not evaluated is not accepted.
- When a repair cannot finish, the neighbour is the best already-evaluated feasible chromosome produced in that repair (`_multi_order_polish` decodes the provisional destroyed chromosome first, then greedy repair). If no polish budget remains, the candidate is scored as non-finite and is not accepted, so the walk stays at the parent.
- Elite capacity is \(P_{\max}=10\), at most one chromosome per (S,M).
- Critical rebind updates the global incumbent if an improving feasible solution is found, and also adopts it as the walk when it improves the current search state.
- Post-loop: if any evaluations remain, `_intensify_elite` uses that leftover (critical rebinding and sequence polish) and stops when the leftover is exhausted; the algorithm returns the best evaluated chromosome.

No real code defect was found; the official algorithm was not changed.

## Neighborhood Behavior Analysis (new subsection)

The published 461 snapshots are *not* official TR-LNS incumbents only. The diagnostic script accepted kinds `incumbent` and `final` from official TR-LNS *and* V2 snap files after collapsing identical (S,M,Cmax) records within each file:

- 239 TR-LNS (193 of 280 seeds) and 222 V2 (182 of 280 seeds).
- A snap file is missing iff the run used all 110,000 evaluations (so the post-loop `final` snapshot, guarded by leftover > 0, was not written) and no intermediate incumbent snapshot was written. All 87 missing TR-LNS files have leftover 0.
- All 28 instances appear; per-instance samples are uneven (8–23 snapshots from 5–10 seeds). 420 of 461 chromosomes are unique (S,M); 41 appear under both methods.
- The single-operation test enumerates every eligible machine reassignment of every operation of the whole chromosome.
- 455/461 (98.7%) are local optima w.r.t. that neighbourhood. This must not be generalised to the whole FJSP–AGV space (incumbent/snapshot selection bias).
- Route escape uses a cap of 64 routes per job (uniform sample if the Cartesian product is larger). Failure under the cap does not prove that no improving job-route neighbour exists.
- 6 multi-operation escapes (1.32%), mean improvement 1: TR-LNS Jobset05 Layout1 seed 5 (final 63) and Jobset07 Layout4 seed 9 (final 101); V2 Jobset04 Layout2 seed 7 (incumbent 59), Jobset05 Layout2 seed 4 (final 50), Jobset07 Layout4 seed 9 (final 101), and Jobset09 Layout3 seed 9 (incumbent 77). The two Jobset07 Layout4 records are distinct method files with the same makespan. TR-LNS-only: 235/239 (98.3%) local optima and 2 escapes (0.85%).

## Writing and references

- Fig. 2 (`figures/v7-comparison.pdf`) was deleted (Scheme A). Fig. 1, Tables I–V (all28, wall, abl, jia, mid), and Algorithms 1–2 are cited in the body.
- Abstract replaced with the reviewer draft (numbers unchanged). Conclusion includes the vehicle-assignment sentence.
- [6] Brandimarte is cited when introducing FAST mid-size instances; [16] Peng et al. CSCWD 2025 is cited in the introduction on production–logistics co-scheduling; [2] Lv et al. (dynamic rescheduling) was deleted because the paper does not discuss machine-breakdown rescheduling. Every remaining bibliography entry is cited; authors/title/venue/year/volume/pages/DOI were checked against the existing entries (Jia 2025 *Mathematics* 13(23):3883; Meng 2025 *IEEE Trans. Syst., Man, Cybern., Syst.* 55(11):8455–8468 confirmed from public metadata).
- Public repo URL restored: https://github.com/SmartOptimization/fjsp-agv-cscwd (HTTP 200, publicly reachable). The paper pins tag `v8-final`. The tagged commit contains final code, instances, scripts, parameters, raw results, the feasibility checker (`src/fjsp_agv/checker.py`), and Fig. 1 witnesses (`results/literature/fig1-dynamic-verified.json` and related scripts).

## Meng et al. 2025 — read status (placeholder for the parent)

The ResearchGate page https://www.researchgate.net/publication/395242634_Novel_CP_Models_and_CP-Assisted_Meta-Heuristic_Algorithm_for_Flexible_Job_Shop_Scheduling_Benchmark_Problem_With_Multi-AGV was requested with WebFetch and **timed out**. IEEE Xplore stamp `https://ieeexplore.ieee.org/stamp/stamp.jsp?tp=&arnumber=11152015` returned HTTP 500. No full-text PDF is in the workspace. The published abstract *was* read (public IEEE abstract): the authors report that the proposed CP models first prove 29 new optimal solutions and improve 27 best-known solutions, and that DCGA-CP first proves 29 new optimal solutions and improves 32 best-known solutions. **Table VIII and the analysis after it (EX71/81/72/82/73/83/74/84 optimality claims; EX72 and EX84 bests) were not independently read.** The paper therefore cites only the abstract and the already known public-supplement feasible records EX72=60 and EX84=101, and states that instance-level tables were not verified from the full text. Do not invent Table VIII numbers. If the parent can fetch the ResearchGate full text, replace the related-work sentence “Instance-level tables in~\cite{b17} were not verified from the full text here.” with the verified wording and numbers.

## Package

- Named PDF: `docs/ieee-build/cscwd-fjsp-agv-keyrev-named.pdf` — CreationDate 2026-11-29 10:05:30 CST Asia/Shanghai, 6 pages, letter, md5 `55d6bbce5bab15b88559d7ded6973e7f`.
- Blind PDF: `docs/ieee-build/cscwd-fjsp-agv-keyrev-blind.pdf` — CreationDate 2026-11-29 10:05:46 CST, 6 pages, letter, md5 `2027a1a6a8b3e6068c4bc6096d9476f0`.
- Freeze copies are byte-identical. Archive: `docs/ieee-build/archive-2026-11-29-1005-v8/`.
- Zips: `docs/submission-package/cscwd2027-named.zip`, `cscwd2027-blind.zip`, `cscwd2027-fjsp-agv-named.zip`, `cscwd2027-fjsp-agv-blind.zip`, and dated copies under `docs/submission-package/archive-2026-11-29-1005-v8/`.
- No EasyChair submit, no PR#1 merge, no force-push. Tag `v8-final` on the pushed commit.

## Leftover risks

- Meng 2025 Table VIII still unread (see placeholder above). Yao et al. detailed tables were also not newly obtained; the paper no longer repeats unread-full-text lab-log phrasing and cites the Yao abstract only.
- Same-wall-time last-iteration overshoot of about 0.21–0.32 s remains; T was not loosened.
- Mid-size LNS mean wall is inflated by two ~290 s Mk03 seeds.
- Diagnostic snap coverage is incomplete (87/280 official TR-LNS seeds have no snap file) and mixes V2 with TR-LNS; this is now stated in the paper.
- CSCWD 2027 anonymity is still UNKNOWN; both named and blind packages are provided.
- IEEEtran last-page columns are slightly unbalanced (acknowledgment in the left column, references in the right); no overlap, no overfull boxes.
- Two underfull `\hbox` warnings remain (bibliography / table caption); not overfull.
