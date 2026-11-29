/*
 * Minimal GLEW replacement for the Scorched3D mobile port.
 *
 * Scorched3D only uses GLEW to (a) get prototypes for ARB/EXT entry points
 * and (b) test extension flags.  gl4es exports every entry point the game
 * uses as a real function, so prototypes come straight from gl4es' glext.h
 * and the flags are filled in from the GL_EXTENSIONS string by glewInit().
 */
#ifndef S3D_GLEW_SHIM_H
#define S3D_GLEW_SHIM_H

#ifndef GL_GLEXT_PROTOTYPES
#define GL_GLEXT_PROTOTYPES 1
#endif
#include <GL/gl.h>
#include <GL/glext.h>
/* real GLEW pulls in GLU too, and Scorched3D relies on that */
#include <GL/glu.h>

#ifdef __cplusplus
extern "C" {
#endif

#define GLEW_OK 0
#define GLEW_NO_ERROR 0
#define GLEW_ERROR_NO_GL_VERSION 1
#define GLEW_VERSION 1

typedef unsigned char GLboolean_glew;

GLenum glewInit(void);
const GLubyte *glewGetErrorString(GLenum error);
const GLubyte *glewGetString(GLenum name);
GLboolean glewIsSupported(const char *name);

#define S3D_GLEW_FLAGS(X) \
	X(ARB_multitexture) X(ARB_vertex_buffer_object) X(ARB_texture_env_combine) \
	X(ARB_texture_cube_map) X(EXT_texture_cube_map) X(SGIS_generate_mipmap) \
	X(EXT_blend_color) X(EXT_framebuffer_object) X(EXT_draw_range_elements) \
	X(ARB_fragment_shader) X(ARB_vertex_shader) X(ARB_shader_objects) \
	X(ARB_shadow) X(ARB_depth_texture) X(ARB_texture_non_power_of_two) \
	X(ARB_point_sprite) X(EXT_texture_filter_anisotropic)

#define S3D_GLEW_DECL(name) extern GLboolean __s3d_GLEW_##name;
S3D_GLEW_FLAGS(S3D_GLEW_DECL)
#undef S3D_GLEW_DECL

#define GLEW_ARB_multitexture            __s3d_GLEW_ARB_multitexture
#define GLEW_ARB_vertex_buffer_object    __s3d_GLEW_ARB_vertex_buffer_object
#define GLEW_ARB_texture_env_combine     __s3d_GLEW_ARB_texture_env_combine
#define GLEW_ARB_texture_cube_map        __s3d_GLEW_ARB_texture_cube_map
#define GLEW_EXT_texture_cube_map        __s3d_GLEW_EXT_texture_cube_map
#define GLEW_SGIS_generate_mipmap        __s3d_GLEW_SGIS_generate_mipmap
#define GLEW_EXT_blend_color             __s3d_GLEW_EXT_blend_color
#define GLEW_EXT_framebuffer_object      __s3d_GLEW_EXT_framebuffer_object
#define GLEW_EXT_draw_range_elements     __s3d_GLEW_EXT_draw_range_elements
#define GLEW_ARB_fragment_shader         __s3d_GLEW_ARB_fragment_shader
#define GLEW_ARB_vertex_shader           __s3d_GLEW_ARB_vertex_shader
#define GLEW_ARB_shader_objects          __s3d_GLEW_ARB_shader_objects
#define GLEW_ARB_shadow                  __s3d_GLEW_ARB_shadow
#define GLEW_ARB_depth_texture           __s3d_GLEW_ARB_depth_texture
#define GLEW_ARB_texture_non_power_of_two __s3d_GLEW_ARB_texture_non_power_of_two
#define GLEW_ARB_point_sprite            __s3d_GLEW_ARB_point_sprite
#define GLEW_EXT_texture_filter_anisotropic __s3d_GLEW_EXT_texture_filter_anisotropic

#ifdef __cplusplus
}
#endif

#endif
