#!/usr/bin/env bash
# Azonos teljesítményű sweep az áraminjektálásos DBS-hez (folytonos szinusz és szimmetrikus bifázisos impulzus).
# A szinusz a referencia: 13 amplitúdó, átlagos teljesítmény P* = A_sin^2 / 2.
# A bifázisos amplitúdó minden szinten ugyanezt a teljesítményt adja: A_bi = A_sin / (2*sqrt(t_pw*f)).
# Futtatás: bash run_iso_energy.sh <futási_mappa>
set -u
RUN_DIR="${1:?usage: run_iso_energy.sh <run_dir>}"
HERE="$(cd "$(dirname "$0")" && pwd)"
R="${OUT_ROOT:-$(dirname "$(cd "$RUN_DIR" && pwd)")/final_results}"                         # eredmények (a config.sh állítja be)
TAG=nov25_iso
SIN_AMPS="100 200 300 500 1000 2000 3000 5000 10000 20000 30000 50000 100000"   # [pA]
FREQS="60 130"                                                                  # [Hz]
PWS="0.2 0.5 2"                                                                 # fázisszélesség [ms]

# azonos teljesítményű amplitúdók [pA] egy <s^2> átlagos négyzetű hullámformára
scale(){
  python3 -c "import sys,math; k=math.sqrt(0.5/float(sys.argv[1])); print(' '.join(str(int(round(a*k))) for a in map(float, sys.argv[2:])))" "$1" $SIN_AMPS
}
# a bifázisos impulzus <s^2> értéke: 2*t_pw*f
msq(){ python3 -c "import sys; p,f=float(sys.argv[1]),float(sys.argv[2]); print(2*p*f/1000)" "$1" "$2"; }

# táblázat: teljesítményszintek és amplitúdók -> iso_energy_table.csv
mkdir -p "$R/analysis/$TAG"
python3 - "$R/analysis/$TAG/iso_energy_table.csv" $SIN_AMPS <<'PY'
import sys, math, csv
out, amps = sys.argv[1], [float(a) / 1000 for a in sys.argv[2:]]   # [nA]
rows = []
for lvl, a in enumerate(amps):
    P = 0.5 * a * a
    r = {'level': lvl, 'A_sin_nA': a, 'P_nA2': P, 'I_rms_nA': math.sqrt(P)}
    for f in (60, 130):
        for pw in (0.2, 0.5, 2):
            r[f'biph_pw{pw:g}_{f}Hz_nA'] = math.sqrt(P / (2 * pw * f / 1000))
    rows.append(r)
with open(out, 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
PY

# 1. folytonos szinusz (referencia)
TAG=$TAG TYPES='sin' FREQS="$FREQS" FRACS='0.40' AMPS="$SIN_AMPS" bash "$HERE/run_sweep.sh" "$RUN_DIR"

# 2. szimmetrikus bifázisos impulzus, három fázisszélességgel
for p in $PWS; do
  TAG=$TAG PW=$p TYPES='biph' FREQS="$FREQS" FRACS='0.40' \
  AMPS_biph_60="$(scale "$(msq $p 60)")" AMPS_biph_130="$(scale "$(msq $p 130)")" \
  bash "$HERE/run_sweep.sh" "$RUN_DIR"
done
