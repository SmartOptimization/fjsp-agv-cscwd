# Reproducibility (CSCWD 2027 FJSP–AGV)

**Stamp:** 2026-11-28 00:44:11 CST Asia/Shanghai — official tables from fair P1 (`tj_lns_dyn_route`) and same-decoder baselines; position-based fair P0 kept as archive / Table II ablation
**Package:** READY · prefer **named** PDF (2027 anonymity still UNKNOWN)
**Scope:** how to smoke-run LNS / Exact and where key numbers live. **No EasyChair submit. No PR #1 merge.**

## Honesty (read first)

- All reported \(C_{\max}\) are a **self reimplementation** under `src/fjsp_agv/` + `scripts/`.
- **Not** Han et al. dual-pop official code; **not** Lv et al. DRL rescheduling code. Han is cited for the collaboration idea only; Lv for CSCWD disruption motivation only.
- Third-party NSGA-II-FJSP-AGVs is a **magnitude check**, labeled as such — not Han official.
- Deroussi Exact is supplementary **2/10 OPTIMAL** (self reimpl; **no** published-table equality).
- Official TJ-LNS in the current paper is the `tj_lns_dyn_route` configuration (dynamic AGV assignment + job-level route). It does **not** improve on any published IVNDGA value. Jobset08 Layout1 official best is 96, not the certified 91. Meng 2025 Table VIII and Yao 2025’s 15 proved EX instances remain unread.

## Environment

```bash
# Prefer the combo-b venv used in this workspace
PY=/workspace/fjsp-combo-b/.venv/bin/python
ROOT=/workspace/fjsp-agv-cscwd
cd "$ROOT"
"$PY" -c "import ortools; print(ortools.__version__)"   # Exact needs OR-Tools
```

Instances: `data/instances/Bilge/`, `data/instances/DeroussiNorre/`, Brandimarte under the same tree.


## Official same-budget experiment (P1, 2026-11-27 / 2026-11-28)

This is the study reported in Tables I and III of the current paper. Table II is the earlier position-based ablation from `results/fair_p0/`.

Official TJ-LNS (dynamic AGV + job-level route):

```bash
ROOT=/workspace/fjsp-agv-cscwd
cd "$ROOT"
# Already complete: do not relaunch. Results are in results/fair_p1/ (560/560, finished 2026-11-27 23:32 CST).
# PYTHONPATH=src python3 scripts/fjsp_agv_fair_p1.py
```

Same-decoder GA and conventional LNS (dynamic AGV, **no** job-route operator):

```bash
# Already complete: do not relaunch. Results are in results/fair_p1_baselines/ (560/560, finished 2026-11-28 00:20 CST).
# PYTHONPATH=src python3 scripts/fjsp_agv_fair_p1_baselines.py
PYTHONPATH=src python3 scripts/fjsp_agv_fair_p1_tables.py
```

- Budget: **110,000** decoder evaluations per run (GA warm-start, the inner LNS prefix, and job-route evaluations of official TJ-LNS are charged to the same budget).
- Seeds: `{1,2,3,4,5,6,7,8,9,42}` (n=10).
- Official method: `tj_lns_dyn_route`. Table I competitors: `ga` and `lns` under the same dynamic decoder.
- Completeness: `fair_p1` 560/560 and `fair_p1_baselines` 560/560, every row `feasible=1` and `n_errors=0`.
- Layout1 gaps use our CP-SAT model-OPTIMAL makespans (independent verification). Layouts 2–4 use Jia et al. 2025 Table 6 IVNDGA as a published reference, not as our certificate.
- Headline: Layout1 hits 23/70 (TJ-LNS) vs 19/70 (LNS) vs 10/70 (GA); vs Jia Best/Mean RPD 1.60% (5.06%), or 1.67% (5.12%) with EX72=60; 0 better, 15 ties, 13 worse; Jobset08 Layout1 official best 96.

Position-based v2 official tables and the Table II ablation remain in `results/fair_p0/` (filter `budget==110000`). Best/Mean RPD vs Jia: 2.63% (6.36%), 10 ties, 17/70 Layout1 hits. Do not overwrite that directory.

## Smoke runs (fast)

```bash
# Loader + decoder sanity
"$PY" tests/test_loader_decoder.py

# GA smoke (Jobset01+Layout1)
"$PY" scripts/fjsp_agv_smoke.py
# → results/fjsp-agv-smoke.md

# LNS smoke (Jobset01 seed 42; cold + GA-warm)
"$PY" scripts/fjsp_agv_lns_smoke.py
# → results/fjsp-agv-lns-smoke.md

# Optional LNS v1 smoke
"$PY" scripts/fjsp_agv_lns_v1_smoke.py
```

