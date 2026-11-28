# CSCWD 2027 EasyChair package (**DO NOT SUBMIT**)

**Prepared:** 2026-11-28 14:31:40 CST Asia/Shanghai — 6-page v5 revision (official method remains verified v4 `tr_lns`; FAST mid-size + Layout1 screen; Fig. 1 full matrix; Jia Section 3.1 wording). Named PDF md5 `bb4e55a4ce7482eff1ea85369b4412a3`. Public code at https://github.com/SmartOptimization/fjsp-agv-cscwd. **No** EasyChair submit.

**Pages:** **6** ≤ 6, US Letter IEEEtran conference, no `\enlargethispage`, no overfull boxes.
**Anonymity** on the CSCWD 2027 CFP is still **UNKNOWN** (CSCWD 2026 was single-blind/named → **prefer named**; blind zip kept).

**Reproducibility:** see [`REPRODUCIBILITY.md`](./REPRODUCIBILITY.md), official EX CSVs in `results/fair_v4/`, `results/fair_v4_baselines/`, `results/fair_p1_ablation/`, and V1 archive `results/fair_p0/`; mid-size in `results/fair_v5_midsize/`; screen in `results/fair_v5_screen/`. Root pointer: `/workspace/fjsp-agv-cscwd/README.md`. Delta: `docs/camera-ready-delta-2026-11-28-v5.md`.

The v4 10:57 CST package (md5 `d6d0d58f122c7789f27ffe1e1286caea`) is in `archive-2026-11-28-1057-v4/` and must not be uploaded as v5. The v3 00:44 CST package (md5 `ebd12c7b80f88b3d447136e3c348b6b8`) is in `archive-2026-11-28-0044-v3/`. The premature 23:14 CST package remains in `archive-2026-11-27-2321-premature/`.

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
| `cscwd2027-named.zip` / `cscwd2027-blind.zip` | matching PDF/tex + `fair-v5-tables.tex` + `fair-v5-discussion.tex` + **cover** |
| `cscwd2027-fjsp-agv-named.zip` | named PDF/tex + table/discussion tex + IEEEtran + README/REPRODUCIBILITY/checklist/**cover**/metadata |
| `cscwd2027-fjsp-agv-blind.zip` | blind PDF/tex + same assets |

Figures (concept sketch and Algorithms 1–2) are TikZ / `algorithmic` in the `.tex`. Compiling the `.tex` also requires `fair-v5-tables.tex` and `fair-v5-discussion.tex` in the same directory.
