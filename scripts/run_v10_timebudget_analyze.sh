#!/bin/bash
# Use the scipy/matplotlib venv. Do not run until results/fair_v10_timebudget/runs.csv is complete (1120 rows).
set -euo pipefail
ROOT=/workspace/fjsp-agv-cscwd
PY=/tmp/scipy-venv/bin/python
if [[ ! -x "$PY" ]]; then
  echo "missing $PY" >&2
  exit 1
fi
n=$(python3 -c 'import csv; from pathlib import Path; p=Path("'"$ROOT"'/results/fair_v10_timebudget/runs.csv");
print(sum(1 for r in csv.DictReader(p.open()) if not r.get("error") and r.get("best")) if p.exists() else 0)')
echo "completed runs: $n / 1120"
if [[ "$n" -lt 1120 ]]; then
  echo "Refuse to write official v10 figures from a partial campaign. Re-run when complete (resume is supported)." >&2
  exit 2
fi
exec "$PY" "$ROOT/scripts/fjsp_agv_v10_timebudget_analyze.py" "$@"
