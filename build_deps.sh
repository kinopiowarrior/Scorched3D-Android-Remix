#!/bin/bash
# Build all third-party libraries Scorched3D needs as static libraries.
#
#   ./build_deps.sh <target>
#
# targets:
#   android-arm64   cross build with the homemade sysroot (tools/make_sysroot.py)
#                   or, if ANDROID_NDK is set, with the official NDK toolchain
#   host            native Linux build, used for the headless test harness
#
# Environment:
#   EXT      directory containing the fetched sources   (default ~/ext)
#   WORK     build/output root                          (default ~/work)
#   ANDROID_NDK  optional path to an official NDK (r26+)
set -euo pipefail
TARGET=${1:?usage: build_deps.sh android-arm64|host}
EXT=${EXT:-$HOME/ext}
WORK=${WORK:-$HOME/work}
PORT=$(cd "$(dirname "$0")" && pwd)
PREFIX=$WORK/prefix-$TARGET
BUILD=$WORK/build-$TARGET
JOBS=${JOBS:-$(nproc)}
mkdir -p "$PREFIX" "$BUILD"

COMMON=(-G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$PREFIX"
        -DCMAKE_PREFIX_PATH="$PREFIX" -DBUILD_SHARED_LIBS=OFF
        -DCMAKE_POSITION_INDEPENDENT_CODE=ON -DCMAKE_POLICY_VERSION_MINIMUM=3.5)
case "$TARGET" in
  android-arm64)
    if [ -n "${ANDROID_NDK:-}" ]; then
      COMMON+=(-DCMAKE_TOOLCHAIN_FILE="$ANDROID_NDK/build/cmake/android.toolchain.cmake"
               -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=24 -DANDROID_STL=c++_static
               -DCMAKE_FIND_ROOT_PATH="$PREFIX")
    else
      COMMON+=(-DCMAKE_TOOLCHAIN_FILE="$PORT/cmake/android-homemade.toolchain.cmake"
               -DS3D_SYSROOT="$WORK/sysroot" -DS3D_RESOURCE="$WORK/toolchain/clang-resource"
               -DS3D_PREFIX="$PREFIX")
    fi
    OPT_FLAGS=""
    COMMON+=(-DS3D_EXTRA_FLAGS="-fvisibility=hidden")
    ;;
  host)
    COMMON+=(-DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++)
    OPT_FLAGS="-O2 -g -fvisibility=hidden"
    ;;
  *) echo "unknown target $TARGET"; exit 1;;
esac
[ -n "$OPT_FLAGS" ] && COMMON+=(-DCMAKE_C_FLAGS="$OPT_FLAGS" -DCMAKE_CXX_FLAGS="$OPT_FLAGS")

log() { echo "==> [$TARGET] $*"; }

