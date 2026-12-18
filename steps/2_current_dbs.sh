#!/usr/bin/env bash
# 2. lépés: áraminjektálásos DBS, azonos teljesítményű sweep (szinusz + bifázisos 0.2 / 0.5 / 2 ms, 60 és 130 Hz, 13 szint).
# Az 1. lépés hálózatait és a 0.40-es stimulált sejtlistát használja. Kimenet: runs/final_results/.
# Újraindítható: a kész futásokat kihagyja.
set -uo pipefail
source "$(dirname "$0")/../config.sh"

for t in $TRIALS; do
  [ -f "$BGNET_REF_DIR/130.00/0.40/$t/ne_dbs.csv" ] || { echo "Hiányzik az 1. lépés eredménye (130.00/0.40/$t). Előbb: bash steps/1_reference_runs.sh"; exit 1; }
done

echo "Áraminjektálásos DBS: hálózatok [$TRIALS], $N_LANES párhuzamos sáv -> $BGNET_RES_DIR"
bash "$REPO/simulation/current_dbs/run_iso_energy.sh" "$BGNET_REF_DIR"

n_fail=$(grep -c '^\[.*FAIL' "$BGNET_RES_DIR/logs/nov25_iso/sweep_log.txt" 2>/dev/null || true)
echo "Kész (napló: $BGNET_RES_DIR/logs/nov25_iso/sweep_log.txt, hibás futás: ${n_fail:-0})."
echo "Következő lépés: bash steps/3_analysis.sh"
