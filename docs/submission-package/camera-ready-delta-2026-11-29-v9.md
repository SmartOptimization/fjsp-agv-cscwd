# Camera-ready delta — v9 (2026-11-29, Asia/Shanghai)

v8-final remains frozen as tag `v8-final` / commit `2c9e1f4e82fb4b15af15088b66783fc4c2a20778`, named md5 `55d6bbce5bab15b88559d7ded6973e7f`. Official CSVs were not overwritten. Official method remains verified v8 TR-LNS; no large new experiments and no CTR/VND promotion.

## P0 completed

1. **Official IEEE conference template / pdflatex.** The v8 PDF was Latin Modern because it was built with tectonic. v9 starts from `\documentclass[conference]{IEEEtran}` (IEEEtran 1.8b, identical md5 in TeX Live, CTAN, and the project), compiled with `pdflatex` + `bibtex`. Body font is NimbusRomNo9L (Times clone). IEEE’s 2024 zip at ieee.org was blocked by CloudFront WAF (HTTP 202 challenge, empty body); the official class used is IEEEtran 1.8b + `bare_conf` conference mode. No `geometry`, no manual leading compression, no body-font shrinking, no `\enlargethispage`. Letter 612×792 pt, exactly 6 pages, no Overfull boxes. CSCWD 2027 submission page (checked 2026-11-29): English, IEEE proceedings format, ≤6 pages incl. refs/figures, PDF; A4 vs letter unspecified. Not submitted.

2. **Naming.** Formal name: Travel-Aware Route-Reconstruction Large Neighborhood Search (TR-LNS). First definition uses the required sentence. Variants: GA; Conventional LNS; V1 = TR-LNS (POS, NR); V2 = TR-LNS (ED, NR); V3 = TR-LNS (POS, JR); V4 = TR-LNS.

3. **Public repo.** README and REPRODUCIBILITY.md rewritten to official v7/v8/v9 numbers (not the stale 1.51%/4.20% / TJ-LNS text). GitHub description updated to “TR-LNS: Travel-Aware Route-Reconstruction Large Neighborhood Search for FJSP–AGV (CSCWD 2027)”. Tag `v9` is applied after this package is pushed.

4. **Bibliography.** Full `\cite` + IEEEtran BibTeX (first-citation order; intro no longer starts at [15]). FAST FJSPT database cited formally. Brandimarte is vol. 41, no. 3, pp. 157–183 (Crossref). NSGA-II-FJSP-AGVs lists maintainer `aslongaslihappy` and access date 29 Nov. 2026. All 17 entries are cited. Report: `docs/v9-notes/v9-bibliography.md`.

5. **Meng 2025.** Full text / Table VIII still not obtained (ResearchGate and IEEE Xplore failed). Paper cites the abstract and the public supplement (EX72=60, EX84=101) once; no invented OPT claims.

6. **Data consistency.** Regenerated from raw CSVs (`scripts/fjsp_agv_v9_consistency.py`, Pratt, sample std). Headlines unchanged and verified. Report: `docs/v9-notes/v9-data-consistency.md`.

7. **Diagnosis reanalysis.** 461 = 239 TR-LNS + 222 V2; uniqueness by (instance, S, M) → 420 unique, 41 shared; all six escapes are residual (6/393 = 1.53%; 2/203 TR-LNS, 4/190 V2); 5 unique escapes. Cap-64 and selection-bias caveats kept. Final-snapshot write in `lns_v3.py` was patched so future runs always save the final incumbent (search logic unchanged). Existing official snaps were not rerun. Report: `docs/v9-notes/v9-diagnosis.md`.

8. **IV-E xref.** The pointer to Section V-F (mid-size) for screen/bottleneck/stall results was removed; the text now says those preliminary screens did not improve stably and were not adopted.

9. **Figures.** Fig. 1 is a vector colour matrix + machine/AGV Gantt from `results/literature/fig1-dynamic-verified.json` (EX52, job 5; incumbent (M2,M2)=57, improving (M4,M4)=56; “local optimum with respect to single-operation machine reassignment”). A Best-RPD heatmap was generated from Table IV cells (`docs/ieee-build/wip-v9/figures/fig-best-rpd-heatmap.pdf`) but was left in the repository to hold the paper at 6 pages without leading compression. The 28-instance detail table is also in the repo: `docs/v9-notes/table-iv-per-instance.tex`. Scripts: `scripts/fjsp_agv_v9_figures.py`.

## P1 not started

Given the deadline and the need to freeze a correct 6-page Times PDF, CTR, a Jia-inspired VND, and 10/30/60 s trajectory cuts were not launched. If those are still wanted they are post-v9 work. Official TR-LNS is unchanged.

## Package

Named and blind 6-page letter PDFs, freeze copies byte-identical, v9 archive, slim/fat zips, this delta, data-consistency and bibliography reports. ff-only push; tag `v9` after the package is on `origin/main`.

Packaging-only follow-up: submission-package README, SUBMIT-CHECKLIST, easychair-metadata, and easychair-cover-text were corrected after parent review; the verified v9 PDFs and tag v9 were not changed.
