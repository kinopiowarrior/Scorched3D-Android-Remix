#!/bin/bash
# Build the release APK and the source archive.
#   scripts/make_dist.sh <outdir>
# Expects the Android build in $WORK/build-android-arm64/game (see README).
set -euo pipefail
PORT=$(cd "$(dirname "$0")/.." && pwd)
WORK=${WORK:-$HOME/work}
OUT=${1:?usage: make_dist.sh <outdir>}
VERSION_NAME=${VERSION_NAME:-44.3-mobile.30}
VERSION_CODE=${VERSION_CODE:-30}
LIB=$WORK/build-android-arm64/game/libscorched3d.so
if [ -n "${ANDROID_NDK:-}" ]; then
  SYSROOT_LIBS=${SYSROOT_LIBS:-$ANDROID_NDK/toolchains/llvm/prebuilt/linux-x86_64/sysroot/usr/lib/aarch64-linux-android/24}
else
  SYSROOT_LIBS=${SYSROOT_LIBS:-$WORK/sysroot/usr/lib/aarch64-linux-android/24}
fi
mkdir -p "$OUT"
STAGE=$(mktemp -d)

# 1. library: check, strip
python3 "$PORT/tools/check_elf.py" "$LIB" "$SYSROOT_LIBS"
llvm-strip --strip-unneeded -o "$STAGE/libscorched3d.so" "$LIB" 2>/dev/null \
  || llvm-strip-18 --strip-unneeded -o "$STAGE/libscorched3d.so" "$LIB"

# 2. APK
APK="$OUT/Scorched3D-$VERSION_NAME-arm64.apk"
python3 "$PORT/tools/build_apk.py" --lib "$STAGE/libscorched3d.so" --game "$PORT/game" \
  --keydir "$PORT/signing" --out "$APK" --version-code "$VERSION_CODE" --version-name "$VERSION_NAME"

# 3. source archive: the port without the Scorched3D checkout, plus the game
#    patch and the unstripped library (for symbolising crash reports)
#    (every new file of the port - sources wherever they are under src/,
#    the note in the Apocalypse mod's folder, the burning logo's two
#    pictures - has to be known to git to be part of the patch)
git -C "$PORT/game" add -N src data/globalmods data/images
#    (-M: a file that was only moved - version 17 moved 283 of the Apocalypse
#    mod's files to where both games find them - is a rename in the patch,
#    not its contents twice)
git -C "$PORT/game" diff -M --binary HEAD -- . ':(exclude)data/lang/lang_undefined.resource' \
  > "$PORT/scorched3d-android.patch"
SRC="$STAGE/scorched3d-android-port"
mkdir -p "$SRC/symbols"
( cd "$PORT" && tar --exclude=./game --exclude=./signing --exclude=./.git --exclude='__pycache__' --exclude='./tests/tools/*.so' -cf - . ) | tar -xf - -C "$SRC"
cp "$LIB" "$SRC/symbols/libscorched3d.so"
( cd "$STAGE" && rm -f "$OUT/scorched3d-android-port-src.zip" \
  && zip -qr -9 "$OUT/scorched3d-android-port-src.zip" scorched3d-android-port )
rm -rf "$STAGE"
ls -la "$OUT"
