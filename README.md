# TR-LNS: Travel-Aware Route-Reconstruction Large Neighborhood Search for FJSP–AGV

Research code accompanying the CSCWD 2027 manuscript

> *A Travel-Aware Route-Reconstruction Large Neighborhood Search for Flexible Job Shop Scheduling with AGVs*

**Authors:** Junwen Ding, Bowei Wang, Zhipeng Lü (corresponding), Chunjiang Zhang, Xinyu Li, and Liang Gao.

The method in the paper is **TR-LNS** (`tr_lns`): a two-layer encoding `(S, M)` with earliest-delivery AGV assignment in the decoder and a neighborhood that reassigns machines for all operations of a job (probability 0.30, at most 64 routes; every decode is charged to the budget). There is no searchable AGV gene. Official numerical results below are taken from the verified v7/v8 campaigns and the official 60 s AutoDL trajectory campaign; they were recomputed from the raw CSVs and timestamped logs for the manuscript. The v12 text is an author, acknowledgment, figure, and wording revision of v11. No algorithm or campaign was changed.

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

Same evaluation budget of 110,000 decoder evaluations, unweighted RPD versus Jia et al. 2025 IVNDGA Table 6 (EX72 remains 61 in the primary column; a later published feasible record of 60 is reported as a sensitivity):

| Method | Best RPD | Mean RPD | Hits | Layout1 hits | Mean wall |
|---|---:|---:|---:|---:|---:|
| GA | 2.11% | 7.12% | 25/280 | 10/70 | 11.50 s |
| Conventional LNS | 1.86% | 4.58% | 54/280 | 21/70 | 10.43 s |
| V2 = TR-LNS (ED, NR) | 1.94% | 4.54% | 51/280 | 23/70 | 7.66 s |
| **TR-LNS** | **1.83%** | **4.48%** | **49/280** | **22/70** | **7.53 s** |

TR-LNS ties 13/28 IVNDGA bests (0 better, 15 worse). Jobset07 Layout1 best is 82, not the certified 81. Jobset08 Layout1 best is 97 (certified 91 is not hit). Wilcoxon signed-rank tests use Pratt's zero handling on the 28 instance means: TR-LNS vs LNS 14/1/13, *p*=0.308; vs V2 15/2/11, *p*=0.105; tests grouped by job set vs LNS *p*=0.258. Do not claim overall superiority over conventional LNS.

Under a common target runtime *T*=7.532256 s (the official TR-LNS mean wall) and a 300,000-evaluation cap (the 110k cap is not the stop rule here):

| Method | Best / Mean RPD | Hits | Mean wall | Mean evals |
|---|---:|---:|---:|---:|
| LNS | 1.86% / 4.48% | 56/280 | 7.851 s | 116066 |
| V2 | 1.85% / 4.48% | 54/280 | 7.743 s | 113822 |
| TR-LNS | 1.67% / 4.36% | 59/280 | 7.740 s | 113711 |

A separate unified 60 s time-budget experiment (Jia Table 6, 28 instances × 10 seeds × 4 methods, safety cap 10,000,000 evaluations) provides 10/30/60 s cuts from timestamped incumbents (not raw CSV walls). Raw logs: [`results/fair_v10_timebudget_autodl/`](results/fair_v10_timebudget_autodl/) (`runs.csv` md5 `fee3936e79d35355bd6d0205abe581d5`, 1120/1120, 0 errors). Analysis and figures: [`scripts/fjsp_agv_v13_consistency_and_figures.py`](scripts/fjsp_agv_v13_consistency_and_figures.py), [`docs/v13-notes/v13-data-consistency.md`](docs/v13-notes/v13-data-consistency.md), [`docs/ieee-build/wip-v13/figures/`](docs/ieee-build/wip-v13/figures/). The previously sent v12 package remains in [`docs/ieee-build/wip-v12/`](docs/ieee-build/wip-v12/).

| Cut | GA Best/Mean/Hits | LNS | V2 | TR-LNS |
|---|---|---|---|---|
| 10 s | 2.11% / 7.09% / 25 | 1.86% / 4.39% / 58 | 1.72% / 4.38% / 56 | 1.82% / 4.35% / 55 |
| 30 s | 1.35% / 6.53% / 33 | 0.89% / 2.90% / 106 | 1.23% / 3.14% / 86 | 1.19% / 3.09% / 93 |
| 60 s | 1.35% / 6.27% / 35 | **0.56% / 2.23% / 129** | 1.16% / 2.69% / 108 | 0.93% / 2.55% / 115 |

At 60 s, conventional LNS has the lower mean RPD. Wilcoxon (Pratt) on the 28 instance-mean RPDs: TR-LNS vs LNS 6/6/16, *p*=0.991. Do not claim overall superiority of TR-LNS over LNS. No method improves on a Jia Table 6 value at any cut.

Mid-size FAST Brandimarte (six instances, two AGVs, 5 seeds), unweighted mean ND: LNS 0.50%, TR-LNS 1.44%, V2 1.85%, GA 2.57%. Two Mk03 LNS seeds took about 290 s and inflate the LNS mean wall.

