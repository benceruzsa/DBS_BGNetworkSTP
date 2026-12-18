# Közös beállítások minden lépéshez. A lépés-szkriptek automatikusan betöltik, kézzel nem kell futtatni.
# Alapból minden a tároló runs/ mappájába kerül; más helyet környezeti változóval lehet megadni, pl.
#   BGNET_RUNS=/nagy/lemez/runs bash steps/1_reference_runs.sh

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export BGNET_REPO="$REPO"
export BGNET_RUNS="${BGNET_RUNS:-$REPO/runs}"                    # minden szimulációs kimenet
export BGNET_REF_DIR="${BGNET_REF_DIR:-$BGNET_RUNS/reference}"   # eredeti modell: hálózatok, egészséges, PD, axonális DBS
export BGNET_RES_DIR="${BGNET_RES_DIR:-$BGNET_RUNS/final_results}"  # áraminjektálásos DBS és az elemzés eredményei
export VENV="${VENV:-$REPO/.venv}"                               # Python 3.9 környezet (a 0. lépés hozza létre)

export TRIALS="${TRIALS:-0 1 2 3}"                               # hálózatok (a dolgozatban 4: 0 1 2 3)
export N_LANES="${N_LANES:-$(nproc 2>/dev/null || sysctl -n hw.ncpu)}"                          # párhuzamos futások (alapból a magok száma)
export OUT_ROOT="$BGNET_RES_DIR"                                 # a run_sweep.sh kimeneti mappája
export PYTHONHASHSEED=0                                          # így az ANNarchy nem fordít újra minden futásnál
export LC_ALL=C                                                  # tizedespont (nem vessző) a mappanevekben
