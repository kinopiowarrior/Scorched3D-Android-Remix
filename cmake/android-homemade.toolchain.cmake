# CMake toolchain for building Android (arm64-v8a) binaries with the host
# clang/lld and the sysroot assembled by tools/make_sysroot.py.
#
# Required cache variables (pass with -D):
#   S3D_SYSROOT   path to the generated sysroot
#   S3D_RESOURCE  clang resource dir that contains the Android compiler-rt
#                 builtins (lib/linux/libclang_rt.builtins-aarch64-android.a)
# Optional:
#   S3D_PREFIX    install prefix of already-built dependencies
#   S3D_NO_RUNTIME_LIBS  ON while bootstrapping the runtimes themselves
#
# With the official NDK use $NDK/build/cmake/android.toolchain.cmake instead;
# the project's CMakeLists works with both.

set(CMAKE_SYSTEM_NAME Linux)
set(CMAKE_SYSTEM_PROCESSOR aarch64)
set(CMAKE_SYSTEM_VERSION 24)
set(ANDROID TRUE)
set(ANDROID_ABI arm64-v8a)
set(ANDROID_PLATFORM_LEVEL 24)
set(ANDROID_NATIVE_API_LEVEL 24)
set(S3D_HOMEMADE_NDK TRUE)

set(_triple aarch64-linux-android24)
foreach(_lang C CXX ASM)
  set(CMAKE_${_lang}_COMPILER_TARGET ${_triple})
endforeach()
set(CMAKE_C_COMPILER clang)
set(CMAKE_CXX_COMPILER clang++)
set(CMAKE_ASM_COMPILER clang)
set(CMAKE_AR llvm-ar CACHE FILEPATH "")
set(CMAKE_RANLIB llvm-ranlib CACHE FILEPATH "")
set(CMAKE_STRIP llvm-strip CACHE FILEPATH "")
set(CMAKE_NM llvm-nm CACHE FILEPATH "")
set(CMAKE_OBJCOPY llvm-objcopy CACHE FILEPATH "")

# Toolchain files are re-read for try_compile projects: forward our variables.
list(APPEND CMAKE_TRY_COMPILE_PLATFORM_VARIABLES S3D_SYSROOT S3D_RESOURCE S3D_PREFIX S3D_NO_RUNTIME_LIBS S3D_EXTRA_FLAGS)

set(CMAKE_SYSROOT ${S3D_SYSROOT})

set(_common "-fPIC -ffunction-sections -fdata-sections -funwind-tables -fstack-protector-strong -no-canonical-prefixes")
if(S3D_RESOURCE)
  set(_common "${_common} -resource-dir=${S3D_RESOURCE}")
endif()
if(S3D_EXTRA_FLAGS)
  set(_common "${_common} ${S3D_EXTRA_FLAGS}")
endif()
set(CMAKE_C_FLAGS_INIT "${_common}")
set(CMAKE_CXX_FLAGS_INIT "${_common}")
set(CMAKE_ASM_FLAGS_INIT "${_common}")

set(_ld "-fuse-ld=lld -Wl,--build-id=sha1 -Wl,-z,relro -Wl,-z,now -Wl,-z,max-page-size=16384 -Wl,--gc-sections -Wl,--no-undefined-version")
if(S3D_NO_RUNTIME_LIBS)
  # bootstrapping compiler-rt / libc++: nothing to link against yet
  set(_ld "${_ld} -nostdlib")
  set(CMAKE_TRY_COMPILE_TARGET_TYPE STATIC_LIBRARY)
else()
  set(_ld "${_ld} -rtlib=compiler-rt -unwindlib=libunwind -static-libstdc++")
endif()
set(CMAKE_SHARED_LINKER_FLAGS_INIT "${_ld}")
set(CMAKE_MODULE_LINKER_FLAGS_INIT "${_ld}")
set(CMAKE_EXE_LINKER_FLAGS_INIT "${_ld} -pie")

set(CMAKE_FIND_ROOT_PATH ${S3D_SYSROOT} ${S3D_PREFIX})
set(CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER)
set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_PACKAGE ONLY)
set(CMAKE_LIBRARY_ARCHITECTURE aarch64-linux-android)
# stub libraries for the API level live in a versioned subdirectory
list(APPEND CMAKE_SYSTEM_LIBRARY_PATH /usr/lib/aarch64-linux-android/24 /usr/lib/aarch64-linux-android)