This is a **self reimplementation**. It is **not** official Han et al. (2024) solver code and **not** a numerical reproduction of that paper. Third-party [NSGA-II-FJSP-AGVs](https://github.com/aslongaslihappy/NSGA-II-FJSP-AGVs) is used only as an instance-format source and a magnitude check. Jia Table 6 remains the unified historical IVNDGA RPD reference (EX72=61 in the primary column; a sensitivity uses the later published feasible value 60). Meng et al. 2025 report, in the analysis following Table VIII, optimality proofs for EX71, EX81, EX72, EX82, EX73, EX83, EX74, and EX84, with EX72=60 and EX84=101. EX72=60 was replayed as feasible on the instance files used here; 61 is the IVNDGA reference only, not the current best-known or proved-optimal value.

The staged v13-final 6-page named and blind PDFs are in [`docs/ieee-build/wip-v13/`](docs/ieee-build/wip-v13/) (prefer named). The already-sent v12 PDFs remain in [`docs/ieee-build/wip-v12/`](docs/ieee-build/wip-v12/). Live v9 PDFs in `docs/ieee-build/` and the live submission zips were left untouched. Frozen tags: [`v8-final`](https://github.com/SmartOptimization/fjsp-agv-cscwd/tree/v8-final) and [`v9`](https://github.com/SmartOptimization/fjsp-agv-cscwd/releases/tag/v9). There is no `v12` or `v13` tag. See `docs/camera-ready-delta-2026-11-30-v13.md` and `docs/v13-notes/CHANGELOG.md`.

Because the 6-page PDF no longer includes the 28-instance detail table or the EX52 route-reconstruction figure, those materials live in the repository:

- Per-instance official EX results: [`docs/v9-notes/table-iv-per-instance.tex`](docs/v9-notes/table-iv-per-instance.tex) and [`docs/v9-notes/table-iv-cells.json`](docs/v9-notes/table-iv-cells.json)
- EX52 numerical example (matrix, Gantts, chromosomes, scripts): [`docs/v10-notes/ex52-route-example.md`](docs/v10-notes/ex52-route-example.md) and `results/literature/fig1-dynamic-verified.json`

## Layout

- `src/fjsp_agv/` — instance loader, travel-aware decoder (position / earliest-delivery modes), GA, official LNS / TR-LNS search, CP-SAT helpers, independent feasibility checker (`checker.py`)
- `scripts/` — protocol runners (`fjsp_agv_fair_v7.py`), Layout 1 CP-SAT certificates (`fjsp_agv_exact_bilge_v0.py`, `fjsp_agv_exact_bilge_v1.py`), and table/diagnosis/figure scripts (`fjsp_agv_v12_consistency_and_figures.py`). Do not run `fjsp_agv_fair_v7_tables.py` without arguments; it can overwrite discussion TeX.
- `tests/test_loader_decoder.py` — loader and decoder sanity checks
- `data/instances/` — Bilge / Brandimarte / supplementary Deroussi–Norre text; see `data/README.md` for provenance. Formal FAST source: https://fastmanufacturingproject.wordpress.com/2019/04/11/fjspt-instances/
- `results/fair_v7/` — official 28 EX, 110k evaluations: LNS, V2 (`tr_lns_dyn`), TR-LNS (`tr_lns`), 840/840
- `results/fair_v4_baselines/` — same-decoder GA (reused), 280/280
- `results/fair_v7_ablation/` — V1 (`tr_lns_pos`) and V3 (`tr_lns_route_pos`), 560/560
- `results/fair_v7_walltime/` — same-wall-time comparison, 840/840
- `results/fair_v7_midsize/` — FAST Brandimarte mid-size, 120/120
- `results/v7_diag/` — neighborhood-behavior diagnosis (not official tables)
- `results/fair_v10_timebudget_autodl/` — official 60 s campaign (raw `runs.csv` and 1120 trajectories)
- `results/literature/` — EX52 numerical-example witnesses
- `docs/ieee-build/wip-v13/` — staged v13-final 6-page named and blind PDF/LaTeX
- `docs/ieee-build/wip-v12/` — previously sent v12-final package (left unchanged)
- `docs/ieee-build/` — live v9 PDFs (leave intact until v12 is promoted)
- `docs/submission-package/staging-v13/` — staged v13 zips; live `cscwd2027-fjsp-agv-*.zip` is still v9. The v12 staging tree was left in place.

Do **not** overwrite official CSVs in `results/fair_v4*`, `fair_p0`, `fair_p1*`, `fair_v5_*`, `fair_v6_screen`, `fair_v7*`, or `results/fair_v10_timebudget_autodl/`. Do not write into the live local `results/fair_v10_timebudget/` campaign directory.

## Quick start

```bash
python -m pip install -r requirements.txt   # only required for Exact / OR-Tools
PYTHONPATH=src python tests/test_loader_decoder.py
```

Recompute the paper statistics and figures from the official raw logs (writes under `docs/ieee-build/wip-v13/` and `docs/v13-notes/`; does not overwrite official CSVs):

```bash
python scripts/fjsp_agv_v13_consistency_and_figures.py
```

The official 110k, wall-time, ablation, mid-size, and 60 s campaigns are already complete. Do not relaunch them to “refresh” the paper numbers.

## License

Original source code in this repository is released under the MIT License (see [`LICENSE`](LICENSE)). Third-party instance files and third-party code retain their original licenses and are not re-licensed by the authors of this repository. In particular, FAST / Kumar instance data and the third-party [NSGA-II-FJSP-AGVs](https://github.com/aslongaslihappy/NSGA-II-FJSP-AGVs) materials remain subject to the terms of their original sources.
