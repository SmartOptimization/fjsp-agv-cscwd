# TJ-LNS: Travel-aware Joint-repair Large Neighborhood Search for FJSP–AGV

Research code accompanying the CSCWD 2027 paper

> *A Travel-Aware Joint-Repair Large Neighborhood Search for Flexible Job Shop Scheduling with AGVs*

The official method in the paper is **TJ-LNS** (LNS v3 in this repository) on a unified travel-aware decoder with a three-layer chromosome `(S, M, A)`.

The computational study in the current 6-page manuscript is a **same-budget** comparison: 110,000 decoder evaluations, ten seeds `{1,...,9,42}`, GA vs conventional LNS (v2) vs TJ-LNS, on all 28 EX instances (7 jobsets × 4 layouts), plus a Layout1 ablation of machine-only, AGV-only, sequential, and joint repair. Raw runs and summaries are in `results/fair_p0/`. Rerun with `PYTHONPATH=src python3 scripts/fjsp_agv_fair_p0.py --phase all28 --workers 2 --budget 110000` (the script skips rows already in the CSV). Filter summaries to `budget==110000`; ignore any 40,000-evaluation smoke rows.

This is a **self reimplementation**. It is **not** official Han et al. (2024) solver code and **not** a numerical reproduction of that paper. Third-party [NSGA-II-FJSP-AGVs](https://github.com/aslongaslihappy/NSGA-II-FJSP-AGVs) is used only as an instance-format source and a magnitude check.

## Layout

- `src/fjsp_agv/` — instance loader, travel-aware decoder, GA, TJ-LNS (LNS v1–v3 official path), later intensifiers, CP-SAT model
- `scripts/` — protocol runners, Exact certificates, and post-protocol experiments
- `tests/test_loader_decoder.py` — loader and decoder sanity checks
- `data/instances/` — Bilge / Brandimarte / supplementary Deroussi–Norre text; see `data/README.md` for provenance
- `results/fair_p0/` — official same-budget 110k / 10-seed runs (filter `budget==110000`)
- `paper/` — current 6-page named PDF and LaTeX
- `REPRODUCIBILITY.md` — smoke commands and honesty notes

## Quick start

```bash
python -m pip install -r requirements.txt   # only required for Exact / OR-Tools
PYTHONPATH=src python tests/test_loader_decoder.py
```

The same-budget study above is the official comparison in the current paper (`scripts/fjsp_agv_fair_p0.py`). An earlier six-seed LNS v3 snapshot lives in `scripts/fjsp_agv_lns_multiseed_v3.py` and is no longer the manuscript's main table. The compiled 6-page named PDF is in `paper/`.

## Instances

Public FAST tables: https://fastmanufacturingproject.wordpress.com/2019/04/11/fjspt-instances/

The files in this repository are the third-party NSGA-II copies that we actually ran, checked against those FAST/Kumar tables. See `data/README.md`.

## License

Research code released to support review and reproduction of the paper. Instance files remain subject to the terms of their original sources (FAST / Kumar / the third-party NSGA-II repository).
