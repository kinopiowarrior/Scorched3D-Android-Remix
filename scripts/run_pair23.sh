#!/bin/bash
# Two phones on this machine with version 23's twelve weapons (tests/headless_friends23_host.txt and
# _join.txt), then tests/tools/items23.py pair on the two logs: the same game on both, line for line, all twelve
# fired, and what a Mirror Shield did to a Laser.
#   scripts/run_pair23.sh <name>
# Which build runs is chosen as for run_headless_test.sh (BIN or S3D_BUILD); HOSTBIN names another binary for
# the host - the checking build, say.  Never two of these at once on one machine: the phone that joins takes the
# first game it finds.
set -u
PORT=$(cd "$(dirname "$0")/.." && pwd)
NAME=${1:?usage: run_pair23.sh <name>}
export S3D_TEST_MONEY=400000 S3D_TEST_WIND=0 S3D_TEST_BLASTLOG=1 S3D_TIMING=1
export S3D_TEST_OFFER="Laser,Heavy Shield,Parachute,Infiltrator,RPG,Roller MIRV,Roller Pit,Angry Mole,Inferno Cage,Self Destruct,Mirror Shield,Earthquake,Meteor Shower,Lightning Strike,Lightning Storm"
export S3D_TEST_LANDSCAPE=${S3D_TEST_LANDSCAPE:-Pyramids,data/landscapes/texdesert.xml,1234}
T=${TIMEOUT:-1500}; WAIT=${WAIT:-25}
if [ -n "${HOSTBIN:-}" ]; then
  (BIN=$HOSTBIN TIMEOUT=$T bash "$PORT/scripts/run_headless_test.sh" "${NAME}_host" "$PORT/tests/headless_friends23_host.txt" 1600x720 > "/tmp/${NAME}_host.out" 2>&1) &
else
  (TIMEOUT=$T bash "$PORT/scripts/run_headless_test.sh" "${NAME}_host" "$PORT/tests/headless_friends23_host.txt" 1600x720 > "/tmp/${NAME}_host.out" 2>&1) &
fi
sleep "$WAIT"
TIMEOUT=$((T - WAIT - 5)) bash "$PORT/scripts/run_headless_test.sh" "${NAME}_join" "$PORT/tests/headless_friends23_join.txt" 1600x720 > "/tmp/${NAME}_join.out" 2>&1
wait
H=$(grep -o 'out=.*' "/tmp/${NAME}_host.out" | cut -d= -f2); J=$(grep -o 'out=.*' "/tmp/${NAME}_join.out" | cut -d= -f2)
echo "host: $H   other phone: $J"
python3 "$PORT/tests/tools/items23.py" pair "$H/log.txt" "$J/log.txt"
