# Camera-ready delta — 2026-11-27 v3 (completed 2026-11-28)

**Stamp:** 2026-11-28 00:44:11 CST Asia/Shanghai  
**Named PDF:** `docs/ieee-build/cscwd-fjsp-agv-keyrev-named.pdf`  
**CreationDate:** 2026-11-28 00:44:11 CST  
**Pages:** 6 (letter, IEEEtran conference)  
**md5:** `ebd12c7b80f88b3d447136e3c348b6b8`  
**Blind PDF:** `docs/ieee-build/cscwd-fjsp-agv-keyrev-blind.pdf` (CreationDate 2026-11-28 00:45:47 CST, md5 `e5ddc54bb31e467d44fe102c51ce3b75`, 6 pages, letter). Blind differs only in the author block.  
**No** `\enlargethispage`. **No** overfull boxes. Acknowledgment: “The author”. DOI links: `hidelinks`.

This file replaces an earlier premature draft, compiled before `results/fair_p1/` was complete, that used invalid unfinished-run figures and incorrectly stated that official TJ-LNS was not replaced. That draft must not be used. A later 7-page compile at 2026-11-28 00:28:05 CST (md5 `12a8a5aa0f9abaf824cfbfc5c959383d`) is archived at `docs/ieee-build/archive-2026-11-28-0028-7p/` and must not be submitted. The premature 23:14 CST 6-page PDF (md5 `1a782573862dad4f704db3293642e248`) is archived at `docs/ieee-build/archive-2026-11-27-2314-premature/`.

**Official method:** TJ-LNS is now the `tj_lns_dyn_route` configuration of LNS v3: the decoder assigns each transport to the vehicle that can finish delivery earliest (ties: smaller vehicle index), and a job-level machine-route neighborhood is applied with probability 0.30 (at most 64 randomly chosen routes; evaluations charged to the budget).

## Official numbers (recomputed from completed CSVs)

Protocol: 110,000 decoder evaluations, seeds `{1–9, 42}`, all rows feasible, `n_errors=0`. Official TJ-LNS: `results/fair_p1/` (560/560, finished 2026-11-27 23:32 CST). Same-decoder GA and conventional LNS: `results/fair_p1_baselines/` (560/560, finished 2026-11-28 00:20 CST; no job-route operator). Position-based v2 archive and Table II ablation: `results/fair_p0/` (filter `budget==110000`).

| Comparison | Best / Mean RPD | better / tie / worse | Layout1 optima, hits |
|---|---|---|---|
| Official TJ-LNS (`tj_lns_dyn_route`) vs Jia IVNDGA | 1.60% (5.06%), i.e. 1.6039 / 5.0594 | 0 / 15 / 13 | 6/7, 23/70 |
| Same, with EX72 reference 60 | 1.67% (5.12%), i.e. 1.6664 / 5.1244 | 0 / 15 / 13 | — |
| Position-based v2 official (`fair_p0`) vs Jia | 2.63% (6.36%), i.e. 2.6272 / 6.3599 | 0 / 10 / 18 | 6/7, 17/70 |

Table I, same dynamic decoder, Layout1 vs CP-SAT: official TJ-LNS 23/70, conventional LNS 19/70, GA 10/70 (all three reach 6/7 instances). Mean runtimes on Layout1: GA 8.53 s, LNS 7.51 s, TJ-LNS 8.35 s; over all 28 instances: 8.58 s, 7.69 s, 8.46 s. Jobset08 Layout1 official best is **96** (position-based was 95); certified 91 is still not hit. Jobset08 layouts: 96 / 85 / 87 / 106 versus Jia 91 / 80 / 84 / 101. Layout2 remains weakest (official Best/Mean 2.85% / 7.36%).

Honesty that remains in the paper: 0 values better than Jia; 96 vs 95 on J08-L1; the Table II ablation is labelled as the position-based stack without the official job-route operator; Meng 2025 Table VIII and Yao 2025’s list of 15 proved EX instances are unread; Layout1 CP-SAT certificates are independent verifications, not first proofs.

## Writing and packaging changes in this 6-page build

- Reused the good v3 writing already in the named tex (Meng 2025 `b17`; CP-SAT as independent verification; EX72=60 dagger; Fig. 1 Type B, Jobset01+Layout1, \(O_{1,3}\), 133→127; Algorithm 1 budget and equal-makespan tie-break; Algorithm 2 and official parameters; “The author”; `hidelinks`).
- Replaced method/results claims with the completed official `tj_lns_dyn_route` numbers above. Abstract is 218 words and uses 23/70, 19, 10, 15/28, 1.60% (5.06%), and 1.67% (5.12%) with EX72=60.
- Tightened Related Work, Algorithm 2 / parameter prose, table notes, and the last-page discussion/limitations so that references [1]–[17] fit on page 6. Fig. 1, Algorithm 1, and Tables I–III were kept.
- Tables: `docs/ieee-build/fair-p1-tables.tex` (generated from the completed CSVs; `fair-p0-tables.tex` kept as a v2 archive).
- Freeze copies: `docs/ieee-build/cscwd-fjsp-agv-freeze{,-named,-blind}.{pdf,tex}`.
- Submission package: `docs/submission-package/` (current PDFs dated 00:44/00:45 CST, four zips including `fair-p1-tables.tex`). The 23:14/23:18 PDFs and 23:21 zips were moved to `docs/submission-package/archive-2026-11-27-2321-premature/`.

## Remaining gaps (not solved in this package)

- Meng 2025 Table VIII and Yao 2025’s 15 proved EX instances were not read (full PDFs were not obtained).
- The all-28 repair-mode ablation was not repeated on the official dynamic + job-route stack; Table II is the position-based ablation, labelled as such.
- No mid-size public instances (FJSPT/MFJS/MKT) were added.

## Do not

- Do not submit to EasyChair from an agent.
- Do not merge `Maxwellabc/fjsp-agv-cscwd` PR #1.
- Do not deliver the 23:14 CST or 00:28 CST (7-page) PDFs as the revision.
