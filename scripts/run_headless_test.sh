#!/bin/bash
# Run the headless Scorched3D build with an event script.
#   run_test.sh <name> <script> [WxH] [home-dir]
# Output (screenshots + log) goes to a new directory /home/claude/work/test/<name>-<n>
set -u
NAME=$1; SCRIPT=$2; SIZE=${3:-1600x720}; HOMEDIR=${4:-}
BASE=${S3D_TEST_BASE:-$HOME/work/test}
n=1; while [ -e "$BASE/$NAME-$n" ]; do n=$((n+1)); done
OUT="$BASE/$NAME-$n"; mkdir -p "$OUT"
[ -z "$HOMEDIR" ] && HOMEDIR="$OUT/home"
mkdir -p "$HOMEDIR"
cp "$SCRIPT" "$OUT/script.txt"
S3D_TEST_SIZE=$SIZE S3D_TEST_SCRIPT="$OUT/script.txt" S3D_TEST_OUT="$OUT" \
S3D_TEST_DATA=${S3D_GAME:-$(cd "$(dirname "$0")/.." && pwd)/game} S3D_TEST_HOME="$HOMEDIR" \
  timeout ${TIMEOUT:-600} ${BIN:-${S3D_BUILD:-$HOME/work/build-host/game}/scorched3d-headless} > "$OUT/log.txt" 2>&1
echo "exit=$? out=$OUT"
