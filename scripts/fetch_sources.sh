#!/bin/bash
# Fetch all third-party sources needed for the Scorched3D Android port.
# Uses shallow (and where useful, partial+sparse) clones.
#   EXT=<dir> scripts/fetch_sources.sh      (default ~/ext)
set -u
EXT=${EXT:-$HOME/ext}
LOG=$EXT/fetch.log
mkdir -p "$EXT"
cd "$EXT"

clone() { # name url ref [sparse paths...]
  local name=$1 url=$2 ref=$3; shift 3
  if [ -d "$name/.git" ] && git -C "$name" rev-parse HEAD >/dev/null 2>&1; then
    if [[ "$ref" =~ ^[0-9a-f]{40}$ ]] && [ "$(git -C "$name" rev-parse HEAD)" != "$ref" ]; then
      echo "$name must be at $ref. Use a fresh EXT directory or update the checkout." >&2
      return 1
    fi
    echo "[skip] $name already present" >>"$LOG"; return 0
  fi
  rm -rf "$name"
  local start=$(date +%s)
  if [[ "$ref" =~ ^[0-9a-f]{40}$ ]]; then
    { git init -q "$name" && git -C "$name" remote add origin "$url" \
        && timeout 1500 git -C "$name" fetch --depth 1 origin "$ref" \
        && git -C "$name" checkout -q --detach FETCH_HEAD; } >>"$LOG" 2>&1
  elif [ $# -gt 0 ]; then
    GIT_LFS_SKIP_SMUDGE=1 timeout 1500 git clone --depth 1 --filter=blob:none --sparse --branch "$ref" "$url" "$name" >>"$LOG" 2>&1 \
      && git -C "$name" sparse-checkout set --no-cone "$@" >>"$LOG" 2>&1
  else
    GIT_LFS_SKIP_SMUDGE=1 timeout 1500 git clone --depth 1 --branch "$ref" "$url" "$name" >>"$LOG" 2>&1
  fi
  local rc=$?
  echo "[$( [ $rc -eq 0 ] && echo ok || echo FAIL:$rc )] $name ($ref) in $(( $(date +%s) - start ))s, $(du -sh "$name" 2>/dev/null | cut -f1)" >>"$LOG"
  return "$rc"
}

echo "=== fetch started $(date)" >>"$LOG"
clone bionic        https://github.com/aosp-mirror/platform_bionic ndk-r27c \
  '/libc/include/' '/libc/kernel/' '/libc/arch-common/' '/libc/libc.map.txt' '/libm/libm.map.txt' '/libdl/libdl.map.txt' '/libc/private/' '/libm/include/'
clone sdl12         https://github.com/libsdl-org/SDL-1.2 main
clone sdlnet12      https://github.com/libsdl-org/SDL_net SDL-1.2
clone gl4es         https://github.com/ptitSeb/gl4es bc4314d8369f169d3fa81c5ed1b46b3dba4e74a5 || exit 1
clone glu           https://github.com/ptitSeb/GLU master
clone openal-soft   https://github.com/kcat/openal-soft 1.23.1
clone zlib          https://github.com/madler/zlib v1.3.1
clone libpng        https://github.com/pnggroup/libpng v1.6.44
clone libjpeg-turbo https://github.com/libjpeg-turbo/libjpeg-turbo 3.0.4
clone freetype      https://github.com/freetype/freetype VER-2-13-3
clone ogg           https://github.com/xiph/ogg v1.3.5
clone vorbis        https://github.com/xiph/vorbis v1.3.7
clone expat         https://github.com/libexpat/libexpat R_2_6_4
clone egl-registry  https://github.com/KhronosGroup/EGL-Registry main '/api/'
clone gl-registry   https://github.com/KhronosGroup/OpenGL-Registry main '/api/'
clone llvm          https://github.com/llvm/llvm-project llvmorg-18.1.3 \
  '/libcxx/' '/libcxxabi/' '/libunwind/' '/runtimes/' '/cmake/' '/llvm/cmake/' '/llvm/utils/llvm-lit/' '/compiler-rt/' '/llvm/include/llvm/Config/' '/third-party/'
clone lua54         https://github.com/lua/lua v5.4.7
# old NDK platform headers + symbol lists (stubs for the homemade sysroot)
clone aosp-development https://github.com/aosp-mirror/platform_development ndk-r14 '/ndk/platforms/'
# framework attribute ids and the resource format (for tools/apk_tools.py)
clone fwbase        https://github.com/aosp-mirror/platform_frameworks_base main \
  '/core/res/res/values/public*.xml' '/core/res/res/values/attrs_manifest.xml' \
  '/libs/androidfw/include/androidfw/ResourceTypes.h' '/native/android/libandroid.map.txt'
# Android 9 resource parsers, only for tools/validate (checks the APK's binary XML)
mkdir -p aosp9
( cd aosp9 && EXT=$EXT/aosp9 clone fwbase https://github.com/aosp-mirror/platform_frameworks_base android-9.0.0_r61 '/libs/androidfw/' \
  && clone syscore https://github.com/aosp-mirror/platform_system_core android-9.0.0_r61 \
     '/libutils/' '/libcutils/include/' '/liblog/include/' '/base/' '/include/' '/libsystem/include/' )
# Scorched3D itself (the port's changes are in scorched3d-android.patch)
if [ ! -d scorched3d/.git ]; then
  git clone --filter=blob:none https://github.com/bberberov/scorched3d scorched3d >>"$LOG" 2>&1 \
    && git -C scorched3d checkout -q 061629b && echo "[ok] scorched3d 061629b" >>"$LOG"
fi
echo "=== fetch finished $(date)" >>"$LOG"
