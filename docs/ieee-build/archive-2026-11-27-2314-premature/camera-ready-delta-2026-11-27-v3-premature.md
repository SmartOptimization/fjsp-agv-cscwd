# Camera-ready delta — 2026-11-27 v3

**Stamp:** 2026-11-27 23:14:31 CST Asia/Shanghai (named PDF CreationDate). Blind compiled 23:18:31 CST.
**Source of truth:** `docs/ieee-build/cscwd-fjsp-agv-keyrev-named.tex` + `fair-p0-tables.tex`.
**Official method:** unchanged v2 TJ-LNS (`run_lns_v3`, position-based AGV genes, no job-route operator). Official tables reused from `results/fair_p0/` (budget 110,000, seeds `{1–9, 42}`).
**No EasyChair submit. No force-push. Maxwellabc PR#1 untouched.**

## Official method decision

A 3-seed encoding/route screen (`results/fair_p1_screen/`, 336/336 rows, seeds `{1,2,42}`) and a 10-seed confirmation (`results/fair_p1/`, 560/560 rows, seeds `{1–9, 42}`, methods `tj_lns_dyn` and `tj_lns_dyn_route` only) were compared with official 10-seed TJ-LNS in `results/fair_p0/`.

| Method (110k) | Best / Mean RPD vs Jia | better/tie/worse | Layout1 optima / hits |
|---|---|---|---|
| Official TJ-LNS, 10 seeds (`fair_p0`) | 2.63% / 6.36% | 0 / 10 / 18 | 6/7, 17/70 |
| `tj_lns_dyn`, 10 seeds (`fair_p1`) | 3.60% / 5.77% | 0 / 8 / 20 | 6/7, 13/70 |
| `tj_lns_dyn_route`, 10 seeds (`fair_p1`) | 3.15% / 5.41% | 0 / 8 / 20 | 6/7, 12/70 |
| `tj_lns_op` (3-seed screen only; different search shell) | 5.94% / 8.17% | 0 / 0 / 28 | 0/7 |

Dynamic assignment improves *mean* RPD, especially on Layout 2, but has a worse *best* RPD and fewer Layout1 hits. Operation-based encoding was clearly worse and was not confirmed at 10 seeds. Official TJ-LNS is therefore retained. Write-ups: `results/fair_p1_screen/summary.md`, `results/fair_p1/summary.md`. With the EX72 reference updated from Jia 61 to the published feasible record 60, official Best/Mean RPD become 2.69% / 6.43%.

## Fig. 1

The v2 126→110 example on \(O_{1,2}\) is Type A (an equal-cost machine move can precede the improving joint move). It was replaced by a Type B example, independently re-derived from the decoder and checker (`results/literature/fig1-verified.json`): Jobset01+Layout1, \(O_{1,3}\), incumbent \((M_4,\mathrm{AGV}\,2)=133\); every single-variable neighbour is strictly worse (135, 141, 137); joint moves reach 127 and 131. Sequential repair stays at 133 even if equal-cost moves are accepted. The paper does **not** claim that only joint repair can mathematically reach Jobset07=81.

## Paper changes (v2 → v3)

- CP-SAT, including EX81=91, repositioned as an **independent verification** under this paper’s model, not a first proof or main originality claim. Meng et al. 2025 is cited (`b17`, DOI 10.1109/TSMC.2025.3604355, vol. 55, no. 11, pp. 8455–8468). Yao 2025 is used only for the abstract facts (15 EX proved; FJSPT7 proved); the 15 instances are not named.
- EX72 (Jobset07+Layout2): Jia IVNDGA 61 is kept in Table III with a dagger; a later published feasible record of 60 (Meng GitHub, replayed on our files) is reported, and both RPD sets are given in the abstract and the text.
- Fig. 1 replaced by the Type B 133→127 example; Algorithm 1 now has a budget check and an equal-makespan tie-break (first enumerated pair). Algorithm 2 and official parameters were added. AGV-wait scores are described as the job waiting for delivery, not the vehicle waiting at pickup. Critical-path ties follow all equally tight predecessors.
- English nits from the review: “The main challenge is to design a neighborhood…”, “There remains scope for improving…”, “A closely related approach is…”, “This study has several limitations.”, Acknowledgment “The author”, no “Job-level reconstruction is not included” in the Introduction, no “larger open case in the discussion”. Abstract compressed to about 213 words.
- DOI hyperlink borders removed (`\hypersetup{hidelinks}`).
- Exactly 6 pages, US Letter, no `\enlargethispage`, no overfull boxes.

## PDFs and zips

| File | Notes |
|---|---|
| `docs/ieee-build/cscwd-fjsp-agv-keyrev-named.pdf` | CreationDate 2026-11-27 23:14:31 CST, 6 pages letter, 120662 bytes, md5 `1a782573862dad4f704db3293642e248` |
| `docs/ieee-build/cscwd-fjsp-agv-keyrev-blind.pdf` | CreationDate 2026-11-27 23:18:31 CST, 6 pages letter, md5 `23aeb67128827d69a3bc46f48af2e708` |
| Freeze copies | `docs/ieee-build/cscwd-fjsp-agv-freeze{-named,-blind,}.pdf` (named freeze is byte-identical to keyrev-named) |
| Submission PDFs | `docs/submission-package/cscwd-fjsp-agv-{named,blind}.pdf` |
| Zips (include `fair-p0-tables.tex`) | `docs/submission-package/cscwd2027-named.zip`, `cscwd2027-blind.zip`, `cscwd2027-fjsp-agv-named.zip`, `cscwd2027-fjsp-agv-blind.zip` |

## Remaining gaps

- Full Meng 2025 and Yao 2025 PDFs were not obtained (IEEE / ResearchGate blocked). Table VIII proofs (EX71/81/72/82/73/83/74/84) and Yao’s 15 proved EX instances remain **unread**; proof language was not updated beyond the abstract facts and the independent-verification repositioning.
- All-28 ablation with paired tests, operator-behavior statistics, and mid-size public instances (MFJST / MKT / Mt10* with published identity only) were not added to this 6-page revision.
- `/workspace/fjsp-agv-cscwd` has no `.git`. Push, if performed, uses the existing clone (last known main `fe88954`) with fast-forward only.