# Apply the port's patches to third-party sources (idempotent).
# patches/<project>-<topic>.patch applies to $EXT/<project>
for p in "$PORT"/patches/*.patch; do
  [ -e "$p" ] || continue
  proj=$(basename "$p"); proj=${proj%%-*}
  if git -C "$EXT/$proj" apply --reverse --check "$p" >/dev/null 2>&1; then continue; fi
  git -C "$EXT/$proj" apply "$p"
  log "patched $proj with $(basename "$p")"
done

cmake_build() { # name srcdir [extra cmake args...]
  local name=$1 src=$2; shift 2
  if [ -f "$BUILD/$name/.done" ]; then log "$name (cached)"; return; fi
  log "$name"
  rm -rf "$BUILD/$name"
  cmake -S "$src" -B "$BUILD/$name" "${COMMON[@]}" "$@" >"$BUILD/$name.configure.log" 2>&1 \
    || { tail -40 "$BUILD/$name.configure.log"; exit 1; }
  cmake --build "$BUILD/$name" -j "$JOBS" >"$BUILD/$name.build.log" 2>&1 \
    || { grep -E "error|Error" "$BUILD/$name.build.log" | head -40; exit 1; }
  cmake --install "$BUILD/$name" >"$BUILD/$name.install.log" 2>&1
  touch "$BUILD/$name/.done"
}

ZLIB_ARGS=(-DZLIB_ROOT="$PREFIX" -DZLIB_LIBRARY="$PREFIX/lib/libz.a" -DZLIB_INCLUDE_DIR="$PREFIX/include")

cmake_build zlib "$EXT/zlib" -DZLIB_BUILD_EXAMPLES=OFF
rm -f "$PREFIX"/lib/libz.so* # only ever link the static one
cmake_build libpng "$EXT/libpng" "${ZLIB_ARGS[@]}" -DPNG_SHARED=OFF -DPNG_STATIC=ON \
  -DPNG_TESTS=OFF -DPNG_TOOLS=OFF -DPNG_FRAMEWORK=OFF -DSKIP_INSTALL_PROGRAMS=ON
if [ "$TARGET" = host ]; then JPEG_SIMD=OFF; else JPEG_SIMD=ON; fi
cmake_build libjpeg-turbo "$EXT/libjpeg-turbo" -DENABLE_SHARED=OFF -DENABLE_STATIC=ON \
  -DWITH_TURBOJPEG=OFF -DWITH_SIMD=$JPEG_SIMD -DWITH_JAVA=OFF -DCMAKE_INSTALL_LIBDIR=lib
cmake_build freetype "$EXT/freetype" "${ZLIB_ARGS[@]}" -DFT_DISABLE_HARFBUZZ=ON \
  -DFT_DISABLE_BROTLI=ON -DFT_DISABLE_BZIP2=ON -DFT_DISABLE_PNG=ON -DFT_REQUIRE_ZLIB=ON
cmake_build ogg "$EXT/ogg" -DINSTALL_DOCS=OFF -DBUILD_TESTING=OFF
cmake_build vorbis "$EXT/vorbis" -DOGG_ROOT="$PREFIX" -DBUILD_TESTING=OFF
cmake_build expat "$EXT/expat/expat" -DEXPAT_BUILD_TOOLS=OFF -DEXPAT_BUILD_EXAMPLES=OFF \
  -DEXPAT_BUILD_TESTS=OFF -DEXPAT_SHARED_LIBS=OFF -DEXPAT_BUILD_DOCS=OFF -DEXPAT_BUILD_PKGCONFIG=ON

AL_ARGS=(-DLIBTYPE=STATIC -DALSOFT_UTILS=OFF -DALSOFT_EXAMPLES=OFF -DALSOFT_TESTS=OFF
         -DALSOFT_INSTALL_CONFIG=OFF -DALSOFT_INSTALL_HRTF_DATA=OFF -DALSOFT_INSTALL_AMBDEC_PRESETS=OFF
         -DALSOFT_INSTALL_EXAMPLES=OFF -DALSOFT_INSTALL_UTILS=OFF -DALSOFT_UPDATE_BUILD_VERSION=OFF
         -DALSOFT_EAX=OFF -DALSOFT_BACKEND_PIPEWIRE=OFF -DALSOFT_BACKEND_PULSEAUDIO=OFF
         -DALSOFT_BACKEND_ALSA=OFF -DALSOFT_BACKEND_OSS=OFF -DALSOFT_BACKEND_SOLARIS=OFF
         -DALSOFT_BACKEND_SNDIO=OFF -DALSOFT_BACKEND_JACK=OFF -DALSOFT_BACKEND_PORTAUDIO=OFF
         -DALSOFT_BACKEND_OBOE=OFF -DALSOFT_RTKIT=OFF -DALSOFT_BACKEND_WAVE=ON)
if [ "$TARGET" = host ]; then
  AL_ARGS+=(-DALSOFT_BACKEND_OPENSL=OFF)
else
  AL_ARGS+=(-DALSOFT_BACKEND_OPENSL=ON -DALSOFT_REQUIRE_OPENSL=ON)
fi
cmake_build openal-soft "$EXT/openal-soft" "${AL_ARGS[@]}"

# gl4es: desktop OpenGL 1.x/2.x on top of GLES2, as a static library that the
# game initialises explicitly after creating its EGL context.
GL4ES_ARGS=(-DSTATICLIB=ON -DNO_INIT_CONSTRUCTOR=ON -DDEFAULT_ES=2 -DNOX11=ON -DNO_GBM=ON)
if [ "$TARGET" = host ]; then GL4ES_ARGS+=(-DANDROID=OFF); else GL4ES_ARGS+=(-DANDROID=ON -DUSE_ANDROID_LOG=ON); fi
if [ ! -f "$BUILD/gl4es/.done" ]; then
  log gl4es
  rm -rf "$BUILD/gl4es"
  cmake -S "$EXT/gl4es" -B "$BUILD/gl4es" "${COMMON[@]}" "${GL4ES_ARGS[@]}" >"$BUILD/gl4es.configure.log" 2>&1 \
    || { tail -40 "$BUILD/gl4es.configure.log"; exit 1; }
  cmake --build "$BUILD/gl4es" -j "$JOBS" >"$BUILD/gl4es.build.log" 2>&1 \
    || { grep -E "error" "$BUILD/gl4es.build.log" | head -40; exit 1; }
  mkdir -p "$PREFIX/lib" "$PREFIX/include/gl4es"
  # gl4es writes its library into its own source tree
  mv "$EXT/gl4es/lib/libGL.a" "$PREFIX/lib/libgl4es.a"
  cp -r "$EXT/gl4es/include/." "$PREFIX/include/gl4es/"
  touch "$BUILD/gl4es/.done"
fi

# GLU (ptitSeb's fork) + SDL 1.2 + SDL_net 1.2 use our own small CMake project.
cmake_build sdl12-glu "$PORT/deps" -DEXT="$EXT" -DS3D_TARGET="$TARGET" -DGL4ES_INCLUDE="$PREFIX/include/gl4es"
log "done: $PREFIX"
