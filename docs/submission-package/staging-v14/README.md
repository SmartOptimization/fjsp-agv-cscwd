# CSCWD 2027 staged v14-final package — DO NOT SUBMIT AUTOMATICALLY

Staged 2026-11-30 (Asia/Shanghai). This is the formal submission candidate: a small pre-submission revision of the already-sent v13-final paper. It is **not** the live recommended submission until the parent verifies the PDFs. Live v9 PDFs and `docs/submission-package/cscwd2027-fjsp-agv-named.zip` / `blind.zip` were left untouched, as was the sent v13 tree under `docs/ieee-build/wip-v13/`. No new tag has been created. Yanni Wang is not in the author list.

Title: *A Travel-Aware Route-Reconstruction Large Neighborhood Search for Flexible Job Shop Scheduling with AGVs*

Named authors (order): Junwen Ding, Bowei Wang, Zhipeng Lü* (corresponding, zhipeng.lv@hust.edu.cn), Chunjiang Zhang, Xinyu Li, Liang Gao.

Method: **TR-LNS**. Official 110k-evaluation headlines are unchanged (best/mean RPD **1.83%/4.48%** versus Jia et al. 2025 IVNDGA Table 6; 13/28 ties; 49/280 hits; Layout1 22/70). The 10/30/60 s study is a separate unified 60 s trajectory experiment. At the 60 s cut, conventional LNS attains a lower mean RPD than TR-LNS (0.56%/2.23%, 129/280 hits vs TR-LNS 0.93%/2.55%, 115/280). The paper does not claim overall superiority over LNS or IVNDGA.

v14 changes vs v13 are small: light English polish, short clarifications (equal-weight RPD, Table V 5/358, mid-size two AGVs, uncorrected Wilcoxon tests), and a proceedings-name typography fix in [1]. Official numbers were rechecked and not changed.

**Verified 6-page letter PDFs (IEEEtran conference 1.8b, pdflatex+bibtex, NimbusRomNo9L body, no Type 3):**

| File | Pages | CreationDate (CST, Asia/Shanghai) | md5 |
|---|---|---|---|
| `cscwd-fjsp-agv-named.pdf` | 6, letter | 2026-11-30 20:09:52 | `764e626e8c2c731f19731cdc7307c5fb` |
| `cscwd-fjsp-agv-blind.pdf` | 6, letter | 2026-11-30 20:10:01 | `325d7fb2c969dbc3ce3039ac82ea9d6c` |

Do not submit this package from a bot. The author clicks EasyChair submit. Do not merge Maxwellabc PR#1. Do not force-push. Do not move tags `v9` or `v8-final`. Do not create a new tag until the parent verifies the PDFs.

The named PDF includes the six-author block, corresponding-author mark, and NSFC Grant 62572210 / HUST Grant 2025JCYJ021. The named Acknowledgment contains only the funding paragraph. The blind PDF uses anonymous authors and omits the identifying funding / ACK section.

## Zips

| Zip | Contents |
|---|---|
| `cscwd2027-named.zip` / `cscwd2027-blind.zip` | matching PDF/tex + `fair-v14-tables.tex` + `references.bib` + `figures/` (convergence and box-paired) |
| `cscwd2027-fjsp-agv-named.zip` / `cscwd2027-fjsp-agv-blind.zip` | same plus `IEEEtran.cls`, this README, REPRODUCIBILITY.md, SUBMIT-CHECKLIST.md, and the v14 delta |

Sources used to compile also live in `docs/ieee-build/wip-v14/`.
