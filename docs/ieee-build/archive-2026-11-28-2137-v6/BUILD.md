# IEEE conference PDF build (CSCWD freeze)

**Measured 2026-11-28 21:37:03 CST Asia/Shanghai — 6-page v6 revision (official method remains verified v4/v5 `tr_lns`; joint route-and-sequence neighbourhood not promoted; mid-size reported with per-instance ND; Grok Bot acknowledgment removed)**

## Output
- Official PDFs: `docs/ieee-build/cscwd-fjsp-agv-freeze-{named,blind,}.pdf` (byte-identical to `cscwd-fjsp-agv-keyrev-{named,blind}.pdf`)
- Source of truth: `cscwd-fjsp-agv-keyrev-named.tex` plus `fair-v5-tables.tex` and `fair-v5-discussion.tex`. Named and freeze are identical; blind differs only in the author block.
- The v5 14:31 CST 6-page build (md5 `bb4e55a4ce7482eff1ea85369b4412a3` / `7777e7b326fd95246b15c7c05d2ed9c6`) is archived at `docs/ieee-build/archive-2026-11-28-1431-v5/` and must **not** be submitted as v6.
- The v4 10:57 CST build (md5 `d6d0d58f122c7789f27ffe1e1286caea`) remains at `docs/ieee-build/archive-2026-11-28-1057-v4/`.
- Earlier v3 / 7-page / premature archives remain and must not be submitted.
- Class: local `IEEEtran.cls` (V1.8b conference). Engine: tectonic 0.15.0.
- `\enlargethispage` is **not** used. Final compiles had **no Overfull** boxes.

## Page count
- **6 pages**, letter, IEEEtran conference, including references.
- Named PDF: CreationDate 2026-11-28 21:37:03 CST, md5 `5f8a67423a395b7c9814d199ef17183f`.
- Blind PDF: CreationDate 2026-11-28 21:37:04 CST, md5 `26bd10c1fdd600d4cb8d67a375e3fb7f`.

## Official method
- **Keep verified v4/v5 `tr_lns`.** A joint job-level route-and-sequence neighbourhood (`use_job_route_seq`, default off) was screened on eight mixed EX cells × seeds {11,17,23} × V2 / TR-LNS / joint (`results/fair_v6_screen/`, 72/72, `n_errors=0`) and was **not** promoted: Wilcoxon on instance means joint vs TR-LNS 4/1/3 p=0.242, vs V2 5/0/3 p=0.438. The 28 EX and six mid-size official tables were **not** rerun.
- Official EX CSVs remain `results/fair_v4*`, `fair_p1_ablation/`, `fair_p0/`. Mid-size remains `results/fair_v5_midsize/`, now reported with per-instance normalized deviation vs the best method mean on that instance (LNS 0.72%, V2 1.22%, TR-LNS 1.64%, GA 1.83%).
- Diagnosis: `docs/v6-notes/p0-diagnosis.md`. Decision: `docs/v6-notes/joint-screen-decision.md`.
- The Grok Bot acknowledgment was removed at the author's request.

## Build command
```bash
cd /workspace/fjsp-agv-cscwd/docs/ieee-build
tectonic -X compile cscwd-fjsp-agv-keyrev-named.tex
tectonic -X compile cscwd-fjsp-agv-keyrev-blind.tex
pdfinfo cscwd-fjsp-agv-keyrev-named.pdf   # expect Pages: 6, letter
```

## Notes
- Author block uses the named author by default; a blind copy is kept because CSCWD 2027 anonymity is still UNKNOWN. There is no acknowledgment section in v6.
- Public code: https://github.com/SmartOptimization/fjsp-agv-cscwd
- Meng 2025 and Yao 2025 full papers were not obtained. IVNDGA Table 6 remains the primary literature column. Do not write that Meng proved EX71/81/72/82/73/83/74/84 optimal.
