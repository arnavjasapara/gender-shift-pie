# Shared setup for the reproduce/*.sh scripts. Not meant to be run directly.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."          # always run from dr_byrd_work/
PY=${PY:-python}; command -v "$PY" >/dev/null 2>&1 || PY=python3
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8 PYTHONHASHSEED=0   # UTF-8 on Windows; fixed hashing for repeatable runs
C=corpora; W=work; R=results; A=annotations      # inputs / scratch (git-ignored) / outputs / hand annotations
mkdir -p "$W" "$R/out_axes" "$R/out_sexscore" "$R/out_power" "$R/logs"
run() { echo "+ $*" >&2; "$@"; }
need() { for p in "$@"; do [ -e "$p" ] || { echo "Missing $p - run get_corpora first (see DATA.md)." >&2; exit 1; }; done; }
# twoway.py prints one RESULT line per test; collect them per language
tw() { local log=$1; shift; run "$PY" code/twoway.py "$@" | grep RESULT | tee -a "$R/logs/$log"; }
sweep() {  # sweep <log> <data> <models> <labeled 0|1> <thresholds...>: masculine vs feminine at several frequency floors
  local log=$1 D=$2 M=$3 L=$4; shift 4
  for mf in "$@"; do "$PY" code/twoway.py "$D" "$M" "$mf" "$L" M F --np 100 | grep RESULT | sed "s/^/mf=$mf /" | tee -a "$R/logs/$log"; done
}
