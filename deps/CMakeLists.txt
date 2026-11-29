# Builds SDL 1.2 (with the s3d video driver), SDL_net 1.2 and GLU as static
# libraries for the Scorched3D mobile port.  Upstream sources are taken from
# ${EXT}; SDL is patched on the fly (driver registration) into the build dir.
cmake_minimum_required(VERSION 3.16)
project(s3d_deps C CXX)

set(EXT "" CACHE PATH "directory with the fetched sources")
set(GL4ES_INCLUDE "" CACHE PATH "gl4es include directory")
set(PORT_DIR ${CMAKE_CURRENT_SOURCE_DIR}/..)
set(SDL ${EXT}/sdl12)

# ---- SDL 1.2 -----------------------------------------------------------
# Register the s3d driver in SDL_video.c / SDL_sysvideo.h
file(READ ${SDL}/src/video/SDL_video.c _video)
string(REPLACE "static VideoBootStrap *bootstrap[] = {"
  "static VideoBootStrap *bootstrap[] = {\n#if SDL_VIDEO_DRIVER_S3D\n\t&S3D_bootstrap,\n#endif" _video "${_video}")
file(WRITE ${CMAKE_BINARY_DIR}/gen/SDL_video.c "${_video}")
file(READ ${SDL}/src/video/SDL_sysvideo.h _sys)
string(REPLACE "extern VideoBootStrap QZ_bootstrap;"
  "extern VideoBootStrap QZ_bootstrap;\n#endif\n#if SDL_VIDEO_DRIVER_S3D\nextern VideoBootStrap S3D_bootstrap;" _sys "${_sys}")
file(WRITE ${CMAKE_BINARY_DIR}/gen/SDL_sysvideo.h "${_sys}")

file(GLOB SDL_SRC
  ${SDL}/src/SDL.c ${SDL}/src/SDL_error.c ${SDL}/src/SDL_fatal.c
  ${SDL}/src/cpuinfo/SDL_cpuinfo.c
  ${SDL}/src/events/*.c
  ${SDL}/src/file/SDL_rwops.c
  ${SDL}/src/loadso/dlopen/SDL_sysloadso.c
  ${SDL}/src/stdlib/*.c
  ${SDL}/src/thread/SDL_thread.c ${SDL}/src/thread/pthread/*.c
  ${SDL}/src/timer/SDL_timer.c ${SDL}/src/timer/unix/SDL_systimer.c
  ${SDL}/src/video/SDL_RLEaccel.c ${SDL}/src/video/SDL_blit.c ${SDL}/src/video/SDL_blit_0.c
  ${SDL}/src/video/SDL_blit_1.c ${SDL}/src/video/SDL_blit_A.c ${SDL}/src/video/SDL_blit_N.c
  ${SDL}/src/video/SDL_bmp.c ${SDL}/src/video/SDL_cursor.c ${SDL}/src/video/SDL_gamma.c
  ${SDL}/src/video/SDL_pixels.c ${SDL}/src/video/SDL_stretch.c ${SDL}/src/video/SDL_surface.c
  ${SDL}/src/video/SDL_yuv.c ${SDL}/src/video/SDL_yuv_sw.c
)
list(APPEND SDL_SRC ${CMAKE_BINARY_DIR}/gen/SDL_video.c ${PORT_DIR}/platform/sdl_s3d/SDL_s3dvideo.c)

add_library(SDL STATIC ${SDL_SRC})
target_include_directories(SDL PRIVATE
  ${CMAKE_BINARY_DIR}/gen                # patched SDL_sysvideo.h first
  ${CMAKE_CURRENT_SOURCE_DIR}/sdl12      # our SDL_config.h
  ${SDL}/include ${SDL}/src ${SDL}/src/video ${SDL}/src/events ${SDL}/src/audio
  ${SDL}/src/thread ${SDL}/src/thread/pthread ${SDL}/src/timer
  ${PORT_DIR}/platform ${GL4ES_INCLUDE})
target_compile_definitions(SDL PRIVATE _GNU_SOURCE=1 _REENTRANT)
target_compile_options(SDL PRIVATE -w -fno-strict-aliasing)

# ---- SDL_net 1.2 --------------------------------------------------------
add_library(SDL_net STATIC ${EXT}/sdlnet12/SDLnet.c ${EXT}/sdlnet12/SDLnetTCP.c
  ${EXT}/sdlnet12/SDLnetUDP.c ${EXT}/sdlnet12/SDLnetselect.c)
target_include_directories(SDL_net PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/sdl12 ${SDL}/include ${EXT}/sdlnet12)
target_compile_options(SDL_net PRIVATE -w)

# ---- GLU (libutil + libtess) ---------------------------------------------
set(GLU ${EXT}/glu)
set(GLU_SRC)
foreach(f error glue mipmap project quad registry)
  list(APPEND GLU_SRC ${GLU}/src/libutil/${f}.c)
endforeach()
foreach(f dict geom memalloc mesh normal priorityq render sweep tess tessmono)
  list(APPEND GLU_SRC ${GLU}/src/libtess/${f}.c)
endforeach()
add_library(GLU STATIC ${GLU_SRC})
target_include_directories(GLU PRIVATE ${GLU}/include ${GLU}/src/include ${GL4ES_INCLUDE})
target_compile_definitions(GLU PRIVATE LIBRARYBUILD)
target_compile_options(GLU PRIVATE -w -fsigned-char)

install(TARGETS SDL SDL_net GLU ARCHIVE DESTINATION lib)
file(GLOB SDL_HEADERS ${SDL}/include/*.h)
list(FILTER SDL_HEADERS EXCLUDE REGEX "SDL_config")
install(FILES ${SDL_HEADERS} ${CMAKE_CURRENT_SOURCE_DIR}/sdl12/SDL_config.h DESTINATION include/SDL)
install(FILES ${EXT}/sdlnet12/SDL_net.h DESTINATION include/SDL)
install(FILES ${EXT}/sdlnet12/SDL_net.h DESTINATION include/SDL_net)
install(FILES ${GLU}/include/GL/glu.h ${GLU}/include/GL/glu_mangle.h DESTINATION include/gl4es/GL)
install(FILES ${PORT_DIR}/platform/s3d_platform.h DESTINATION include)
