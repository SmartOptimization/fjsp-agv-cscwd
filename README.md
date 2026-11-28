# TR-LNS: Travel-aware Large Neighborhood Search with Job-Level Route Reconstruction for FJSP–AGV

Research code accompanying the CSCWD 2027 paper

> *A Travel-Aware Large Neighborhood Search with Job-Level Route Reconstruction for Flexible Job Shop Scheduling with AGVs*

The proposed method in the paper is **TR-LNS**, the `tr_lns` configuration of LNS v3: a two-layer encoding `(S, M)` with earliest-delivery AGV assignment in the decoder, together with a job-level machine-route neighborhood (probability 0.30, at most 64 routes, every decode charged to the budget). There is no searchable AGV gene in the proposed search.

The computational study in the current 6-page manuscript is a **same-budget** comparison: 110,000 decoder evaluations, ten seeds `{1,...,9,42}`, on all 28 EX instances (7 jobsets × 4 layouts). GA and conventional LNS use the same earliest-delivery decoder and do not use the job-level route operator. A 2×2 ablation on all 28 instances compares position vs earliest-delivery assignment and the presence or absence of job-level routes. Raw official runs are in `results/fair_v4/` (V2 `tr_lns_dyn` and V4 `tr_lns`) and `results/fair_v4_baselines/` (GA, LNS). V3 (`tr_lns_route_pos`) is in `results/fair_p1_ablation/`. The position-based predecessor V1 is reused from `results/fair_p0/` method `tj_lns` (filter `budget==110000`). The v3 archives `results/fair_p1/` and `results/fair_p1_baselines/` were not overwritten and are not the v4 official numbers.

Headline results vs Jia et al. 2025 IVNDGA: TR-LNS best/mean RPD 1.51% (4.20%), or 1.57% (4.26%) with EX72=60; 0 better, 17 ties, 11 worse. Layout1 hits: TR-LNS 23/70, conventional LNS 18/70, GA 10/70 (all 6/7 instances). Jobset08 Layout1 proposed best is 97 (position-based V1 was 95); the certified 91 is not hit. Most of the mean-RPD gain from V1 (2.63%/6.36%) to V4 is already present in V2 (1.67%/4.23%); the job-route operator is a modest Best-RPD / Layout1 hit-rate edge (V4 vs V2 means 13/2/13, Wilcoxon p=0.4949).

This is a **self reimplementation**. It is **not** official Han et al. (2024) solver code and **not** a numerical reproduction of that paper. Third-party [NSGA-II-FJSP-AGVs](https://github.com/aslongaslihappy/NSGA-II-FJSP-AGVs) is used only as an instance-format source and a magnitude check. Meng 2025 Table VIII and Yao 2025’s list of 15 proved EX instances were not read.

The compiled 6-page named PDF (CreationDate 2026-11-28 10:57:45 CST, md5 `d6d0d58f122c7789f27ffe1e1286caea`) is in `docs/ieee-build/` and `docs/submission-package/` (prefer named; CSCWD 2027 anonymity still UNKNOWN). See `docs/camera-ready-delta-2026-11-28-v4.md`.

## Layout

- `src/fjsp_agv/` — instance loader, travel-aware decoder (position / operation / dynamic AGV modes), GA, LNS v1–v3 (proposed path is dynamic + job-route), later intensifiers, CP-SAT model
- `scripts/` — protocol runners (`fjsp_agv_fair_v4.py`, `fjsp_agv_fair_v4_tables.py`, archives `fjsp_agv_fair_p0.py` / `fjsp_agv_fair_p1.py`), Exact certificates, and post-protocol experiments
- `tests/test_loader_decoder.py` — loader and decoder sanity checks
- `data/instances/` — Bilge / Brandimarte / supplementary Deroussi–Norre text; see `data/README.md` for provenance
- `results/fair_v4/` — V2 (`tr_lns_dyn`) and proposed V4 (`tr_lns`), 110k / 10-seed
- `results/fair_v4_baselines/` — same-decoder GA and conventional LNS, 110k / 10-seed
- `results/fair_p1_ablation/` — V3 (`tr_lns_route_pos`), 110k / 10-seed
- `results/fair_p0/` — position-based V1 archive (`tj_lns`, filter `budget==110000`)
- `results/fair_p1/`, `results/fair_p1_baselines/` — v3 archives, not the v4 official numbers
- `docs/ieee-build/` — current 6-page named and blind PDF/LaTeX, `fair-v4-tables.tex`, and `fair-v4-discussion.tex`
- `docs/submission-package/` — submission zips (prefer named)
- `REPRODUCIBILITY.md` — smoke commands and honesty notes

## Quick start

```bash
python -m pip install -r requirements.txt   # only required for Exact / OR-Tools
PYTHONPATH=src python tests/test_loader_decoder.py
```

Do not relaunch the completed 110k studies; the CSVs above are complete. Rebuild official tables with `PYTHONPATH=src python3 scripts/fjsp_agv_fair_v4_tables.py`. Do not overwrite `results/fair_p0/`, `results/fair_p1/`, or `results/fair_p1_baselines/`.

## Instances

Public FAST tables: https://fastmanufacturingproject.wordpress.com/2019/04/11/fjspt-instances/

The files in this repository are the third-party NSGA-II copies that we actually ran, checked against those FAST/Kumar tables. See `data/README.md`.

## License

Research code released to support review and reproduction of the paper. Instance files remain subject to the terms of their original sources (FAST / Kumar / the third-party NSGA-II repository).
