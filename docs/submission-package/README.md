# CSCWD 2027 EasyChair package (**DO NOT SUBMIT**)

**Prepared:** 2026-11-28 10:57:45 CST Asia/Shanghai — 6-page v4 revision (Scheme A / TR-LNS; two-layer $(S,M)$; earliest-delivery decoder; job-level route reconstruction; $2\times 2$ ablation; same-decoder GA/LNS on all 28 EX instances). Named PDF md5 `d6d0d58f122c7789f27ffe1e1286caea`. Public code at https://github.com/SmartOptimization/fjsp-agv-cscwd. **No** EasyChair submit.

**Pages:** **6** ≤ 6, US Letter IEEEtran conference, no `\enlargethispage`, no overfull boxes.
**Anonymity** on the CSCWD 2027 CFP is still **UNKNOWN** (CSCWD 2026 was single-blind/named → **prefer named**; blind zip kept).

**Reproducibility:** see [`REPRODUCIBILITY.md`](./REPRODUCIBILITY.md), `results/fair_v4/`, `results/fair_v4_baselines/`, `results/fair_p1_ablation/`, and V1 archive `results/fair_p0/`. Root pointer: `/workspace/fjsp-agv-cscwd/README.md`. Delta: `docs/camera-ready-delta-2026-11-28-v4.md`.

The v3 00:44 CST package (md5 `ebd12c7b80f88b3d447136e3c348b6b8`) is in `archive-2026-11-28-0044-v3/` and must not be uploaded as v4. The premature 23:14 CST package remains in `archive-2026-11-27-2321-premature/`.

## Anonymity sources (checked 2026-11-27)

| URL | Finding |
|---|---|
| https://cscwd2027.dailyelitevents.com.au/submission.html | no blind wording; 6 pages IEEE proceedings format; deadline extended to 30 Nov. 2026 |
| https://cscwd2027.dailyelitevents.com.au/CSCWD2027CFP.pdf | same; no conference-specific author kit, only “IEEE proceedings format” |
| https://www.ieee.org/conferences/publishing/templates | official IEEE conference US Letter LaTeX, conference mode |
| https://fyust.edu.cn/gjhyqk/cscwd2026/index.html | **single-blind** → include authors |

## Zips

| Zip | Contents |
|---|---|
| `cscwd2027-named.zip` / `cscwd2027-blind.zip` | matching PDF/tex + `fair-v4-tables.tex` + `fair-v4-discussion.tex` + **cover** |
| `cscwd2027-fjsp-agv-named.zip` | named PDF/tex + table/discussion tex + IEEEtran + README/REPRODUCIBILITY/checklist/**cover**/metadata |
| `cscwd2027-fjsp-agv-blind.zip` | blind PDF/tex + same assets |

Figures (concept sketch and Algorithms 1–2) are TikZ / `algorithmic` in the `.tex`. Compiling the `.tex` also requires `fair-v4-tables.tex` and `fair-v4-discussion.tex` in the same directory.

## Code

https://github.com/SmartOptimization/fjsp-agv-cscwd (public)

## DO NOT

- Do **not** submit to EasyChair from an agent.
- Do **not** merge `Maxwellabc/fjsp-agv-cscwd` PR #1.

## Official numbers (this build)

Same-budget study, 110,000 decoder evaluations, seeds {1–9, 42}, all incumbents auditor-feasible. The proposed algorithm is TR-LNS (`tr_lns`: earliest-delivery assignment + job-level route). Table I and the all-28 summary use the same earliest-delivery decoder for GA and conventional LNS (no job-route operator). Table II is the $2\times 2$ ablation on all 28 instances.

- Layout1: TR-LNS attains 6/7 certified optima (23/70 runs); conventional LNS 6/7 (18/70); GA 6/7 (10/70).
- Jobset08 Layout1 proposed best is **97** (position-based V1 was 95; v3 official was 96; certified 91 is not hit). Jobset08 layouts: 97/85/86/106 vs Jia 91/80/84/101.
- 28 EX instances: TR-LNS best equals published IVNDGA on **17/28**, never improves, lags on 11. Best (mean) RPD vs Jia is 1.51% (4.20%); with EX72=60 it is 1.57% (4.26%).
- Same-decoder all-28: GA 2.11% (7.12%), 25/280 hits, 11.50 s; LNS 1.87% (4.59%), 49/280 hits, 11.39 s; TR-LNS 1.51% (4.20%), 60/280 hits, 12.37 s. Wilcoxon on 28 mean makespans, TR-LNS < LNS: p=0.00166 (17/5/6).
- $2\times 2$ vs Jia: V1 2.63%/6.36% (17/70 L1 hits); V2 1.67%/4.23% (20/70); V3 2.31%/6.14% (20/70; only 5/7 Layout1 instances); V4 1.51%/4.20% (23/70). Most of the mean-RPD gain from V1 to V4 is already in V2. V4 vs V2 mean 13/2/13 (p=0.4949, not significant). Layout1 Best RPD regresses from 0.63% (V1) to 0.94% (V4) because Jobset08 goes 95→97.
