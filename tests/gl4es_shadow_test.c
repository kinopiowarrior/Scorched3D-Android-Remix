/*
 * Checks GL_ARB_shadow through gl4es (patches/gl4es-shadow-samplers.patch):
 * a depth texture with GL_TEXTURE_COMPARE_MODE, rendered into through an FBO
 * the way Scorched3D's GLShadowFrameBuffer does it, then sampled from a
 * desktop GLSL shader with sampler2DShadow / shadow2DProj().
 *
 * Build (host, Mesa):
 *   cc -I$PREFIX/include/gl4es tests/gl4es_shadow_test.c $PREFIX/lib/libgl4es.a \
 *      -lEGL -ldl -lm -lpthread -o gl4es_shadow_test
 * (GL_GLEXT_PROTOTYPES matters: without prototypes glUniform1f() gets doubles)
 * Run: EGL_PLATFORM=surfaceless ./gl4es_shadow_test   (exit 0 = pass)
 */
#define GL_GLEXT_PROTOTYPES 1
#include <EGL/egl.h>
#include <GL/gl.h>
#include <GL/glext.h>
#include <gl4esinit.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define W 64
#define H 64

static GLuint compile(GLenum type, const char *src)
{
	GLuint s = glCreateShader(type);
	GLint ok = 0;
	char log[4096];
	glShaderSource(s, 1, &src, NULL);
	glCompileShader(s);
	glGetShaderiv(s, GL_COMPILE_STATUS, &ok);
	if (!ok) {
		glGetShaderInfoLog(s, sizeof(log), NULL, log);
		printf("shader compile failed:\n%s\n", log);
		exit(1);
	}
	return s;
}

static void quad(float x0, float x1, float z)
{
	glBegin(GL_QUADS);
	glTexCoord2f((x0 + 1) / 2, 0); glVertex3f(x0, -1, z);
	glTexCoord2f((x1 + 1) / 2, 0); glVertex3f(x1, -1, z);
	glTexCoord2f((x1 + 1) / 2, 1); glVertex3f(x1, 1, z);
	glTexCoord2f((x0 + 1) / 2, 1); glVertex3f(x0, 1, z);
	glEnd();
}

/* draw the comparison result for reference depth `ref`, read two pixels */
static void sample(GLuint prog, GLuint depth, float ref, unsigned char *left, unsigned char *right)
{
	unsigned char px[W * H * 4];
	glViewport(0, 0, W, H);
	glClearColor(0.5f, 0.5f, 0.5f, 1);
	glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);
	glDisable(GL_DEPTH_TEST);
	glUseProgram(prog);
	glActiveTexture(GL_TEXTURE2);
	glEnable(GL_TEXTURE_2D);
	glBindTexture(GL_TEXTURE_2D, depth);
	glUniform1i(glGetUniformLocation(prog, "shadow"), 2);
	glUniform1f(glGetUniformLocation(prog, "ref"), ref);
	glActiveTexture(GL_TEXTURE0);
	quad(-1, 1, 0);
	glUseProgram(0);
	glReadPixels(0, 0, W, H, GL_RGBA, GL_UNSIGNED_BYTE, px);
	memcpy(left, px + ((H / 2) * W + W / 4) * 4, 4);
	memcpy(right, px + ((H / 2) * W + 3 * W / 4) * 4, 4);
}

