#!/bin/bash
set -euo pipefail
ROOT=/workspace/fjsp-agv-cscwd
OFF_PID=${1:?official pid}
echo "$(date '+%F %T CST') waiting for official pid $OFF_PID"
while kill -0 "$OFF_PID" 2>/dev/null; do sleep 30; done
echo "$(date '+%F %T CST') official finished, starting ablation"
python3 -u "$ROOT/scripts/fjsp_agv_fair_v7.py" --suite ablation --workers 2
echo "$(date '+%F %T CST') ablation finished, starting midsize"
python3 -u "$ROOT/scripts/fjsp_agv_fair_v7.py" --suite midsize --workers 2 --methods ga,lns,tr_lns_dyn,tr_lns
echo "$(date '+%F %T CST') midsize finished"
