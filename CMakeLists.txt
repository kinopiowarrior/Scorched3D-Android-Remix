# Scorched3D mobile port - game build.
#
# Builds the Scorched3D client (which also contains the in-process server
# used for single player) together with the platform layer:
#   S3D_BACKEND=android   -> libscorched3d.so for a NativeActivity APK
#   S3D_BACKEND=headless  -> scorched3d-headless, a Linux test executable, and
#                            scorched3d_androidmock (the Android backend running
#                            on a mocked Android) when S3D_ANDROID_INCLUDE is set
#
# Dependencies are expected as static libraries in S3D_PREFIX (see
# build_deps.sh).  Works with tools/android-homemade.toolchain.cmake and with
# the official NDK toolchain file.
cmake_minimum_required(VERSION 3.16)
project(scorched3d_mobile C CXX)

set(S3D_GAME_DIR ${CMAKE_CURRENT_SOURCE_DIR}/game CACHE PATH "Scorched3D source tree (src/ and data/)")
set(S3D_PREFIX "" CACHE PATH "install prefix of the dependencies")
set(S3D_EXT "" CACHE PATH "directory with fetched third-party sources (for Lua)")
set(S3D_BACKEND "android" CACHE STRING "android or headless")
set(PORT ${CMAKE_CURRENT_SOURCE_DIR})

include(${PORT}/cmake/s3d_sources.cmake)

