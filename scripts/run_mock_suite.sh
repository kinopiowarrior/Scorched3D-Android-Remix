#!/bin/bash
# Runs every tests/mock_*.txt on the mocked Android with an APK:
#   scripts/run_mock_suite.sh <apk> <outdir>
# first start (data extraction) into a fresh home, copies of that home for
# the other tests, the Bluetooth pair side by side.  Prints each RESULT line.
set -u
APK=$(readlink -f "${1:?usage: run_mock_suite.sh apk outdir}")
BASE=$(mkdir -p "${2:?outdir}" && readlink -f "$2")
PORT=$(cd "$(dirname "$0")/.." && pwd)
export S3D_TEST_BASE=$BASE BIN=${BIN:-$HOME/work/build-host/game/scorched3d_androidmock}
R="$PORT/scripts/run_mock_test.sh"
T="$PORT/tests"
OPT="$PORT/tests/tools/set_display_option.py"
export TIMEOUT=${TIMEOUT:-900}

rm -rf "$BASE/h0"
bash "$R" first_start "$T/mock_first_start.txt" "$BASE/h0" 2400x1080 "$APK"
for h in hostA btA btB pace kb; do rm -rf "${BASE:?}/$h"; cp -r "$BASE/h0" "$BASE/$h"; done

bash "$R" lifecycle "$T/mock_gameplay_lifecycle.txt" "$BASE/hostA" 2400x1080 "$APK"
MOCK_ENV="S3D_TEST_INSETS=96,0,0,0" bash "$R" rotation "$T/mock_rotation.txt" "$BASE/hostA" 2400x1080 "$APK"
MOCK_ENV="S3D_TEST_INSETS=96,0,0,0 S3D_TEST_NO_WINDOW_RESIZED=1" \
  bash "$R" orientation "$T/mock_orientation_setting.txt" "$BASE/hostA" 2400x1080 "$APK"
bash "$R" keyboard "$T/mock_keyboard.txt" "$BASE/kb" 1080x2400 "$APK"

python3 "$OPT" "$BASE/pace/.scorched3d/display.xml" FramesPerSecondLimit=0 IdleFramesPerSecond=0
MOCK_ENV="S3D_TEST_REFRESH=60,120" bash "$R" pace_caps "$T/mock_pacing_caps26.txt" "$BASE/pace" 320x144 "$APK"
python3 "$OPT" "$BASE/pace/.scorched3d/display.xml" FramesPerSecondLimit=12 IdleFramesPerSecond=10
MOCK_ENV="S3D_TEST_REFRESH=60,120 S3D_PACING_DEBUG=1" bash "$R" pace_idle "$T/mock_pacing_idle26.txt" "$BASE/pace" 320x144 "$APK"

# the Bluetooth game: host, then (20 s later) the joiner
MOCK_ENV="S3D_TEST_BT=1 S3D_TEST_BT_ADDRESS=AA:00:00:00:00:01" \
  bash "$R" bt_host "$T/mock_bt_host.txt" "$BASE/btA" 2400x1080 "$APK" &
sleep 20
MOCK_ENV="S3D_TEST_BT=1 S3D_TEST_BT_ADDRESS=AA:00:00:00:00:02 S3D_TEST_BT_PAIRED=Host_phone=AA:00:00:00:00:01 S3D_TEST_NO_LAN=1" \
  bash "$R" bt_join "$T/mock_bt_join.txt" "$BASE/btB" 2400x1080 "$APK"
wait
echo "== suite done"
for d in "$BASE"/*-[0-9]*; do
  printf '%-40s %s\n' "$(basename "$d")" "$(grep -h 'RESULT' "$d/log.txt" | tail -1)"
done
