#!/usr/bin/env bash
# 0. lépés: Python 3.9 környezet és a rögzített csomagverziók telepítése (egyszer kell, kb. 5 perc).
# Linux vagy macOS kell (az ANNarchy Windowson nem fut; Windowson WSL2-ben használható).
set -euo pipefail
source "$(dirname "$0")/../config.sh"

command -v g++ >/dev/null || command -v clang++ >/dev/null || {
  echo "Hiányzik a C++ fordító. Ubuntu: sudo apt install build-essential | macOS: xcode-select --install"; exit 1; }

if ! command -v uv >/dev/null; then                              # uv: Python- és csomagkezelő
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$PATH"
fi

uv python install 3.9
uv venv --allow-existing -p 3.9 "$VENV"
VIRTUAL_ENV="$VENV" uv pip install -r "$REPO/requirements.txt"

"$VENV/bin/python" -c "import ANNarchy, pandas, scipy; print('OK  ANNarchy', ANNarchy.__version__, '| pandas', pandas.__version__, '| scipy', scipy.__version__)"
echo "Kész. Következő lépés: bash steps/1_reference_runs.sh"
