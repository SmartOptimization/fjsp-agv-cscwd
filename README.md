# TR-LNS: Travel-Aware Route-Reconstruction Large Neighborhood Search for FJSP–AGV

Research code accompanying the CSCWD 2027 paper

> *A Travel-Aware Route-Reconstruction Large Neighborhood Search for Flexible Job Shop Scheduling with AGVs*

The method in the paper is **TR-LNS** (`tr_lns`): a two-layer encoding `(S, M)` with earliest-delivery AGV assignment in the decoder and a job-level machine-route neighbourhood (probability 0.30, at most 64 routes; every decode is charged to the budget). There is no searchable AGV gene. Official results below are from the verified v7/v8 campaigns (identical algorithm); they were regenerated from the raw CSVs for the v9 manuscript.

Ablation names used in the paper:

| Label in tables | Meaning |
|---|---|
| GA | Genetic algorithm, same earliest-delivery decoder, no route operator |
| Conventional LNS / LNS | LNS shell, earliest-delivery, no job-level route reconstruction |
| V1 = TR-LNS (POS, NR) | Position-based vehicle assignment, no job-level route reconstruction |
| V2 = TR-LNS (ED, NR) | Earliest-delivery, no job-level route reconstruction |
| V3 = TR-LNS (POS, JR) | Position-based assignment with the job-level route operator |
| V4 = TR-LNS | Official method: earliest-delivery and job-level route reconstruction |

## Official headlines (28 EX instances, 10 seeds `{1,…,9,42}`)

Same evaluation budget of 110,000 decoder evaluations, unweighted RPD versus Jia et al. 2025 IVNDGA Table 6 (EX72 still 61 in the primary column; a later published feasible record of 60 is reported as a sensitivity):

| Method | Best RPD | Mean RPD | Hits | Layout1 hits | Mean wall |
|---|---:|---:|---:|---:|---:|
| GA | 2.11% | 7.12% | 25/280 | 10/70 | 11.50 s |
| Conventional LNS | 1.86% | 4.58% | 54/280 | 21/70 | 10.43 s |
| V2 = TR-LNS (ED, NR) | 1.94% | 4.54% | 51/280 | 23/70 | 7.66 s |
| **TR-LNS** | **1.83%** | **4.48%** | **49/280** | **22/70** | **7.53 s** |

TR-LNS ties 13/28 IVNDGA bests (0 better, 15 worse). Jobset07 Layout1 best is 82, not the certified 81. Jobset08 Layout1 best is 97 (certified 91 is not hit). Wilcoxon signed-rank tests use Pratt's zero handling on the 28 instance means: TR-LNS vs LNS 14/1/13, *p*=0.308; vs V2 15/2/11, *p*=0.105; jobset-grouped vs LNS *p*=0.258. Do not claim overall superiority over conventional LNS.

Under a common target runtime *T*=7.532256 s (the official TR-LNS mean wall) and a 300,000-evaluation cap (the official 110k cap is not the stop rule here):

| Method | Best / Mean RPD | Hits | Mean wall | Mean evals |
|---|---:|---:|---:|---:|
| LNS | 1.86% / 4.48% | 56/280 | 7.851 s | 116066 |
| V2 | 1.85% / 4.48% | 54/280 | 7.743 s | 113822 |
| TR-LNS | 1.67% / 4.36% | 59/280 | 7.740 s | 113711 |

Wall-time TR-LNS vs V2 is *p*=0.042 (Pratt; would be 0.056 with Wilcox zeros). This is limited evidence; jobset-grouped tests are not significant. Actual mean walls overshoot *T* by about 0.21 s (V2, TR-LNS) and 0.32 s (LNS). No run reached the 300k cap.

Mid-size FAST Brandimarte (six instances, two AGVs, 5 seeds), unweighted mean ND: LNS 0.50%, TR-LNS 1.44%, V2 1.85%, GA 2.57%. Two Mk03 LNS seeds took about 290 s and inflate the LNS mean wall.

