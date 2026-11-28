# v6 diagnosis witnesses

**Stamp:** 2026-11-28 21:29:59 CST Asia/Shanghai

- Notes: `docs/v6-notes/p0-diagnosis.md`
- Critical-path audits: `results/v6_diag/critical-path.json`
- Budget CSVs: `results/v6_diag/budget-csv.json`
- Jobset08 structure, representability, probes: `results/v6_diag/jobset08.json`
- Official-style TR-LNS elite (Jobset08 Layout1, seed 11, diagnostic): `results/v6_diag/j08-elite-s11.json`
- Instrumented SA/elite and budget runs: `results/v6_diag/sa-elite-budget.json`
- Scripts: `scripts/fjsp_agv_v6_diagnose.py`, tight backtrack in that script (official `critical.py` unchanged)
- Joint neighbourhood (default off): `use_job_route_seq` in `src/fjsp_agv/lns_v3.py` / `fair_search._job_route_search`
- Screen runner: `scripts/fjsp_agv_fair_v6.py` → `results/fair_v6_screen/`
