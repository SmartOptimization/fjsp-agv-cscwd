# TJ-LNS: Travel-aware Joint-repair Large Neighborhood Search for FJSP–AGV

Research code accompanying the CSCWD 2027 paper

> *A Travel-Aware Joint-Repair Large Neighborhood Search for Flexible Job Shop Scheduling with AGVs*

The official method in the paper is **TJ-LNS**, recorded as the frozen 5 November 2026 six-seed / 110k-evaluation protocol (LNS v3 in the implementation notes) on a unified travel-aware decoder with a three-layer chromosome `(S, M, A)`.

This is a **self reimplementation**. It is **not** official Han et al. (2024) solver code and **not** a numerical reproduction of that paper. Third-party [NSGA-II-FJSP-AGVs](https://github.com/aslongaslihappy/NSGA-II-FJSP-AGVs) is used only as an instance-format source and a magnitude check.

## Layout

- `src/fjsp_agv/` — instance loader, travel-aware decoder, GA, TJ-LNS (LNS v1–v3 official path), later intensifiers, CP-SAT model
- `scripts/` — protocol runners, Exact certificates, and post-protocol experiments
- `tests/test_loader_decoder.py` — loader and decoder sanity checks
- `data/instances/` — Bilge / Brandimarte / supplementary Deroussi–Norre text; see `data/README.md` for provenance
- `REPRODUCIBILITY.md` — smoke commands and honesty notes

## Quick start

```bash
python -m pip install -r requirements.txt   # only required for Exact / OR-Tools
PYTHONPATH=src python tests/test_loader_decoder.py
```

The official Table II protocol is launched from `scripts/fjsp_agv_lns_multiseed_v3.py` (six seeds `{1,2,3,4,5,42}`, 110k evaluations on Bilge Layout1 jobsets, 130k on Mk01). Re-running with *current* defaults can change frozen cells (in particular Jobset09 best 82 to 83); treat Table II as a frozen snapshot, not as “whatever the latest defaults print.”

## Instances

Public FAST tables: https://fastmanufacturingproject.wordpress.com/2019/04/11/fjspt-instances/

The files in this repository are the third-party NSGA-II copies that we actually ran, checked against those FAST/Kumar tables. See `data/README.md`.

## License

Research code released to support review and reproduction of the paper. Instance files remain subject to the terms of their original sources (FAST / Kumar / the third-party NSGA-II repository).
