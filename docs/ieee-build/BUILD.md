# v9-final (2026-11-29 14:57 CST Asia/Shanghai)

Official IEEEtran conference project compiled with **pdflatex + bibtex** (not tectonic). Body font: NimbusRomNo9L (Times). Letter, 6 pages, no `\enlargethispage`, no Overfull boxes.

- Named: `cscwd-fjsp-agv-keyrev-named.pdf`  CreationDate 2026-11-29 14:57:27 CST, md5 `3330b2f6cf3135033ab42ec6162ae917`
- Blind: `cscwd-fjsp-agv-keyrev-blind.pdf`  CreationDate 2026-11-29 14:57:28 CST, md5 `6865c6cea7be42713d66aa2da7c48469`
- Sources: `docs/ieee-build/wip-v9/` (class IEEEtran 1.8b, `references.bib`, `fair-v9-tables.tex`, figures)
- Official method unchanged (v8 TR-LNS). Official CSVs not overwritten.
- Archives: `archive-2026-11-29-1457-v9/`. Leave v6/v7/v8 archives intact.

---

# IEEE conference PDF build (CSCWD freeze)

**Measured 2026-11-29 10:05:30 CST Asia/Shanghai — 6-page v8-final submission package (data consistency; Algorithm 2 and wall-time documentation; Neighborhood Behavior Analysis; Fig. 2 removed; public repo URL restored; Grok Bot acknowledgment kept). Official algorithm unchanged.**

## Output
- Official PDFs: `docs/ieee-build/cscwd-fjsp-agv-freeze-{named,blind}.pdf` (byte-identical to `cscwd-fjsp-agv-keyrev-{named,blind}.pdf`)
- Source of truth: `cscwd-fjsp-agv-keyrev-named.tex` plus `fair-v8-tables.tex`. Named and freeze are identical; blind differs only in the author block.
- The v7 02:19 CST 6-page build (md5 `317e8fe7e58d22b4d7d58203b4be3776` / `5920ab6d92d7fc67db367fdb6d4fc7e3`) is archived at `docs/ieee-build/archive-2026-11-29-0219-v7/` and must **not** be overwritten.
- The v6 21:37 CST 6-page build (md5 `5f8a67423a395b7c9814d199ef17183f` / `26bd10c1fdd600d4cb8d67a375e3fb7f`) is archived at `docs/ieee-build/archive-2026-11-28-2137-v6/` and must **not** be overwritten.
- Class: local `IEEEtran.cls` (V1.8b conference). Engine: tectonic 0.15.0.
- `\enlargethispage` is **not** used. Final compiles had **no Overfull** boxes.

## Page count
- **6 pages**, letter, IEEEtran conference, including references and the Acknowledgment.
- Named PDF: CreationDate 2026-11-29 10:05:30 CST, md5 `55d6bbce5bab15b88559d7ded6973e7f`.
- Blind PDF: CreationDate 2026-11-29 10:05:46 CST, md5 `2027a1a6a8b3e6068c4bc6096d9476f0`.

## Official method
- Official method remains `tr_lns`. No algorithm change in v8. Public repo: https://github.com/SmartOptimization/fjsp-agv-cscwd tag `v8-final`.
- Wilcoxon signed-rank tests in the paper and scripts use Pratt's zero handling.

## Build (WIP first)
```
cd docs/ieee-build/wip-v8
cp ../cscwd-fjsp-agv-keyrev-named.tex ../fair-v8-tables.tex ../IEEEtran.cls .
# create blind by replacing the author block only
tectonic -X compile cscwd-fjsp-agv-keyrev-named.tex
tectonic -X compile cscwd-fjsp-agv-keyrev-blind.tex
pdfinfo cscwd-fjsp-agv-keyrev-named.pdf   # expect Pages: 6, letter
```

---


<!-- previous BUILD history follows -->

# IEEE conference PDF build (CSCWD freeze)

**Measured 2026-11-29 02:19:57 CST Asia/Shanghai — 6-page v7 FINAL submission candidate (correctness fixes applied; official 28 EX / ablation / mid-size / wall-time rerun into `results/fair_v7*`; Grok Bot acknowledgment restored; comparison figure added)**

