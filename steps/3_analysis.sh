#!/usr/bin/env bash
# 3. lépés: az elemző notebook lefuttatása az elejétől a végéig, felület nélkül.
# A lefuttatott notebook (táblázatokkal és ábrákkal): runs/final_results/analysis/nov25_iso/Analysis_executed.ipynb
# Az ábrák külön is: runs/final_results/analysis/nov25_iso/figures_ALL/
# Interaktívan is megnyitható:  source .venv/bin/activate && jupyter lab analysis/Analysis.ipynb
set -euo pipefail
source "$(dirname "$0")/../config.sh"
source "$VENV/bin/activate"

OUT="$BGNET_RES_DIR/analysis/nov25_iso"
mkdir -p "$OUT"
echo "Elemzés -> $OUT (az első futás 20-40 perc, utána a mentett táblázatokat tölti be)"
cd "$REPO/analysis"
jupyter nbconvert --to notebook --execute Analysis.ipynb \
  --ExecutePreprocessor.timeout=-1 --ExecutePreprocessor.kernel_name=python3 \
  --output-dir "$OUT" --output Analysis_executed.ipynb
echo "Kész: $OUT/Analysis_executed.ipynb és $OUT/figures_ALL/"
