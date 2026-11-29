#!/bin/bash
# What the game does per second, part by part (the main menu, the list of lands, the shop, a round):
#
#   scripts/run_load.sh [gpu class 0|1|2] [WxH] [landscape,texture file,seed]
#
# Runs tests/headless_load.txt on the headless build with the test backend's load lines and, where
# tests/tools/libglcount.so is built (see scripts/run_draw_compare.sh), the counts of draw calls, and prints the
# table of tests/tools/load_report.py.  S3D_PACING_DEBUG=1 adds the frame governor's own line every second.
set -u
PORT=$(cd "$(dirname "$0")/.." && pwd)
CLS=${1:-2}
SIZE=${2:-1600x720}
LAND=${3:-oldstyle,data/landscapes/texdefault.xml,4321}
COUNT=${GLCOUNT:-$PORT/tests/tools/libglcount.so}
OUTFILE=$(mktemp)
if [ -f "$COUNT" ]; then export LIBGL_GLES="$COUNT" GLCOUNT_OUT="$OUTFILE" GLCOUNT_SECONDS=1; fi
RES=$(S3D_TEST_LOAD=1 S3D_GPU_CLASS=$CLS S3D_TEST_LANDSCAPE="$LAND" S3D_TEST_WIND=0 TIMEOUT=${TIMEOUT:-900} \
	bash "$PORT/scripts/run_headless_test.sh" "${NAME:-load_c$CLS}" "${SCRIPT:-$PORT/tests/headless_load.txt}" "$SIZE")
echo "$RES"
DIR=${RES##*out=}
cp "$OUTFILE" "$DIR/glcount.txt"
grep -E "RESULT" "$DIR/log.txt" | tail -1
python3 "$PORT/tests/tools/load_report.py" "$DIR/log.txt" "$DIR/glcount.txt" | tee "$DIR/load.txt"