## Exact certificates (slow)

Canonical ledger (one table, OPTIMAL / FEASIBLE / UNKNOWN):

- `results/fjsp-agv-exact-ledger-v0.md`

Bilge Layout1 suite (7/7 OPTIMAL in ledger):

```bash
"$PY" scripts/fjsp_agv_exact_bilge_v1.py
# → results/fjsp-agv-exact-bilge-v1.md
```

Jobset07 prove (OPTIMAL **81** / LB **81**):

```bash
"$PY" scripts/fjsp_agv_exact_j07_prove_v5.py
# → results/fjsp-agv-exact-j07-prove-v5.{md,json}
```

Do **not** re-run Deroussi Exact campaigns for camera-ready (frozen **2/10**).

## Jobset07 pure-meta = Exact 81

### hit81-v1 (first close; kept)

| | |
|---|---|
| Script | `scripts/fjsp_agv_j07_hit81_v1.py` |
| Results | `results/fjsp-agv-j07-hit81-v1.{md,json}` (+ console/run logs) |
| Chromosome dump | `results/_j07_hit81_chrom_v1.json` |
| Seeds (24) | `1,2,3,4,5,42,7,8,9,10,11,12,13,17,19,23,29,31,37,41,43,47,53,59` |
| Hits Exact 81 | **3/24** — dual **41**, **42**; LNS3 **47** |
| Headline | best **81**, mean **82.54** |

### hitrate-v2 (preferred hit-rate claim)

| | |
|---|---|
| Script | `scripts/fjsp_agv_j07_hitrate_v2.py` |
| Results | `results/fjsp-agv-j07-hitrate-v2.{md,json}` (+ console/run logs) |
| Chromosome dump | `results/_j07_hitrate_v2_chrom.json` |
| Seeds (48) | hit81-v1 24 + 24 new |
| Hits Exact 81 | **14/48** (29.2%); v1-overlap **6/24**; new **8/24** |
| Hit seeds | `8,9,19,29,41,59,67,89,97,113,127,131,149,173` |
| Headline | best **81**, mean **81.71**; wall **1189s** @4 workers |
| Method | stronger LNS-v3 400k + dual 380k + dual-elite polish + near-miss bonus; **no CP-warm** |

```bash
"$PY" scripts/fjsp_agv_j07_hit81_v1.py
"$PY" scripts/fjsp_agv_j07_hitrate_v2.py
```

**Table freeze:** Table II keeps fixed 6-seed `{1,2,3,4,5,42}` / 110k LNS3 best/mean **82 / 84.50**. Table III meta / Exact uses **81**. Soft hit-rate (14/48) is Exact-§ evidence only.

## Key result files (claims freeze)

| Claim | Path |
|---|---|
| Exact ledger | `results/fjsp-agv-exact-ledger-v0.md` |
| Bilge Exact | `results/fjsp-agv-exact-bilge-v1.md` |
| J07 Exact OPTIMAL 81 | `results/fjsp-agv-exact-j07-prove-v5.md` |
| J07 meta hit 81 (v1) | `results/fjsp-agv-j07-hit81-v1.md` |
| J07 hit-rate v2 **14/48** | `results/fjsp-agv-j07-hitrate-v2.md` |
| LNS v3 multi-seed (Table II) | `results/fjsp-agv-lns-multiseed-v3.md` (and ablation csv/md) |
| J08 Exact 91 (joint-corridor-v1; rare **1/103**; from struct-v3 93; no CP seed) | `results/fjsp-agv-j08-joint-corridor-v1.md` |
| Mk01 open 165.5 | `results/fjsp-agv-mk01-cpsat-long-v0.md` |
| Deroussi 2/10 | `results/fjsp-agv-exact-deroussi-prove-v{4,5,6,7}.md` + ledger |

## Paper / package PDFs

- Prefer upload: `docs/submission-package/cscwd-fjsp-agv-named.pdf` (**6p**)
- Blind kept ready: `cscwd-fjsp-agv-blind.pdf`
- Freeze mirror: `docs/ieee-build/cscwd-fjsp-agv-freeze.pdf`
- Zips: `cscwd2027-{named,blind}.zip` (slim) · `cscwd2027-fjsp-agv-{named,blind}.zip` (full assets)

Camera-ready delta log: `docs/camera-ready-delta-2026-11-06.md`  
Status: `docs/STATUS.md`
