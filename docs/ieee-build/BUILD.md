# IEEE conference PDF build (CSCWD freeze)

**Measured 2026-11-28 14:31:40 CST Asia/Shanghai — 6-page v5 revision (official method remains verified v4 `tr_lns`; FAST mid-size + Layout1 flag screen; Fig. 1 full matrix; Jia Section 3.1 wording; no Meng proved-optima claim)**

## Output
- Official PDFs: `docs/ieee-build/cscwd-fjsp-agv-freeze-{named,blind,}.pdf` (byte-identical to `cscwd-fjsp-agv-keyrev-{named,blind}.pdf`)
- Source of truth: `cscwd-fjsp-agv-keyrev-named.tex` plus `fair-v5-tables.tex` and `fair-v5-discussion.tex`. Named and freeze are identical; blind differs only in the author block.
- The v4 10:57 CST 6-page build (md5 `d6d0d58f122c7789f27ffe1e1286caea` / `868b7c4abca806b248ab1fedb3296010`) is archived at `docs/ieee-build/archive-2026-11-28-1057-v4/` and `docs/submission-package/archive-2026-11-28-1057-v4/` and must **not** be submitted as v5.
- The v3 00:44 CST 6-page build (md5 `ebd12c7b80f88b3d447136e3c348b6b8`) is archived at `docs/ieee-build/archive-2026-11-28-0044-v3/` and must **not** be submitted.
- The 7-page 00:28 CST overflow build is archived at `docs/ieee-build/archive-2026-11-28-0028-7p/` and must **not** be submitted.
- The premature 23:14 CST 6-page compile is archived at `docs/ieee-build/archive-2026-11-27-2314-premature/` and must **not** be submitted.
- Class: local `IEEEtran.cls` (V1.8b conference)
- Engine: tectonic 0.15.0
- Figures: TikZ neighborhood sketch (Fig. 1, full 3×3 job-5 matrix) and Algorithms 1–2 are compiled inside the tex.

## Build command
```bash
cd /workspace/fjsp-agv-cscwd/docs/ieee-build
# Tables come from completed CSVs; do not overwrite results/fair_v4*, fair_p0, or fair_p1*.
tectonic -X compile cscwd-fjsp-agv-keyrev-named.tex
tectonic -X compile cscwd-fjsp-agv-keyrev-blind.tex
pdfinfo cscwd-fjsp-agv-keyrev-named.pdf   # expect Pages: 6, letter
```

## Page count
- **6 pages** (letter, IEEEtran `conference` two-column), including references. CSCWD limit is 6.
- `\enlargethispage` is **not** used.
- Final named/blind compiles on 2026-11-28 14:31:40–14:31:41 CST had **no Overfull** boxes (underfull hbox warnings only). Fig. 1 and Algorithms 1–2 are TikZ / `algorithmic` in the tex. DOI links use `hidelinks`.
- Named PDF: CreationDate 2026-11-28 14:31:40 CST, md5 `bb4e55a4ce7482eff1ea85369b4412a3`, 6 pages, letter.
- Blind PDF: CreationDate 2026-11-28 14:31:41 CST, md5 `7777e7b326fd95246b15c7c05d2ed9c6`, 6 pages, letter.

## Official method (decision after v5 experiments)
- **Keep verified v4 `tr_lns`**: two-layer encoding $(S,M)$, earliest-delivery AGV assignment, job-level route neighborhood with uniform critical-job selection, bounded enumeration (at most 64 routes), fixed probability 0.30.
- A cheap Layout1 screen (`results/fair_v5_screen/`, 7 instances × 3 seeds × 4 methods, 84/84, `n_errors=0`) did **not** promote `tr_lns_bottleneck`, `tr_lns_adapt`, or `tr_lns_combo`. The v4 operator had the lowest unweighted mean of instance means (77.57 vs 77.81 / 77.81 / 77.86). The official runner may still list `tr_lns_combo` as a suite default; that is **not** the adopted method. The 28×10 EX tables were **not** rerun; they remain the verified v4 CSVs.
- Mid-size FAST Brandimarte (`results/fair_v5_midsize/`, Mk01, Mk02, Mk04, Mk05, Mk07, Mk03; 2 AGVs; 110,000 evaluations; 5 seeds; 120/120, `n_errors=0`) does **not** show a clearer job-route edge than on the 28 EX set. Unweighted mean of instance means: LNS 289.57, GA 291.30, V2 291.10, V4 292.57. Wilcoxon on six instance means, V4 vs V2: 3/0/3, p=0.8438.
- Mk08–Mk10 were reserved and not run. A same-wall-time V2 vs TR-LNS comparison was not run.

## Notes
- Author block uses the named author by default; a blind copy is kept because CSCWD 2027 anonymity is still UNKNOWN on the official CFP. Acknowledgment uses “The author” and retains the Grok Bot disclosure.
- Protocol for the 28 EX tables: 110,000 evaluations, 10 seeds `{1–9, 42}`, same decoder for GA and conventional LNS without the job-route operator. Raw runs: `results/fair_v4/` (V2 `tr_lns_dyn` and V4 `tr_lns`), `results/fair_v4_baselines/` (GA, LNS), `results/fair_p1_ablation/` (V3 `tr_lns_route_pos`). V1 is reused from `results/fair_p0/` method `tj_lns`.
- Bibliography includes Meng et al. 2025 (`b17`). EX72 has a published feasible record of 60 and EX84 of 101 (replayed on our files, reported separately if used). The full Meng 2025 paper and Yao 2025 paper were **not** obtained; do **not** write that Meng proved EX71/81/72/82/73/83/74/84 optimal.
- Public code: https://github.com/SmartOptimization/fjsp-agv-cscwd

## Bibliography
- Camera uses manual `thebibliography` in `.tex`.
- Mirror BibTeX: `refs.bib` (hygiene twin; **not** wired into tectonic build; no `.bbl`).
- Every numbered entry rechecked on Crossref 2026-11-27. CSCWD cites: [2] Lv 2024 and [16] Peng 2025. The 2010 Deroussi–Norre META workshop abstract has **no Crossref DOI** and was **not** added.
