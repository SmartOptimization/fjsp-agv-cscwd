# FJSP–AGV Exact ledger v0 (certified statuses)

- Generated: **2026-11-06 13:21:08 CST** (Asia/Shanghai) — prove-v7 fjsp4 fold
- Scope: travel-aware OR-Tools CP-SAT certificates under our decoder contract (self reimplementation)
- Not a published-table equality claim for Deroussi; Mk01 remains open vs heuristic

## One table (best certified per instance)

| family | instance | status | Cmax | LB | source md |
|---|---|---|---:|---:|---|
| Bilge Layout1 | Jobset01 | **OPTIMAL** | 70 | 70 | `results/fjsp-agv-exact-bilge-v1.md` |
| Bilge Layout1 | Jobset02 | **OPTIMAL** | 74 | 74 | `results/fjsp-agv-exact-bilge-v1.md` |
| Bilge Layout1 | Jobset04 | **OPTIMAL** | 72 | 72 | `results/fjsp-agv-exact-bilge-v1.md` |
| Bilge Layout1 | Jobset05 | **OPTIMAL** | 59 | 59 | `results/fjsp-agv-exact-bilge-v1.md` |
| Bilge Layout1 | Jobset07 | **OPTIMAL** | 81 | 81 | `results/fjsp-agv-exact-j07-prove-v5.md` (FREE OPTIMAL; UB≤80 dedicated pass UNKNOWN LB65) |
| Bilge Layout1 | Jobset08 | **OPTIMAL** | 91 | 91 | `results/fjsp-agv-exact-bilge-v1.md` |
| Bilge Layout1 | Jobset09 | **OPTIMAL** | 82 | 82 | `results/fjsp-agv-exact-bilge-v1.md` |
| Deroussi Layout8 | fjsp1 | **FEASIBLE** | 400 | 209 | `results/fjsp-agv-exact-deroussi-v3.md` |
| Deroussi Layout8 | fjsp2 | **FEASIBLE** | 335 | 278 | `results/fjsp-agv-exact-deroussi-prove-v5.md` (FREE FEASIBLE LB278; TIGHTEN≤334 UNKNOWN LB271; Cmax same vs prior 335/LB264) |
| Deroussi Layout8 | fjsp3 | **OPTIMAL** | 321 | 321 | `results/fjsp-agv-exact-deroussi-prove-v4.md` (NEW; FREE OPTIMAL ~464s) |
| Deroussi Layout8 | fjsp4 | **FEASIBLE** | 323 | 270 | `results/fjsp-agv-exact-deroussi-prove-v7.md` (FREE FEASIBLE 323/LB204; TIGHTEN≤322 UNKNOWN LB204 wall~1336s; Cmax same; keep prior LB270; not OPTIMAL) |
| Deroussi Layout8 | fjsp5 | **OPTIMAL** | 275 | 275 | `results/fjsp-agv-exact-deroussi-v2.md` (carried from bilge-v1 / deroussi-v1) |
| Deroussi Layout8 | fjsp6 | **FEASIBLE** | 392 | 215 | `results/fjsp-agv-exact-deroussi-v3.md` |
| Deroussi Layout8 | fjsp7 | **FEASIBLE** | 418 | 193 | `results/fjsp-agv-exact-deroussi-v3.md` |
| Deroussi Layout8 | fjsp8 | **FEASIBLE** | 401 | 219 | `results/fjsp-agv-exact-deroussi-v3.md` |
| Deroussi Layout8 | fjsp9 | **FEASIBLE** | 320 | 282 | `results/fjsp-agv-exact-deroussi-prove-v6.md` (FREE FEASIBLE LB282; TIGHTEN≤319 UNKNOWN LB280; Cmax same vs prior 320/LB275) |
| Deroussi Layout8 | fjsp10 | **FEASIBLE** | 435 | 237 | `results/fjsp-agv-exact-deroussi-v3.md` |
| Brandimarte | Mk01 (Phase A free) | **FEASIBLE** | 211 | 70 | `results/fjsp-agv-mk01-cpsat-long-v0.md` |
| Brandimarte | Mk01 (Phase B UB=165.5) | **UNKNOWN** | — | 71 | `results/fjsp-agv-mk01-cpsat-long-v0.md` |

**Omitted (no Exact row):** Bilge Jobsets 03 / 06 / 10 (not in Layout1 Exact suite).

## Honesty footnotes

1. **Deroussi:** Layout8 / self reimplementation only — **no published-table equality** claims. Coverage: **2/10 OPTIMAL** (fjsp5=275; fjsp3=321 via prove-v4); **8/10 FEASIBLE**. prove-v5: fjsp2 still FEASIBLE **335**/LB**278** (LB↑ from 264; TIGHTEN≤334 UNKNOWN LB271; no Cmax improve). prove-v6: fjsp9 still FEASIBLE **320**/LB**282** (LB↑ from 275; TIGHTEN≤319 UNKNOWN LB280; no Cmax improve; not OPTIMAL). prove-v7: fjsp4 still FEASIBLE **323**/LB**270** (FREE FEASIBLE LB204; TIGHTEN≤322 UNKNOWN LB204 wall~1336s/<2400s budget; no Cmax improve; keep prior LB270 honesty; not OPTIMAL). Soft budgets beat heur UB on completed FEASIBLE stems where noted in v2/v3/v5/v6/v7.
2. **Mk01 open:** Heuristic paper claim **165.5** holds. Long CP (~3h): Phase A FEASIBLE **211**/LB**70**; Phase B **UNKNOWN**/LB**71** (did not find ≤165.5; did not prove UB infeasible). Joint-CP LB still ≪ constructive/relaxation ≈93.
3. **Jobset07 OPTIMAL 81:** prove-v5 (workers=8): dedicated UB≤80 3600s → **UNKNOWN** LB**65** (not separately proven infeasible); FREE minimize → **OPTIMAL 81 / LB 81** (wall ≈2662s). Best certificate **OPTIMAL 81**.
4. **Jobset08 Exact close:** Exact **OPTIMAL 91**; pure-meta now also **91** (`results/fjsp-agv-j08-joint-corridor-v1.md`; sequence-preserving joint-path corridor from the verified struct-v3 93 elite; no CP seed). Table II protocol cells stay frozen.
5. **Bilge Layout1 Exact count:** **7/7 OPTIMAL**.

## Package cross-check (this wrap)

- Freeze/named/blind PDFs: **5 pages** each under `docs/ieee-build/` and `docs/submission-package/` (last rebuilt **2026-11-06 11:52:53 CST** after hit81-v1 — Table III meta **81**/Exact **81***; Limitations (8) Deroussi OPTIMAL fjsp5=275 & fjsp3=321). prove-v6 fjsp9 not OPTIMAL (LB-only); no extra rebuild for prove-v6.
- Zips refreshed with hit81 rebuild: `cscwd2027-{named,blind}.zip`, `cscwd2027-fjsp-agv-{named,blind}.zip` (mtime ~11:53 CST).
- prove-v7 fjsp4 fold (2026-11-06 13:21:08 CST): still FEASIBLE **323**/LB**270**; FREE LB204; TIGHTEN UNKNOWN; **not OPTIMAL**; **no PDF rebuild**. J07 Exact+meta **81**; Table II LNS3 **82/84.50**; Bilge **7/7**; Deroussi **2/10**; J08 +2; Mk01 **165.5**. No EasyChair submit; no PR #1 merge; no J08/Mk01 meta thrash.
