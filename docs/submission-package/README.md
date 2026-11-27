# CSCWD 2027 EasyChair package (**DO NOT SUBMIT**)

**Prepared:** 2026-11-28 00:44:11 CST Asia/Shanghai — 6-page v3 revision (official TJ-LNS = `tj_lns_dyn_route`; fair P1 + same-decoder baselines; Meng 2025; CP-SAT as independent verification; Fig. 1 Type B; EX72 published feasible record 60). Named PDF md5 `ebd12c7b80f88b3d447136e3c348b6b8`. Public code at https://github.com/SmartOptimization/fjsp-agv-cscwd. **No** EasyChair submit.

**Pages:** **6** ≤ 6, US Letter IEEEtran conference, no `\enlargethispage`, no overfull boxes.
**Anonymity** on the CSCWD 2027 CFP is still **UNKNOWN** (CSCWD 2026 was single-blind/named → **prefer named**; blind zip kept).

**Reproducibility:** see [`REPRODUCIBILITY.md`](./REPRODUCIBILITY.md), `results/fair_p1/`, `results/fair_p1_baselines/`, and the public repo. Root pointer: `/workspace/fjsp-agv-cscwd/README.md`. Delta: `docs/camera-ready-delta-2026-11-27-v3.md`.

The premature 23:14 CST package and 23:21 zips are in `archive-2026-11-27-2321-premature/` and must not be uploaded.

## Anonymity sources (checked 2026-11-27)

| URL | Finding |
|---|---|
| https://cscwd2027.dailyeliteevents.com.au/submission.html | no blind wording; 6 pages IEEE proceedings format; deadline extended to 30 Nov. 2026 |
| https://cscwd2027.dailyelitevents.com.au/CSCWD2027CFP.pdf | same; no conference-specific author kit, only “IEEE proceedings format” |
| https://www.ieee.org/conferences/publishing/templates | official IEEE conference US Letter LaTeX, conference mode |
| https://fyust.edu.cn/gjhyqk/cscwd2026/index.html | **single-blind** → include authors |

## Zips

| Zip | Contents |
|---|---|
| `cscwd2027-named.zip` / `cscwd2027-blind.zip` | matching PDF/tex + `fair-p1-tables.tex` + **cover** |
| `cscwd2027-fjsp-agv-named.zip` | named PDF/tex + `fair-p1-tables.tex` + IEEEtran + README/REPRODUCIBILITY/checklist/**cover**/metadata |
| `cscwd2027-fjsp-agv-blind.zip` | blind PDF/tex + same assets |

Figures (concept sketch and Algorithms 1–2) are TikZ / `algorithmic` in the `.tex`. Compiling the `.tex` also requires `fair-p1-tables.tex` in the same directory.

## Code

https://github.com/SmartOptimization/fjsp-agv-cscwd (public)

## DO NOT

- Do **not** submit to EasyChair from an agent.
- Do **not** merge `Maxwellabc/fjsp-agv-cscwd` PR #1.

## Official numbers (this build)

Same-budget study, 110,000 decoder evaluations, seeds {1–9, 42}, all incumbents auditor-feasible. Official TJ-LNS is `tj_lns_dyn_route` (dynamic AGV assignment + job-level route operator). Table I uses the same dynamic decoder for GA and conventional LNS (no job-route operator).

- Layout1: TJ-LNS attains 6/7 certified optima (23/70 runs); conventional LNS 6/7 (19/70); GA 6/7 (10/70).
- Jobset08 Layout1 official best is **96** (position-based v2 was 95; certified 91 is not hit). Jobset08 layouts: 96/85/87/106 vs Jia 91/80/84/101.
- 28 EX instances: TJ-LNS best equals published IVNDGA on **15/28**, never improves, lags on 13. Best (mean) RPD vs Jia is 1.60% (5.06%); vs Jia with EX72=60 it is 1.67% (5.12%).
- Position-based v2 comparison (archive `results/fair_p0/`): 2.63% (6.36%), 10 ties, 17/70 Layout1 hits.
- Table II ablation is on the earlier position-based decoder, without the official job-route operator, and is labelled as such. Under that stack and this budget, only joint repair hits Jobset07=81; that does not prove 81 is reachable only by joint repair.
