/* Extension flag detection for the GLEW replacement (see GL/glew.h). */
#include <GL/glew.h>
#include <string.h>

#define S3D_GLEW_DEF(name) GLboolean __s3d_GLEW_##name = GL_FALSE;
S3D_GLEW_FLAGS(S3D_GLEW_DEF)
#undef S3D_GLEW_DEF

static int has_ext(const char *exts, const char *name)
{
	size_t n = strlen(name);
	const char *p = exts;
	while (p && (p = strstr(p, name)) != NULL) {
		if ((p == exts || p[-1] == ' ') && (p[n] == ' ' || p[n] == '\0')) return 1;
		p += n;
	}
	return 0;
}

GLboolean glewIsSupported(const char *name)
{
	const char *exts = (const char *) glGetString(GL_EXTENSIONS);
	return (exts && has_ext(exts, name)) ? GL_TRUE : GL_FALSE;
}

GLenum glewInit(void)
{
	const char *exts = (const char *) glGetString(GL_EXTENSIONS);
	if (!exts) return GLEW_ERROR_NO_GL_VERSION;
#define S3D_GLEW_SET(name) __s3d_GLEW_##name = has_ext(exts, "GL_" #name) ? GL_TRUE : GL_FALSE;
	S3D_GLEW_FLAGS(S3D_GLEW_SET)
#undef S3D_GLEW_SET
	/* gl4es implements glDrawRangeElements (GL 1.2 core) even when the
	 * extension string does not list it */
	__s3d_GLEW_EXT_draw_range_elements = GL_TRUE;
	return GLEW_OK;
}

const GLubyte *glewGetErrorString(GLenum error)
{
	return (const GLubyte *) (error == GLEW_OK ? "No error" : "No GL context");
}

const GLubyte *glewGetString(GLenum name)
{
	return (const GLubyte *) "s3d-glew-shim 1.0";
}
