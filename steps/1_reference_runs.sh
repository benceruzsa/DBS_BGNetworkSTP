#!/usr/bin/env bash
# 1. lépés: referenciafutások az eredeti modellel (Ahmadipour et al., 2026), a runs/reference/ mappába.
#   a) axonális DBS 0.02 hányaddal: ez építi fel és menti el a hálózatokat (130.00/0.02/<hálózat>/Connectivity/)
#   b) egészséges (0.166/) és PD (0.500/) állapot DBS nélkül, ugyanazokon a hálózatokon
#   c) axonális DBS 0.04-től 0.40-ig: minden hányad az előző stimulált sejtjeihez ad újakat,
#      a 0.40-es lista (130.00/0.40/<hálózat>/ne_dbs.csv) lesz az áraminjektálásos DBS stimulált sejtjeinek listája
# A hálózatok párhuzamosan futnak (egy hálózat = egy sáv, saját ANNarchy-build mappával).
# Újraindítható: a kész futásokat kihagyja, a félbemaradtakat újrakezdi.
set -uo pipefail
source "$(dirname "$0")/../config.sh"
source "$VENV/bin/activate"

SIM="$REPO/simulation/original_model"
REF="$BGNET_REF_DIR"
MAX_FRAC="${MAX_FRAC:-0.40}"                                      # az axonális DBS legnagyobb hányada
FRACS_C=$(seq 0.04 0.02 "$MAX_FRAC" | xargs printf '%.2f ')
mkdir -p "$REF/logs" "$REF/130.00" "$REF/0.166" "$REF/0.500"

run_one(){                                                        # szkript | argumentum | hálózat | kimeneti mappa
  local script=$1 a=$2 t=$3 out=$4 log
  log="$REF/logs/${script%.py}_${a}_net${t}.txt"
  [ -f "$REF/$out/$t/data_D1.pickle" ] && return 0                # már kész
  rm -rf "$REF/$out/$t"                                           # félbemaradt futás
  ( cd "$REF/lane_$t" && python "$SIM/$script" "$a" "$t" ) > "$log" 2>&1
  if [ -f "$REF/$out/$t/data_D1.pickle" ]; then echo "  ok    $script $a, hálózat $t"
  else echo "  HIBA  $script $a, hálózat $t -> $log"; return 1; fi
}

lane(){                                                           # egy hálózat teljes sorozata
  local t=$1 a
  mkdir -p "$REF/lane_$t"
  for d in 130.00 0.166 0.500; do [ -e "$REF/lane_$t/$d" ] || ln -s "$REF/$d" "$REF/lane_$t/$d"; done
  run_one BGnetwork_STP_withDBS_step1.py 0.02 "$t" 130.00/0.02 || return 1
  rm -rf "$REF/lane_$t/annarchy"                                  # más hálózat jön: a régi lefordított kód ne töltődjön be
  run_one BGnetwork_STP_withoutDBS.py 0.166 "$t" 0.166 || return 1
  run_one BGnetwork_STP_withoutDBS.py 0.500 "$t" 0.500 || return 1
  rm -rf "$REF/lane_$t/annarchy"
  for a in $FRACS_C; do run_one BGnetwork_STP_withDBS_step1.py "$a" "$t" "130.00/$a" || return 1; done
}

echo "Referenciafutások: hálózatok [$TRIALS], axonális DBS 0.02-$MAX_FRAC, $N_LANES párhuzamos sáv -> $REF"
running=0
for t in $TRIALS; do
  lane "$t" &
  running=$((running + 1))
  if [ "$running" -ge "$N_LANES" ]; then wait -n; running=$((running - 1)); fi
done
wait

missing=0
for t in $TRIALS; do for out in 130.00/0.02 0.166 0.500 $(for a in $FRACS_C; do echo "130.00/$a"; done); do
  [ -f "$REF/$out/$t/data_D1.pickle" ] || missing=$((missing + 1)); done; done
if [ "$missing" -eq 0 ]; then echo "Kész. Következő lépés: bash steps/2_current_dbs.sh"
else echo "$missing futás hiányzik (lásd $REF/logs/). A szkript újraindítható."; exit 1; fi
