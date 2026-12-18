#!/usr/bin/env bash
# Amplitúdó-sweep az áraminjektálásos STN-DBS-hez (a run_iso_energy.sh hívja).
#   Kimenet: <futási mappa>/../final_results/<hullámforma>/<TAG>/<f>Hz/<futásnév>/<alfa>/<hálózat>/
#   Naplók:  final_results/logs/<TAG>/ (sweep_log.txt, runs/)
#   Típusok (TYPES): biph, sin (a szkript a sinoff és mono típust is ismeri, a dolgozatban ezek nem szerepelnek)
#   Beállítás környezeti változókkal, pl.:
#     TYPES='biph sin'  FREQS='60 130'  FRACS='0.40'  TRIALS='0 1 2 3'  TAG=nov25_iso
#     AMPS='100 200 500 ...'               (pA; minden típusra és frekvenciára)
#     AMPS_biph_130='10000 12000 ...'      (pA; felülírja az AMPS-t egy típusra és frekvenciára)
# Újraindítható: a kész futásokat kihagyja, egy hibás futást 3-szor próbál újra.
set -u
RUN_DIR="$(cd "${1:?add meg a futási mappát, pl. ~/bgnet_runs/STP_uj}" && pwd)"         # futási mappa (benne 130.00/)
HERE="$(cd "$(dirname "$0")" && pwd)"                                                    # a DBS-szkriptek mappája
R="${OUT_ROOT:-$(dirname "$RUN_DIR")/final_results}"
TAG="${TAG:-$(date +%b%d | tr 'A-Z' 'a-z')}"                                             # pl. nov24
TYPES="${TYPES:-biph sin sinoff}"
FREQS="${FREQS:-60 130}"
FRACS="${FRACS:-0.40}"
TRIALS="${TRIALS:-0 1 2 3}"
AMPS="${AMPS:-100 200 300 500 1000 2000 3000 5000 10000 20000 30000}"                   # alap amplitúdók [pA]
T_D2="${T_D2:-6000}"                                                                     # a stimulus alatti szakasz [ms]
N_LANES="${N_LANES:-12}"                                                                 # párhuzamos futások
PW="${PW:-0.5}"                                                                          # fázisszélesség [ms] (biph)
T_SET="${T_SET:-200}"; T_UNSET="${T_UNSET:-200}"
declare -A TDIR=([biph]=biphasic [sin]=sinusoidal [sinoff]=sinusoidal_onoff [mono]=monophasic)  # típus -> mappanév

source "${VENV:-$HOME/venv_bgnet}/bin/activate"                                         # a Python-környezet (a config.sh állítja be)
export PYTHONHASHSEED=0                                                                  # így az ANNarchy nem fordít újra minden futásnál
W="$R/_work/$TAG"; L="$R/logs/$TAG"                                                      # munkamappa, naplómappa
mkdir -p "$W" "$L/runs"
[ -e "$W/130.00" ] || ln -s "$RUN_DIR/130.00" "$W/130.00"                                 # a mentett hálózatok elérése a munkamappából
cd "$W"
log(){ echo "[$(date '+%F %T')] $*" | tee -a "$L/sweep_log.txt"; }

amps_of(){ local v="AMPS_${1}_${2}"; echo "${!v:-$AMPS}"; }                              # egyedi amplitúdók, ha meg vannak adva
jobs(){                                                                                  # egy sor = típus | frekvencia | amplitúdó | alfa | hálózat
  local w f a x t
  for t in $TRIALS; do for w in $TYPES; do for f in $FREQS; do
    for a in $(amps_of "$w" "$f"); do for x in $FRACS; do echo "$w $f $a $x $t"; done; done
  done; done; done
}
run_name(){                                                                              # a python szkript futásneve
  case "$1" in
    sin) echo "ac_A${3}pA_f${2}Hz_cont" ;;
    sinoff) echo "ac_A${3}pA_f${2}Hz_set${T_SET}_unset${T_UNSET}" ;;
    *) echo "${1}_A${3}pA_f${2}Hz_cont_pw${PW}" ;;
  esac
}

lane(){
  local lane=$1 i=0 w f a x t name src dst tag extra script try t0
  while read -r w f a x t; do
    i=$((i + 1)); [ $(( (i - 1) % N_LANES )) -eq "$lane" ] || continue                 # minden sáv minden N_LANES-edik feladatot kapja
    [ -f "130.00/$x/$t/ne_dbs.csv" ] || { log "SKIP  $w f$f A$a a$x t$t: 130.00/$x/$t/ne_dbs.csv hiányzik"; continue; }
    name=$(run_name "$w" "$f" "$a")
    src="current/STN/$name/$x/$t"                                                        # ahová a python ír
    dst="$R/${TDIR[$w]}/$TAG/${f}Hz/$name/$x/$t"                                          # végső hely
    tag="${w}_f${f}_A${a}_a${x}_t${t}"
    [ -f "$dst/data_D1.pickle" ] && continue                                             # már kész
    script=$w; extra="--pw $PW"
    case "$w" in sin) script=sin; extra="" ;; sinoff) script=sin; extra="--t_set $T_SET --t_unset $T_UNSET" ;; esac
    for try in 1 2 3; do
      rm -rf "$src"; t0=$SECONDS
      python "$HERE/BGnetwork_STP_currentDBS_${script}.py" --target STN --amp "$a" --freq "$f" --frac "$x" --trial "$t" $extra \
        --t_d2 "$T_D2" --build_dir "annarchy_${script}_${lane}" > "$L/runs/${tag}.txt" 2>&1
      if [ -f "$src/data_D1.pickle" ]; then
        mkdir -p "$(dirname "$dst")" && mv "$src" "$dst"                                 # áthelyezés a végső helyre
        log "ok    $tag ($(( (SECONDS - t0) / 60 )) min, try $try)"; break
      fi
      log "retry $tag try $try"
      [ $try -eq 3 ] && log "FAIL  $tag -> logs/$TAG/runs/${tag}.txt"
    done
  done < <(jobs)
}

log "start sweep TAG=$TAG: types=[$TYPES] freqs=[$FREQS] fracs=[$FRACS] trials=[$TRIALS] (sinoff ${T_SET}/${T_UNSET} ms), $(jobs | wc -l) runs on $N_LANES lanes"
for l in $(seq 0 $((N_LANES - 1))); do lane "$l" & done
wait
find "$W/current" -depth -type d -empty -delete 2>/dev/null                              # üres munkamappák törlése
log "done"
