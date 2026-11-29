# CSCWD 2027 submission package (v9) — DO NOT SUBMIT AUTOMATICALLY

This folder holds the v9 EasyChair package for

> *A Travel-Aware Route-Reconstruction Large Neighborhood Search for Flexible Job Shop Scheduling with AGVs*

The method is **TR-LNS** (Travel-Aware Route-Reconstruction Large Neighborhood Search). Official numbers are unchanged from the verified v8/v9 campaigns: on 28 EX instances, 110,000 decoder evaluations and ten seeds, TR-LNS attains a best/mean RPD of **1.83%/4.48%** versus Jia et al. 2025 IVNDGA Table 6 (13/28 ties, 49/280 hits, Layout1 22/70). Under a common target runtime, TR-LNS mean RPD is **4.36%**.

**Verified PDFs (do not regenerate for this packaging fix):**

| File | Pages | CreationDate (CST, Asia/Shanghai) | md5 |
|---|---|---|---|
| `cscwd-fjsp-agv-named.pdf` | 6, letter | 2026-11-29 14:57:27 | `3330b2f6cf3135033ab42ec6162ae917` |
| `cscwd-fjsp-agv-blind.pdf` | 6, letter | 2026-11-29 14:57:28 | `6865c6cea7be42713d66aa2da7c48469` |

Pinned public repo: https://github.com/SmartOptimization/fjsp-agv-cscwd (tag **v9**, commit `61cfd753c176362a1a61e1cb794166f6d704f7fd`). Prefer the **named** PDF (CSCWD 2027 anonymity still UNKNOWN). A later packaging-only commit may follow `61cfd75` to correct these extras; it must not move tag `v9` or change the PDFs.

**Do not submit this package from a bot.** The author clicks EasyChair submit. Do not merge Maxwellabc PR#1. Do not force-push.

## Zips

| Zip | Contents |
|---|---|
| `cscwd2027-named.zip` / `cscwd2027-blind.zip` | matching PDF/tex + `fair-v9-tables.tex` + `references.bib` + cover text |
| `cscwd2027-fjsp-agv-named.zip` / `cscwd2027-fjsp-agv-blind.zip` | same plus IEEEtran.cls, this README, REPRODUCIBILITY.md, SUBMIT-CHECKLIST.md, easychair-metadata.md, BUILD.md, and the v9 delta |

Compiling the `.tex` requires `fair-v9-tables.tex`, `references.bib`, and `figures/fig-route-matrix-gantt.pdf` (see `docs/ieee-build/`). IEEEtran conference, `pdflatex` + `bibtex`, Times/Nimbus Roman body.
