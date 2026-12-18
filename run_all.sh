#!/usr/bin/env bash
# A teljes folyamat egyben: telepítés, referenciafutások, áraminjektálásos DBS, elemzés.
# A lépések külön is futtathatók (steps/0_setup.sh ... steps/3_analysis.sh), és mind újraindítható.
set -euo pipefail
cd "$(dirname "$0")"
bash steps/0_setup.sh
bash steps/1_reference_runs.sh
bash steps/2_current_dbs.sh
bash steps/3_analysis.sh