# ---- Lua 5.4 -------------------------------------------------------------
file(GLOB LUA_SRC ${S3D_EXT}/lua54/*.c)
list(FILTER LUA_SRC EXCLUDE REGEX "/(lua|luac|ltests|onelua)\\.c$")
add_library(s3d_lua STATIC ${LUA_SRC})
target_compile_definitions(s3d_lua PRIVATE LUA_USE_POSIX)
target_compile_options(s3d_lua PRIVATE -w)

# ---- shims for GLEW / ALUT / FFTW ----------------------------------------
add_library(s3d_shims STATIC
  ${PORT}/platform/shims/glew_shim.c
  ${PORT}/platform/shims/alut_shim.c
  ${PORT}/platform/shims/fftw_shim.c)
target_include_directories(s3d_shims PRIVATE ${PORT}/platform/shims
  ${S3D_PREFIX}/include/gl4es ${S3D_PREFIX}/include)

# ---- the game ------------------------------------------------------------
# compiled once as an object library and linked into every front end
file(GLOB S3D_TOUCH_SRC CONFIGURE_DEPENDS ${S3D_GAME_DIR}/src/client/touch/*.cpp)
add_library(s3d_game OBJECT ${scorched3dc_src} ${S3D_TOUCH_SRC})

target_include_directories(s3d_game PUBLIC
  ${PORT}/platform/shims
  ${PORT}/platform
  ${S3D_GAME_DIR}/src/common/porting
  ${S3D_GAME_DIR}/src/common
  ${S3D_GAME_DIR}/src/client
  ${S3D_GAME_DIR}/src/server
  ${S3D_PREFIX}/include
  ${S3D_PREFIX}/include/gl4es
  ${S3D_PREFIX}/include/AL
  ${S3D_PREFIX}/include/freetype2
  ${S3D_EXT}/lua54)
target_compile_definitions(s3d_game PUBLIC
  S3D_DATADIR="." S3D_DOCDIR="./documentation" HAVE_UNISTD_H HAVE_OGG HAVE_SNPRINTF
  YY_NO_UNPUT S3D_MOBILE=1 GL_GLEXT_PROTOTYPES=1 AL_LIBTYPE_STATIC
  HAVE_VA_COPY HAVE_VSNPRINTF HAVE_VASPRINTF HAVE_ASPRINTF)
target_compile_options(s3d_game PRIVATE
  $<$<COMPILE_LANGUAGE:CXX>:-std=gnu++11>
  "$<$<COMPILE_LANGUAGE:CXX>:SHELL:-include ${PORT}/platform/shims/s3d_compat.h>"
  -fno-strict-aliasing -Wno-deprecated-declarations -Wno-unused-result
  -Wno-unused-parameter -Wno-format-security -Wno-register)

set(L ${S3D_PREFIX}/lib)
target_link_libraries(s3d_game PUBLIC
  ${L}/libSDL_net.a ${L}/libSDL.a ${L}/libGLU.a ${L}/libgl4es.a
  ${L}/libopenal.a ${L}/libvorbisfile.a ${L}/libvorbis.a ${L}/libogg.a
  ${L}/libfreetype.a ${L}/libpng16.a ${L}/libjpeg.a ${L}/libexpat.a ${L}/libz.a
  s3d_lua s3d_shims)

if(S3D_BACKEND STREQUAL "android")
  add_library(scorched3d SHARED ${PORT}/platform/android/android_backend.c
    ${PORT}/platform/android/android_net.c ${PORT}/platform/android/s3d_tunnel.c)
  target_link_libraries(scorched3d PRIVATE s3d_game EGL OpenSLES android log dl m)
  target_link_options(scorched3d PRIVATE -Wl,--exclude-libs,ALL -Wl,--no-undefined
    -Wl,--version-script=${PORT}/platform/android/exports.map)
else()
  find_library(EGL_LIB NAMES EGL libEGL.so.1 REQUIRED)
  # Linux test runner with scripted input (see platform/headless)
  add_executable(scorched3d ${PORT}/platform/headless/headless_backend.c)
  set_target_properties(scorched3d PROPERTIES OUTPUT_NAME scorched3d-headless)
  target_link_libraries(scorched3d PRIVATE s3d_game ${EGL_LIB} dl m pthread)

  # The unmodified Android backend on a mocked Android (platform/androidmock),
  # needs the NDK's android/*.h and jni.h (S3D_ANDROID_INCLUDE).
  set(S3D_ANDROID_INCLUDE "" CACHE PATH "include directory of an NDK sysroot (for the android mock)")
  if(S3D_ANDROID_INCLUDE)
    set(MOCK_INC ${CMAKE_CURRENT_BINARY_DIR}/android-headers)
    foreach(h android/asset_manager.h android/configuration.h android/input.h android/keycodes.h
              android/log.h android/looper.h android/native_activity.h android/native_window.h
              android/window.h android/rect.h jni.h)
      configure_file(${S3D_ANDROID_INCLUDE}/${h} ${MOCK_INC}/${h} COPYONLY)
    endforeach()
    # Newer NDK native_window.h includes these additional public types.
    foreach(h android/data_space.h android/hardware_buffer.h)
      if(EXISTS "${S3D_ANDROID_INCLUDE}/${h}")
        configure_file("${S3D_ANDROID_INCLUDE}/${h}" "${MOCK_INC}/${h}" COPYONLY)
      endif()
    endforeach()
    add_executable(scorched3d_androidmock ${PORT}/platform/android/android_backend.c
      ${PORT}/platform/android/android_net.c ${PORT}/platform/android/s3d_tunnel.c
      ${PORT}/platform/androidmock/mock_android.c)
    target_include_directories(scorched3d_androidmock BEFORE PRIVATE ${MOCK_INC})
    # frame records, as the phone's library has them (the crash report walks them)
    set_source_files_properties(${PORT}/platform/android/android_backend.c
      ${PORT}/platform/androidmock/mock_android.c PROPERTIES COMPILE_OPTIONS "-fno-omit-frame-pointer;-mno-omit-leaf-frame-pointer")
    # ANDROID: EGLNativeWindowType becomes ANativeWindow* like on a device
    target_compile_definitions(scorched3d_androidmock PRIVATE _GNU_SOURCE ANDROID)
    target_link_libraries(scorched3d_androidmock PRIVATE s3d_game ${EGL_LIB} dl m pthread)
    # the backend finds these (Android 11+ NDK functions) with dlsym()
    target_link_options(scorched3d_androidmock PRIVATE
      -Wl,--export-dynamic-symbol=ANativeWindow_setFrameRate
      -Wl,--export-dynamic-symbol=ANativeWindow_setFrameRateWithChangeStrategy)
  endif()
endif()