## Output
- Official PDFs: `docs/ieee-build/cscwd-fjsp-agv-freeze-{named,blind}.pdf` (byte-identical to `cscwd-fjsp-agv-keyrev-{named,blind}.pdf`)
- Source of truth: `cscwd-fjsp-agv-keyrev-named.tex` plus `fair-v7-tables.tex` and `figures/v7-comparison.pdf`. Named and freeze are identical; blind differs only in the author block.
- The v6 21:37 CST 6-page build (md5 `5f8a67423a395b7c9814d199ef17183f` / `26bd10c1fdd600d4cb8d67a375e3fb7f`) is archived at `docs/ieee-build/archive-2026-11-28-2137-v6/` and must **not** be overwritten or submitted as v7.
- Earlier v5 / v4 / v3 / 7-page / premature archives remain and must not be submitted.
- Class: local `IEEEtran.cls` (V1.8b conference). Engine: tectonic 0.15.0.
- `\enlargethispage` is **not** used. Final compiles had **no Overfull** boxes.

## Page count
- **6 pages**, letter, IEEEtran conference, including references and the restored Acknowledgment.
- Named PDF: CreationDate 2026-11-29 02:19:57 CST, md5 `317e8fe7e58d22b4d7d58203b4be3776`.
- Blind PDF: CreationDate 2026-11-29 02:20:28 CST, md5 `5920ab6d92d7fc67db367fdb6d4fc7e3`.

## Official method
- Official method remains `tr_lns` (two-layer $(S,M)$, earliest-delivery assignment, job-level route reconstruction with $p=0.30$, cap 64, uniform critical-job selection). The joint neighbourhood was **not** promoted.
- v7 applied the required critical-path tightness rule and the walking-`current` SA/elite fix. These change official search, so official tables were rerun in `results/fair_v7/`, `results/fair_v7_ablation/`, `results/fair_v7_midsize/`, and `results/fair_v7_walltime/`. Do **not** roll back the code to recover v6 headlines.
- Official 28 EX (110,000 evaluations, 10 seeds, vs Jia Table 6): LNS 1.86%/4.58% 54/280 L1 21/70 wall 10.43 s; V2 1.94%/4.54% 51/280 L1 23/70 7.66 s; TR-LNS 1.83%/4.48% 49/280 L1 22/70 7.53 s; GA reused from `results/fair_v4_baselines/` 2.11%/7.12% 25/280 L1 10/70 11.50 s (witness in `results/v7_diag/ga-reuse-witness.json`). Wilcoxon TR-LNS vs LNS $p=0.308$ (n.s.).
- Ablation: V1 (`tr_lns_pos`) 2.81%/6.84% 18/280 L1 9/70; V3 (`tr_lns_route_pos`) 2.69%/6.54% 28/280 L1 16/70.
- Mid-size unweighted mean ND: LNS 0.50%, TR-LNS 1.44%, V2 1.85%, GA 2.57%.
- Same-wall-time ($T=7.53$ s): complete 840/840 after a 02:55 CST resume of 10 Jobset09 Layout4 TR-LNS seeds (first 830 rows unchanged). LNS 1.86%/4.48% 56/280 wall 7.85 s; V2 1.85%/4.48% 54/280 7.74 s; TR-LNS 1.67%/4.36% 59/280 7.74 s (evals 113711). Wilcoxon TR-LNS vs LNS $p=0.277$ (n.s.), vs V2 $p=0.042$. Last-iteration overshoot ~0.21–0.32 s is documented. Not folded into official evaluation-budget tables.
- The v5 Grok Bot Acknowledgment is restored. Fig. 1 wording is “local optimum with respect to single-operation machine reassignment”.

## Build command
Compile in a side directory (or after backing up live PDFs). Do not overwrite a verified PDF until Pages=6 and the tables match the CSVs.

```bash
cd /workspace/fjsp-agv-cscwd/docs/ieee-build/wip-v7
cp ../cscwd-fjsp-agv-keyrev-named.tex ../fair-v7-tables.tex ../IEEEtran.cls .
mkdir -p figures && cp ../figures/v7-comparison.pdf figures/
tectonic -X compile cscwd-fjsp-agv-keyrev-named.tex
tectonic -X compile cscwd-fjsp-agv-keyrev-blind.tex
pdfinfo cscwd-fjsp-agv-keyrev-named.pdf   # expect Pages: 6, letter
```

## Notes
- Author block uses the named author by default; a blind copy is kept because CSCWD 2027 anonymity is still UNKNOWN.
- Public code: https://github.com/SmartOptimization/fjsp-agv-cscwd
- Meng 2025 and Yao 2025 full papers were not obtained. IVNDGA Table 6 remains the primary literature column. Do not write that Meng proved EX71/81/72/82/73/83/74/84 optimal.
