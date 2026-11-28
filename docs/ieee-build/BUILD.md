# IEEE conference PDF build (CSCWD freeze)

**Measured 2026-11-28 10:57:45 CST Asia/Shanghai — 6-page v4 revision (TR-LNS = earliest-delivery decoder + job-level route; fair v4 + same-decoder baselines + 2×2 ablation; new Fig. 1; EX72 published feasible record 60)**

## Output
- Official PDFs: `docs/ieee-build/cscwd-fjsp-agv-freeze-{named,blind,}.pdf` (byte-identical to `cscwd-fjsp-agv-keyrev-{named,blind}.pdf`)
- Source of truth: `cscwd-fjsp-agv-keyrev-named.tex` plus `fair-v4-tables.tex` and `fair-v4-discussion.tex`. Named and freeze are identical; blind differs only in the author block.
- The v3 00:44 CST 6-page build (md5 `ebd12c7b80f88b3d447136e3c348b6b8`) is archived at `docs/ieee-build/archive-2026-11-28-0044-v3/` and must **not** be submitted as v4.
- The 7-page 00:28 CST overflow build is archived at `docs/ieee-build/archive-2026-11-28-0028-7p/` and must **not** be submitted.
- The premature 23:14 CST 6-page compile is archived at `docs/ieee-build/archive-2026-11-27-2314-premature/` and must **not** be submitted.
- Class: local `IEEEtran.cls` (V1.8b conference)
- Engine: tectonic 0.15.0
- Figures: TikZ neighborhood sketch (Fig. 1) and Algorithms 1–2 are compiled inside the tex.

## Build command
```bash
cd /workspace/fjsp-agv-cscwd/docs/ieee-build
# Tables already generated from completed CSVs; do not overwrite results CSVs.
# python3 /workspace/fjsp-agv-cscwd/scripts/fjsp_agv_fair_v4_tables.py
tectonic -X compile cscwd-fjsp-agv-keyrev-named.tex
tectonic -X compile cscwd-fjsp-agv-keyrev-blind.tex
pdfinfo cscwd-fjsp-agv-keyrev-named.pdf   # expect Pages: 6, letter
```

## Page count
- **6 pages** (letter, IEEEtran `conference` two-column), including references. CSCWD limit is 6.
- `\enlargethispage` is **not** used.
- Final named/blind compiles on 2026-11-28 10:57:45–10:57:46 CST had **no Overfull** boxes (underfull bibliography / vbox warnings only). Fig. 1 and Algorithms 1–2 are TikZ / `algorithmic` in the tex. DOI links use `hidelinks`.
- Named PDF: CreationDate 2026-11-28 10:57:45 CST, md5 `d6d0d58f122c7789f27ffe1e1286caea`, 6 pages, letter.
- Blind PDF: CreationDate 2026-11-28 10:57:46 CST, md5 `868b7c4abca806b248ab1fedb3296010`, 6 pages, letter.

## Notes
- Author block uses the named author by default; a blind copy is kept because CSCWD 2027 anonymity is still UNKNOWN on the official CFP. Acknowledgment uses “The author”.
- Method name: **TR-LNS**, the `tr_lns` configuration (earliest-delivery AGV assignment in the decoder + job-level route neighborhood at probability 0.30, at most 64 routes). Protocol: 110,000 evaluations, 10 seeds `{1–9, 42}`, same decoder for GA and conventional LNS without the job-route operator. Raw runs: `results/fair_v4/` (V2 `tr_lns_dyn` and V4 `tr_lns`), `results/fair_v4_baselines/` (GA, LNS), `results/fair_p1_ablation/` (V3 `tr_lns_route_pos`). V1 is reused from `results/fair_p0/` method `tj_lns`.
- `results/fair_p1/` and `results/fair_p1_baselines/` remain the v3 archive (Best/Mean RPD 1.60%/5.06% and v3 baseline hits). They were not overwritten and are **not** the v4 official numbers.
- Bibliography includes Meng et al. 2025 (`b17`). EX72 has a published feasible record of 60 (replayed on our files). Meng Table VIII and Yao’s list of 15 proved EX instances remain unread.
- Public code: https://github.com/SmartOptimization/fjsp-agv-cscwd

## Bibliography
- Camera uses manual `thebibliography` in `.tex`.
- Mirror BibTeX: `refs.bib` (hygiene twin; **not** wired into tectonic build; no `.bbl`).
- Every numbered entry rechecked on Crossref 2026-11-27. CSCWD cites: [2] Lv 2024 and [16] Peng 2025. The 2010 Deroussi–Norre META workshop abstract has **no Crossref DOI** and was **not** added.