int main(void)
{
	EGLint n;
	EGLConfig cfg;
	EGLint cfg_attr[] = { EGL_SURFACE_TYPE, EGL_PBUFFER_BIT, EGL_RENDERABLE_TYPE, EGL_OPENGL_ES2_BIT,
		EGL_RED_SIZE, 8, EGL_GREEN_SIZE, 8, EGL_BLUE_SIZE, 8, EGL_DEPTH_SIZE, 24, EGL_NONE };
	EGLint pb_attr[] = { EGL_WIDTH, W, EGL_HEIGHT, H, EGL_NONE };
	EGLint ctx_attr[] = { EGL_CONTEXT_CLIENT_VERSION, 2, EGL_NONE };
	EGLDisplay dpy;
	EGLSurface surf;
	EGLContext ctx;
	GLuint depth, fbo, prog;
	unsigned char l[4], r[4], l2[4], r2[4];
	int fails = 0;
	const char *ext;
	static const char *vs =
		"varying vec2 uv;\n"
		"void main() { uv = gl_MultiTexCoord0.xy; gl_Position = gl_Vertex; }\n";
	static const char *fs =
		"uniform sampler2DShadow shadow;\n"
		"uniform float ref;\n"
		"varying vec2 uv;\n"
		"void main() {\n"
		"  float s = shadow2DProj(shadow, vec4(uv * 2.0, ref * 2.0, 2.0)).r;\n"
		"  float t = shadow2D(shadow, vec3(uv, ref)).r;\n"
		"  gl_FragColor = vec4(s, t, 0.0, 1.0);\n"
		"}\n";

	setenv("EGL_PLATFORM", "surfaceless", 0);
	setenv("LIBGL_ES", "2", 1);
	setenv("LIBGL_GL", "21", 1);
	initialize_gl4es();
	dpy = eglGetDisplay(EGL_DEFAULT_DISPLAY);
	if (!eglInitialize(dpy, NULL, NULL)) { printf("no EGL\n"); return 2; }
	eglBindAPI(EGL_OPENGL_ES_API);
	eglChooseConfig(dpy, cfg_attr, &cfg, 1, &n);
	surf = eglCreatePbufferSurface(dpy, cfg, pb_attr);
	ctx = eglCreateContext(dpy, cfg, EGL_NO_CONTEXT, ctx_attr);
	eglMakeCurrent(dpy, surf, surf, ctx);

	ext = (const char *) glGetString(GL_EXTENSIONS);
	if (!strstr(ext, "GL_ARB_shadow ") || !strstr(ext, "GL_ARB_depth_texture ")) {
		printf("FAIL: GL_ARB_shadow / GL_ARB_depth_texture not advertised\n");
		return 1;
	}

	/* the shadow map, as GLShadowFrameBuffer::create() makes it */
	glGenTextures(1, &depth);
	glBindTexture(GL_TEXTURE_2D, depth);
	glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
	glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR);
	glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE);
	glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
	glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_COMPARE_MODE_ARB, GL_COMPARE_R_TO_TEXTURE_ARB);
	glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_COMPARE_FUNC_ARB, GL_LEQUAL);
	glTexParameteri(GL_TEXTURE_2D, GL_DEPTH_TEXTURE_MODE_ARB, GL_INTENSITY);
	glTexImage2D(GL_TEXTURE_2D, 0, GL_DEPTH_COMPONENT, W, H, 0, GL_DEPTH_COMPONENT, GL_UNSIGNED_INT, NULL);
	glGenFramebuffersEXT(1, &fbo);
	glBindFramebufferEXT(GL_FRAMEBUFFER_EXT, fbo);
	glReadBuffer(GL_NONE);
	glDrawBuffer(GL_NONE);
	glFramebufferTexture2DEXT(GL_FRAMEBUFFER_EXT, GL_DEPTH_ATTACHMENT_EXT, GL_TEXTURE_2D, depth, 0);
	if (glCheckFramebufferStatusEXT(GL_FRAMEBUFFER_EXT) != GL_FRAMEBUFFER_COMPLETE_EXT) {
		printf("FAIL: shadow framebuffer incomplete\n");
		return 1;
	}

	/* depth 0.5 on the left half, 1.0 (the clear value) on the right */
	glViewport(0, 0, W, H);
	glClearDepth(1.0);
	glClear(GL_DEPTH_BUFFER_BIT);
	glEnable(GL_DEPTH_TEST);
	glDepthFunc(GL_LESS);
	glColorMask(0, 0, 0, 0);
	glDisable(GL_TEXTURE_2D);
	quad(-1, 0, 0.0f);
	glColorMask(1, 1, 1, 1);
	glBindFramebufferEXT(GL_FRAMEBUFFER_EXT, 0);

	prog = glCreateProgram();
	glAttachShader(prog, compile(GL_VERTEX_SHADER, vs));
	glAttachShader(prog, compile(GL_FRAGMENT_SHADER, fs));
	glLinkProgram(prog);

	/* LEQUAL: lit (1.0) where ref <= stored depth */
	sample(prog, depth, 0.3f, l, r);
	sample(prog, depth, 0.7f, l2, r2);
	printf("ref 0.3: left %d/%d right %d/%d (want 255/255 255/255)\n", l[0], l[1], r[0], r[1]);
	printf("ref 0.7: left %d/%d right %d/%d (want 0/0 255/255)\n", l2[0], l2[1], r2[0], r2[1]);
	if (l[0] < 250 || l[1] < 250 || r[0] < 250 || r[1] < 250) fails++;
	if (l2[0] > 5 || l2[1] > 5 || r2[0] < 250 || r2[1] < 250) fails++;

	/* the fixed function pipeline afterwards: unit 2 must not leak in */
	{
		unsigned char px[4];
		glActiveTexture(GL_TEXTURE2);
		glDisable(GL_TEXTURE_2D);
		glActiveTexture(GL_TEXTURE0);
		glClearColor(0, 0, 0, 1);
		glClear(GL_COLOR_BUFFER_BIT);
		glColor4f(0.2f, 0.6f, 1.0f, 1.0f);
		quad(-1, 1, 0);
		glReadPixels(W / 2, H / 2, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE, px);
		printf("fixed function colour %d %d %d (want 51 153 255)\n", px[0], px[1], px[2]);
		if (abs(px[0] - 51) > 2 || abs(px[1] - 153) > 2 || abs(px[2] - 255) > 2) fails++;
	}
	printf("%s\n", fails ? "FAIL" : "PASS");
	return fails ? 1 : 0;
}
