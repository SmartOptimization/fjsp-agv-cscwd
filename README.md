# TJ-LNS: Travel-aware Joint-repair Large Neighborhood Search for FJSP–AGV

Research code accompanying the CSCWD 2027 paper

> *A Travel-Aware Joint-Repair Large Neighborhood Search for Flexible Job Shop Scheduling with AGVs*

The official method in the paper is **TJ-LNS**, now the `tj_lns_dyn_route` configuration of LNS v3: a unified travel-aware decoder that assigns each transport to the vehicle that can finish delivery earliest, together with a job-level machine-route neighborhood. The three-layer chromosome is still `(S, M, A)`; official search ignores the AGV genes.

The computational study in the current 6-page manuscript is a **same-budget** comparison: 110,000 decoder evaluations, ten seeds `{1,...,9,42}`, GA vs conventional LNS vs official TJ-LNS, all using the same dynamic AGV assignment, on all 28 EX instances (7 jobsets × 4 layouts). Official TJ-LNS alone uses the job-level route operator. A Layout1 ablation of machine-only, AGV-only, sequential, and joint repair is reported on the earlier position-based decoder and is labelled as such. Raw official runs are in `results/fair_p1/` and `results/fair_p1_baselines/`. The position-based v2 archive remains in `results/fair_p0/` (filter `budget==110000`).

Headline results vs Jia et al. 2025 IVNDGA: best/mean RPD 1.60% (5.06%), or 1.67% (5.12%) with EX72=60; 0 better, 15 ties, 13 worse. Layout1 hits: official TJ-LNS 23/70, conventional LNS 19/70, GA 10/70 (all 6/7 instances). Jobset08 Layout1 official best is 96 (position-based v2 was 95); the certified 91 is not hit.

This is a **self reimplementation**. It is **not** official Han et al. (2024) solver code and **not** a numerical reproduction of that paper. Third-party [NSGA-II-FJSP-AGVs](https://github.com/aslongaslihappy/NSGA-II-FJSP-AGVs) is used only as an instance-format source and a magnitude check. Meng 2025 Table VIII and Yao 2025’s list of 15 proved EX instances were not read.

The compiled 6-page named PDF (CreationDate 2026-11-28 00:44:11 CST, md5 `ebd12c7b80f88b3d447136e3c348b6b8`) is in `paper/` and `docs/submission-package/` (prefer named; CSCWD 2027 anonymity still UNKNOWN). See `docs/camera-ready-delta-2026-11-27-v3.md`.

## Layout

- `src/fjsp_agv/` — instance loader, travel-aware decoder (position / operation / dynamic AGV modes), GA, TJ-LNS (LNS v1–v3 official path), later intensifiers, CP-SAT model
- `scripts/` — protocol runners (`fjsp_agv_fair_p1.py`, `fjsp_agv_fair_p1_baselines.py`, archive `fjsp_agv_fair_p0.py`), Exact certificates, and post-protocol experiments
- `tests/test_loader_decoder.py` — loader and decoder sanity checks
- `data/instances/` — Bilge / Brandimarte / supplementary Deroussi–Norre text; see `data/README.md` for provenance
- `results/fair_p1/` — official TJ-LNS (`tj_lns_dyn_route` and `tj_lns_dyn`), 110k / 10-seed
- `results/fair_p1_baselines/` — same-decoder GA and conventional LNS, 110k / 10-seed
- `results/fair_p0/` — position-based v2 official archive and Table II ablation (filter `budget==110000`)
- `paper/` — current 6-page named and blind PDF/LaTeX and `fair-p1-tables.tex`
- `REPRODUCIBILITY.md` — smoke commands and honesty notes

## Quick start

```bash
python -m pip install -r requirements.txt   # only required for Exact / OR-Tools
PYTHONPATH=src python tests/test_loader_decoder.py
```

Do not relaunch the completed 110k studies; the CSVs above are complete. Rebuild official tables with `PYTHONPATH=src python3 scripts/fjsp_agv_fair_p1_tables.py`.

## Instances

Public FAST tables: https://fastmanufacturingproject.wordpress.com/2019/04/11/fjspt-instances/

The files in this repository are the third-party NSGA-II copies that we actually ran, checked against those FAST/Kumar tables. See `data/README.md`.

## License

Research code released to support review and reproduction of the paper. Instance files remain subject to the terms of their original sources (FAST / Kumar / the third-party NSGA-II repository).
