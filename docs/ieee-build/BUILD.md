# IEEE conference PDF build (CSCWD freeze)

**Measured 2026-11-28 00:44:11 CST Asia/Shanghai — 6-page v3 revision (official TJ-LNS = `tj_lns_dyn_route`; fair P1 + same-decoder baselines; Meng 2025; CP-SAT as independent verification; Fig. 1 Type B; EX72=60)**

## Output
- Official PDFs: `docs/ieee-build/cscwd-fjsp-agv-freeze-{named,blind,}.pdf` (byte-identical to `cscwd-fjsp-agv-keyrev-{named,blind}.pdf`)
- Source of truth: `cscwd-fjsp-agv-keyrev-named.tex` plus `fair-p1-tables.tex`. Named and freeze are identical; blind differs only in the author block.
- The 7-page 00:28 CST overflow build is archived at `docs/ieee-build/archive-2026-11-28-0028-7p/` (md5 `12a8a5aa0f9abaf824cfbfc5c959383d`) and must **not** be submitted.
- The premature 23:14 CST 6-page compile (invalid official-method decision) is archived at `docs/ieee-build/archive-2026-11-27-2314-premature/` (md5 `1a782573862dad4f704db3293642e248`) and must **not** be submitted.
- Class: local `IEEEtran.cls` (V1.8b conference)
- Engine: tectonic 0.15.0
- Figures: TikZ concept/neighborhood sketch (Fig. 1) and Algorithms 1–2 are compiled inside the tex.

## Build command
```bash
cd /workspace/fjsp-agv-cscwd/docs/ieee-build
# Tables already generated from completed CSVs; do not overwrite results CSVs.
# python3 /workspace/fjsp-agv-cscwd/scripts/fjsp_agv_fair_p1_tables.py
tectonic -X compile cscwd-fjsp-agv-keyrev-named.tex
tectonic -X compile cscwd-fjsp-agv-keyrev-blind.tex
pdfinfo cscwd-fjsp-agv-keyrev-named.pdf   # expect Pages: 6, letter
```

## Page count
- **6 pages** (letter, IEEEtran `conference` two-column), including references. CSCWD limit is 6.
- `\enlargethispage` is **not** used.
- Final named/blind compiles on 2026-11-28 00:44–00:45 CST had **no Overfull** boxes (underfull bibliography / vbox warnings only). Fig. 1 and Algorithms 1–2 are TikZ / `algorithmic` in the tex. DOI links use `hidelinks`.
- Named PDF: CreationDate 2026-11-28 00:44:11 CST, md5 `ebd12c7b80f88b3d447136e3c348b6b8`, 6 pages, letter.
- Blind PDF: CreationDate 2026-11-28 00:45:47 CST, md5 `e5ddc54bb31e467d44fe102c51ce3b75`, 6 pages, letter.

## Notes
- Author block uses the named author by default; a blind copy is kept because CSCWD 2027 anonymity is still UNKNOWN on the official CFP. Acknowledgment uses “The author”.
- Official method name: **TJ-LNS**, now the `tj_lns_dyn_route` configuration of LNS v3 (dynamic AGV assignment in the decoder + job-level route neighborhood at probability 0.30). Official experimental protocol: 110,000 evaluations, 10 seeds `{1–9, 42}`, same dynamic decoder for Table I (GA and conventional LNS without the job-route operator). Raw runs: `results/fair_p1/` (official TJ-LNS) and `results/fair_p1_baselines/` (GA, LNS). The Layout1 repair-mode ablation in Table II is from `results/fair_p0/` and is labelled as the earlier position-based stack, without the official job-route operator.
- `results/fair_p0/` remains the archive of the position-based v2 official tables (Best/Mean RPD 2.63%/6.36%, 10 ties, 17/70 Layout1 hits).
- Bibliography includes Meng et al. 2025 (`b17`, DOI 10.1109/TSMC.2025.3604355). EX72 has a published feasible record of 60 (Meng GitHub, replayed on our files). Meng Table VIII and Yao’s list of 15 proved EX instances remain unread.
- Public code: https://github.com/SmartOptimization/fjsp-agv-cscwd

## Bibliography
- Camera uses manual `thebibliography` in `.tex`.
- Mirror BibTeX: `refs.bib` (hygiene twin; **not** wired into tectonic build; no `.bbl`).
- Every numbered entry rechecked on Crossref 2026-11-27. CSCWD cites: [2] Lv 2024 and [16] Peng 2025. The 2010 Deroussi–Norre META workshop abstract has **no Crossref DOI** and was **not** added.
