# CSCWD 2027 staged v12-final package — DO NOT SUBMIT AUTOMATICALLY

Staged 2026-11-30 (Asia/Shanghai). This is the formal submission candidate: an author, acknowledgment, figure, and wording revision of v11-final. It is **not** the live recommended submission until the parent verifies the PDFs and promotes v12. Live v9 PDFs and `docs/submission-package/cscwd2027-fjsp-agv-named.zip` / `blind.zip` were left untouched. Tag `v12` has not been created. Yanni Wang is not in the author list.

Title: *A Travel-Aware Route-Reconstruction Large Neighborhood Search for Flexible Job Shop Scheduling with AGVs*

Named authors (order): Junwen Ding, Bowei Wang, Zhipeng Lü* (corresponding, zhipeng.lv@hust.edu.cn), Chunjiang Zhang, Xinyu Li, Liang Gao.

Method: **TR-LNS**. Official 110k-evaluation headlines are unchanged (best/mean RPD **1.83%/4.48%** versus Jia et al. 2025 IVNDGA Table 6; 13/28 ties; 49/280 hits; Layout1 22/70). The 10/30/60 s study is a separate unified 60 s trajectory experiment. At the 60 s cut, conventional LNS attains a lower mean RPD than TR-LNS (0.56%/2.23%, 129/280 hits vs TR-LNS 0.93%/2.55%, 115/280). The paper does not claim overall superiority over LNS or IVNDGA.

**Verified 6-page letter PDFs (IEEEtran conference 1.8b, pdflatex+bibtex, NimbusRomNo9L body, no Type 3):**

| File | Pages | CreationDate (CST, Asia/Shanghai) | md5 |
|---|---|---|---|
| `cscwd-fjsp-agv-named.pdf` | 6, letter | 2026-11-30 18:45:32 | `7709a864fb34db91c22169ae71c7c003` |
| `cscwd-fjsp-agv-blind.pdf` | 6, letter | 2026-11-30 18:45:34 | `d8dd153853aff54b404729816df5617f` |

Do not submit this package from a bot. The author clicks EasyChair submit. Do not merge Maxwellabc PR#1. Do not force-push. Do not move tags `v9` or `v8-final`. Do not create tag `v12` until the parent verifies the PDFs.

The named PDF includes the six-author block, corresponding-author mark, NSFC Grant 62572210, HUST Grant 2025JCYJ021, and the Grok Bot AI disclosure. The blind PDF uses anonymous authors and omits the identifying funding sentence, but keeps the AI disclosure.

## Zips

| Zip | Contents |
|---|---|
| `cscwd2027-named.zip` / `cscwd2027-blind.zip` | matching PDF/tex + `fair-v12-tables.tex` + `references.bib` + `figures/` (convergence and box-paired) |
| `cscwd2027-fjsp-agv-named.zip` / `cscwd2027-fjsp-agv-blind.zip` | same plus `IEEEtran.cls`, this README, REPRODUCIBILITY.md, SUBMIT-CHECKLIST.md, and the v12 delta |

Sources used to compile also live in `docs/ieee-build/wip-v12/`.
