#!/bin/bash
# Version 24's own tests, one after another, each followed by its check (tests/tools/items24.py):
#   townfire  a town on fire: the turns end (tests/headless_townfire24.txt)
#   turncap   the same with the fires as they were and a limit of 40 seconds on a turn's shots: the turn is
#             stopped, the game goes on
#   roundcap  a round that is over while its last shots do not end: the scores come (limit 20 seconds;
#             tests/headless_roundcap24.txt)
#   doomadd doommet doomlig   the twist "Doomsday" on a land without events, on one with meteors of its own
#             and on one with lightning of its own (tests/headless_doomsday24.txt)
#   nosky     the same script without the twist: the land's events are the show they were
#   reactive  the twist "Reactive deaths" (tests/headless_reactive24.txt)
#   plain     the same script without the twist: a tank goes off as it always did
#   scripts/run_tests24.sh <name> [kinds...]      (all nine when none is named)
# Which build runs is chosen as for run_headless_test.sh (BIN or S3D_BUILD).
set -u
PORT=$(cd "$(dirname "$0")/.." && pwd)
NAME=${1:?usage: run_tests24.sh <name> [kinds...]}; shift
KINDS=${*:-townfire turncap roundcap doomadd doommet doomlig nosky reactive plain}
IT="$PORT/tests/tools/items24.py"
export S3D_TIMING=1 S3D_TEST_BLASTLOG=1 S3D_TEST_WIND=0
run() { # kind script   (what else the run needs is in the environment)
  TIMEOUT=${TIMEOUT:-600} bash "$PORT/scripts/run_headless_test.sh" "${NAME}_$1" "$PORT/tests/$2" 720x1560 > "/tmp/${NAME}_$1.out" 2>&1
  OUT=$(grep -o 'out=.*' "/tmp/${NAME}_$1.out" | cut -d= -f2)
  echo "$1: $(grep RESULT "$OUT/log.txt" | tail -1)  $OUT"
}
HILLY=hilly,data/landscapes/texdefault.xml,1234
TOWN="Apoc City,data/landscapes/texcity1_storm.xml,1234"
for k in $KINDS; do
  case $k in
  townfire) S3D_TEST_LANDSCAPE="$TOWN" S3D_TEST_TWIST=14 S3D_TEST_SHOTTIME=1 run townfire headless_townfire24.txt
     python3 "$IT" townfire "$OUT/log.txt" ;;
  turncap) S3D_TEST_LANDSCAPE="$TOWN" S3D_TEST_TWIST=14 S3D_TEST_SHOTTIME=1 S3D_TEST_OLDFIRE=1 S3D_TEST_TURNCAP=40 run turncap headless_townfire24.txt
     python3 "$IT" turncap "$OUT/log.txt" ;;
  roundcap) S3D_TEST_LANDSCAPE="$TOWN" S3D_TEST_TWIST=14 S3D_TEST_OLDFIRE=1 S3D_TEST_TURNCAP=20 run roundcap headless_roundcap24.txt
     python3 "$IT" roundcap "$OUT/log.txt" ;;
  doomadd) S3D_TEST_LANDSCAPE=$HILLY S3D_TEST_TWIST=18 S3D_TEST_SKYRATE=10 run doomadd headless_doomsday24.txt
     python3 "$IT" doomsday "$OUT/log.txt" added ;;
  doommet) S3D_TEST_LANDSCAPE=Moon,data/landscapes/texmoon.xml,1234 S3D_TEST_TWIST=18 run doommet headless_doomsday24.txt
     python3 "$IT" doomsday "$OUT/log.txt" meteors ;;
  doomlig) S3D_TEST_LANDSCAPE=ridge,data/landscapes/texstorm.xml,1234 S3D_TEST_TWIST=18 run doomlig headless_doomsday24.txt
     python3 "$IT" doomsday "$OUT/log.txt" lightning ;;
  nosky) S3D_TEST_LANDSCAPE=Moon,data/landscapes/texmoon.xml,1234 S3D_TEST_TWIST=0 run nosky headless_doomsday24.txt
     python3 "$IT" noskytwist "$OUT/log.txt" ;;
  reactive) S3D_TEST_LANDSCAPE=$HILLY S3D_TEST_TWIST=19 run reactive headless_reactive24.txt
     python3 "$IT" reactive "$OUT/log.txt" ;;
  plain) S3D_TEST_LANDSCAPE=$HILLY S3D_TEST_TWIST=0 run plain headless_reactive24.txt
     python3 "$IT" plaindeaths "$OUT/log.txt" ;;
  *) echo "unknown kind $k" ;;
  esac
done
