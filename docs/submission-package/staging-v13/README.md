# CSCWD 2027 staged v13-final package — DO NOT SUBMIT AUTOMATICALLY

Staged 2026-11-30 (Asia/Shanghai). This is the formal submission candidate: a pre-submission revision of the already-sent v12-final paper. It is **not** the live recommended submission until the parent verifies the PDFs and promotes v13. Live v9 PDFs and `docs/submission-package/cscwd2027-fjsp-agv-named.zip` / `blind.zip` were left untouched, as was the sent v12 tree under `docs/ieee-build/wip-v12/`. Tag `v13` has not been created. Yanni Wang is not in the author list.

Title: *A Travel-Aware Route-Reconstruction Large Neighborhood Search for Flexible Job Shop Scheduling with AGVs*

Named authors (order): Junwen Ding, Bowei Wang, Zhipeng Lü* (corresponding, zhipeng.lv@hust.edu.cn), Chunjiang Zhang, Xinyu Li, Liang Gao.

Method: **TR-LNS**. Official 110k-evaluation headlines are unchanged (best/mean RPD **1.83%/4.48%** versus Jia et al. 2025 IVNDGA Table 6; 13/28 ties; 49/280 hits; Layout1 22/70). The 10/30/60 s study is a separate unified 60 s trajectory experiment. At the 60 s cut, conventional LNS attains a lower mean RPD than TR-LNS (0.56%/2.23%, 129/280 hits vs TR-LNS 0.93%/2.55%, 115/280). The paper does not claim overall superiority over LNS or IVNDGA.

v13 changes vs v12: the two Grok Bot Acknowledgment sentences were deleted (named ACK is funding only and ends after Grant 2025JCYJ021; the blind version has no ACK section); best values in Tables I–VI are bolded honestly, including LNS and V2 wins; official numbers, bibliography fields, and figure files were re-checked and not numerically changed.

**Verified 6-page letter PDFs (IEEEtran conference 1.8b, pdflatex+bibtex, NimbusRomNo9L body, no Type 3):**

| File | Pages | CreationDate (CST, Asia/Shanghai) | md5 |
|---|---|---|---|
| `cscwd-fjsp-agv-named.pdf` | 6, letter | 2026-11-30 19:23:46 | `30c0914ca79595b6d2716b3fe66fedb4` |
| `cscwd-fjsp-agv-blind.pdf` | 6, letter | 2026-11-30 19:23:54 | `35e8581b99574a8f127251985cb9082e` |

Do not submit this package from a bot. The author clicks EasyChair submit. Do not merge Maxwellabc PR#1. Do not force-push. Do not move tags `v9` or `v8-final`. Do not create tag `v13` until the parent verifies the PDFs.

The named PDF includes the six-author block, corresponding-author mark, and NSFC Grant 62572210 / HUST Grant 2025JCYJ021. It does not mention Grok Bot. The blind PDF uses anonymous authors and omits the identifying funding / ACK section.

## Zips

| Zip | Contents |
|---|---|
| `cscwd2027-named.zip` / `cscwd2027-blind.zip` | matching PDF/tex + `fair-v13-tables.tex` + `references.bib` + `figures/` (convergence and box-paired) |
| `cscwd2027-fjsp-agv-named.zip` / `cscwd2027-fjsp-agv-blind.zip` | same plus `IEEEtran.cls`, this README, REPRODUCIBILITY.md, SUBMIT-CHECKLIST.md, and the v13 delta |

Sources used to compile also live in `docs/ieee-build/wip-v13/`.