This is a **self reimplementation**. It is **not** official Han et al. (2024) solver code and **not** a numerical reproduction of that paper. Third-party [NSGA-II-FJSP-AGVs](https://github.com/aslongaslihappy/NSGA-II-FJSP-AGVs) is used only as an instance-format source and a magnitude check. Jia Table 6 remains the primary literature column. Meng et al. 2025 is cited from the published abstract and a public supplement (EX72=60 and EX84=101, the latter already equal to Jia); instance-level Table VIII optimality claims were not independently verified from the full text here.

The compiled 6-page named PDF of the current manuscript is in `docs/ieee-build/` (prefer named; CSCWD 2027 anonymity still UNKNOWN). Frozen tags: [`v8-final`](https://github.com/SmartOptimization/fjsp-agv-cscwd/tree/v8-final) (commit `2c9e1f4`) and [`v9`](https://github.com/SmartOptimization/fjsp-agv-cscwd/releases/tag/v9) (commit `61cfd75`; also [tree/v9](https://github.com/SmartOptimization/fjsp-agv-cscwd/tree/v9)). See `docs/camera-ready-delta-2026-11-29-v9.md`.

Because the 6-page PDF no longer includes the 28-instance detail table or the EX52 route-reconstruction figure, those materials live in the repository:

- Per-instance official EX results: [`docs/v9-notes/table-iv-per-instance.tex`](docs/v9-notes/table-iv-per-instance.tex) and [`docs/v9-notes/table-iv-cells.json`](docs/v9-notes/table-iv-cells.json)
- EX52 numerical example (matrix, Gantts, chromosomes, scripts): [`docs/v10-notes/ex52-route-example.md`](docs/v10-notes/ex52-route-example.md) and `results/literature/fig1-dynamic-verified.json`

## Layout

- `src/fjsp_agv/` — instance loader, travel-aware decoder (position / operation / dynamic AGV modes), GA, LNS v1–v3 (official path is dynamic + job-route), later intensifiers, CP-SAT model, independent feasibility checker (`checker.py`)
- `scripts/` — protocol runners (`fjsp_agv_fair_v7.py` and table/diagnosis/figure scripts). Do not run `fjsp_agv_fair_v7_tables.py` without arguments; it can overwrite discussion TeX.
- `tests/test_loader_decoder.py` — loader and decoder sanity checks
- `data/instances/` — Bilge / Brandimarte / supplementary Deroussi–Norre text; see `data/README.md` for provenance. Formal FAST source: https://fastmanufacturingproject.wordpress.com/2019/04/11/fjspt-instances/
- `results/fair_v7/` — official 28 EX, 110k evaluations: LNS, V2 (`tr_lns_dyn`), TR-LNS (`tr_lns`), 840/840
- `results/fair_v4_baselines/` — same-decoder GA (reused), 280/280
- `results/fair_v7_ablation/` — V1 (`tr_lns_pos`) and V3 (`tr_lns_route_pos`), 560/560
- `results/fair_v7_walltime/` — same-wall-time comparison, 840/840
- `results/fair_v7_midsize/` — FAST Brandimarte mid-size, 120/120
- `results/v7_diag/` — neighbourhood-behaviour diagnosis (not official tables)
- `results/literature/` — Fig. 1 witnesses
- `docs/ieee-build/` — current 6-page named and blind PDF/LaTeX; archives of v6/v7/v8 must be left intact
- `docs/submission-package/` — submission zips (prefer named)
- `REPRODUCIBILITY.md` — smoke commands and honesty notes

Do **not** overwrite official CSVs in `results/fair_v4*`, `fair_p0`, `fair_p1*`, `fair_v5_*`, `fair_v6_screen`, or `fair_v7*`.

## Quick start

```bash
python -m pip install -r requirements.txt   # only required for Exact / OR-Tools
PYTHONPATH=src python tests/test_loader_decoder.py
```

## License

Research code released to support review and reproduction of the paper. Instance files remain subject to the terms of their original sources (FAST / Kumar / the third-party NSGA-II repository).
