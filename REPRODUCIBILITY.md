# Reproducibility (CSCWD 2027 FJSP–AGV)

**Stamp:** 2026-11-06 13:40:00 CST (Asia/Shanghai)  
**Package:** READY · prefer **named** PDF (2027 anonymity still UNKNOWN)  
**Scope:** how to smoke-run LNS / Exact and where key numbers live. **No EasyChair submit. No PR #1 merge.**

## Honesty (read first)

- All reported \(C_{\max}\) are a **self reimplementation** under `src/fjsp_agv/` + `scripts/`.
- **Not** Han et al. dual-pop official code; **not** Lv et al. DRL rescheduling code. Han is cited for the collaboration idea only; Lv for CSCWD disruption motivation only.
- Third-party NSGA-II-FJSP-AGVs is a **magnitude check**, labeled as such — not Han official.
- Deroussi Exact is supplementary **2/10 OPTIMAL** (self reimpl; **no** published-table equality).

## Environment

```bash
# Prefer the combo-b venv used in this workspace
PY=python
ROOT=.
cd "$ROOT"
"$PY" -c "import ortools; print(ortools.__version__)"   # Exact needs OR-Tools
```

Instances: `data/instances/Bilge/`, `data/instances/DeroussiNorre/`, Brandimarte under the same tree.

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
