#!/bin/bash
# The gate as the one aim mark (tests/headless_gate23.txt), with a home whose profile is as version 22 wrote it
# with another mark chosen; then tests/tools/items23.py gate on the log and on the profile the run left.
#   scripts/run_gate23.sh <name> [WxH]
# Which build runs is chosen as for run_headless_test.sh (BIN or S3D_BUILD).  The home is made under the test
# folder, anew for every name.
set -u
PORT=$(cd "$(dirname "$0")/.." && pwd)
NAME=${1:?usage: run_gate23.sh <name> [WxH]}; SIZE=${2:-1334x600}
BASE=${S3D_TEST_BASE:-$HOME/work/test}
H="$BASE/${NAME}_home"
[ -e "$H" ] && { echo "$H exists: use another name"; exit 1; }
mkdir -p "$H/.scorched3d"
cat > "$H/.scorched3d/mobileprofile.txt" <<'P'
name=Player
tank=
games=3
wins=1
rounds=7
roundsWon=2
kills=5
shots=41
bestKills=2
tutorialDone=1
controls=0
autoDefence=1
followShots=1
slowMotion=1
showMap=1
graphics=1
allSettings=0
vibration=1
aimMark=3
setupOpponents=1
setupSkill=0
setupMoney=1
friendsTeams=0
setupMod=0
friendsMod=0
setupPractice=0
setupTwists=0
friendsTwists=1
setupTurnTime=0
friendsTurnTime=3
friendsLink=0
friendsJoinBoost=0
setupEasy=0
friendsEasy=0
setupRounds=1
friendsRounds=1
setupLand0=
setupLand1=
friendsLand0=
friendsLand1=
landsOf=19
marksOf=22
campaignStars=
campaignMoney=0
campaignSupplies=
P
export S3D_TIMING=1 S3D_TEST_WIND=0 S3D_TEST_LANDSCAPE=${S3D_TEST_LANDSCAPE:-hilly,data/landscapes/texdefault.xml,1234}
S3D_TEST_DPI=${S3D_TEST_DPI:-333} TIMEOUT=${TIMEOUT:-400} bash "$PORT/scripts/run_headless_test.sh" "$NAME" "$PORT/tests/headless_gate23.txt" "$SIZE" "$H" > "/tmp/${NAME}.out" 2>&1
D=$(grep -o 'out=.*' "/tmp/${NAME}.out" | cut -d= -f2)
echo "run: $D"
python3 "$PORT/tests/tools/items23.py" gate "$D/log.txt" "$H/.scorched3d/mobileprofile.txt"
