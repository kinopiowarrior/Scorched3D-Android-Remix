#!/bin/bash
# run_mock.sh <name> <script> [home] [WxH] [apk]
set -u
NAME=$1; SCRIPT=$2; HOMEDIR=${3:-}; SIZE=${4:-2400x1080}; APK=${5:?usage: run_mock_test.sh name script home size apk}
BASE=${S3D_TEST_BASE:-$HOME/work/mock}
n=1; while [ -e "$BASE/$NAME-$n" ]; do n=$((n+1)); done
OUT="$BASE/$NAME-$n"; mkdir -p "$OUT"
[ -z "$HOMEDIR" ] && HOMEDIR="$OUT/home"
mkdir -p "$HOMEDIR"
cp "$SCRIPT" "$OUT/script.txt"
S3D_TEST_APK=$APK S3D_TEST_HOME="$HOMEDIR" S3D_TEST_SIZE=$SIZE S3D_TEST_OUT="$OUT" \
S3D_TEST_SCRIPT="$OUT/script.txt" env ${MOCK_ENV:-} \
  timeout ${TIMEOUT:-900} ${BIN:-${S3D_BUILD:-$HOME/work/build-host/game}/scorched3d_androidmock} > "$OUT/log.txt" 2>&1
echo "exit=$? out=$OUT"
grep -E "\[mock\] (ERROR|RESULT)" "$OUT/log.txt" | head -20
