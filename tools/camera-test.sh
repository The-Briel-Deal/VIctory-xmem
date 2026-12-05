#!/usr/bin/env bash
# The camera test, hands off: the game gets past its start screens by itself,
# waits for the world, stands still, turns the camera, stands still again and
# closes; then the phases' figures are printed from the log.
#
#   tools/camera-test.sh [NAME=value ...]
#
# NAME=value arguments go to the game, as after `./run.sh play`
# (VICTORY_TEXTURE_LEDGER=1, ...). The phases, in
# seconds from the world's first frames (set them before the command):
#
#   SETTLE=20  the world streams in; left out of the comparison
#   STILL=30   the camera still
#   TURN=60    the camera turning right (the right stick held over)
#   AFTER=30   still again, then the game closes
#
# It runs the diagnostics build (scripted input and the world clock exist only
# there): PROFILE=diag ./build.sh is run first, which does nothing when it is
# up to date; NO_BUILD=1 skips it. The world is told by the draws a frame
# makes (WORLD_DRAWS, min:max a frame; the start screens make a few dozen).
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
SETTLE=${SETTLE:-20} STILL=${STILL:-30} TURN=${TURN:-60} AFTER=${AFTER:-30}
WORLD_DRAWS=${WORLD_DRAWS:-1000:100000000}
for n in "$SETTLE" "$STILL" "$TURN" "$AFTER"; do
  [[ $n =~ ^[0-9]+$ ]] || { echo "phase lengths are whole seconds: $n" >&2; exit 1; }
done
exe=$root/target/x86_64-pc-windows-msvc/diag/victory.exe
if [ "${NO_BUILD:-0}" != 1 ]; then
  echo "camera test: bringing the diagnostics build up to date"
  (cd "$root" && PROFILE=diag ./build.sh) || { echo "the diagnostics build failed" >&2; exit 1; }
fi
[ -f "$exe" ] || { echo "no diagnostics build: run PROFILE=diag ./build.sh" >&2; exit 1; }

turn_from=$((SETTLE + STILL))
turn_to=$((turn_from + TURN))
quit_at=$((turn_to + AFTER))
# Enter (and the first pad's A) once a second through the start screens; the
# boot list stops once the world is ready.
enter=$(seq -s, 5 1 120 | sed 's/\([0-9]*\)/\1:Enter/g')

echo "camera test: still ${SETTLE}+${STILL} s, turning ${TURN} s, still ${AFTER} s, then closing"
echo "camera test: leave the keyboard and pad alone until the game closes"
before=$(readlink -f "$root/local/run/last.log" 2>/dev/null || true)
EXE=$exe "$root/run.sh" play \
  VICTORY_KEYS="$enter" \
  VICTORY_KEYS_WORLD="${turn_from}-${turn_to}:L" \
  VICTORY_KEYS_WORLD_DRAWS="$WORLD_DRAWS" \
  VICTORY_QUIT_WORLD="$quit_at" \
  "$@" || true
log=$(readlink -f "$root/local/run/last.log" 2>/dev/null || true)
if [ -z "$log" ] || [ "$log" = "$before" ]; then
  echo "camera test: no new play log" >&2
  exit 1
fi
echo
echo "camera test: $log"
[ $# -gt 0 ] && echo "camera test: with $*"
python3 -I "$root/tools/camera-report.py" "$log" "$SETTLE" "$STILL" "$TURN" "$AFTER"
