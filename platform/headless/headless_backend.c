/*
 * Headless test backend for the Scorched3D mobile port.
 *
 * Runs the exact same game, SDL driver, gl4es and touch layer as the Android
 * build, but renders into a Mesa EGL pbuffer (GLES2 through llvmpipe) and
 * replays a scripted sequence of touch/key events.  Screenshots are written
 * as PNG files, so phone UI layouts can be checked without a phone.
 *
 * Environment:
 *   S3D_TEST_SIZE    render size, e.g. 1600x720 (default)
 *   S3D_TEST_SCRIPT  event script (see below)
 *   S3D_TEST_OUT     directory for screenshots (default .)
 *   S3D_TEST_DATA    directory that contains data/ (default .)
 *   S3D_TEST_HOME    HOME for settings (default ./test-home)
 *   S3D_TEST_MAX_FRAMES  stop after this many frames (default 20000)
 *   S3D_TEST_INSETS  display cutout safe insets "left,top,right,bottom" in
 *                    pixels, for the shape the test starts in (they turn
 *                    with "resize" when it swaps width and height)
 *   S3D_TEST_CORNERS rounded corner radii "tl,tr,br,bl" in pixels (default:
 *                    unknown, -1)
 *
 * Script lines:  <frame> <command> [args]   ('#' starts a comment)
 *   tap x y | down id x y | move id x y | up id x y
 *   drag id x0 y0 x1 y1 nframes | pinch cx cy d0 d1 nframes
 *   drag2 xa ya xb yb dx dy nframes   (two fingers moving together)
 *   key <sdlkey-number> | text <string> | shot <name> | quit | log <msg>
 *   option <Name> <value>  (a display option of the game, set at once)
 *   resize W H (the phone turned: a new surface of that size)
 * A frame of "+N" is relative to the previous line.
 */
#define _GNU_SOURCE
#include "s3d_platform.h"
#include <EGL/egl.h>
#include <GL/gl.h>
#include <gl4esinit.h>
#include <png.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <sys/stat.h>
#include <limits.h>

extern int s3d_game_main(int argc, char *argv[]);

static int win_w = 1600, win_h = 720;
static EGLDisplay dpy = EGL_NO_DISPLAY;
static EGLSurface surf = EGL_NO_SURFACE;
static EGLContext ctx = EGL_NO_CONTEXT;
static EGLConfig surf_cfg;
static int orientation_setting = 0;
static int insets[4]; /* left, top, right, bottom */
static int corners[4] = { -1, -1, -1, -1 }; /* rounded corners: tl, tr, br, bl */
static unsigned long frame = 0, max_frames = 20000;
static const char *out_dir = ".";
static struct timespec t0;

/* ---- scripted events ---- */
typedef struct { unsigned long frame; s3dp_event ev; char shot[128]; int quit; char log[256]; int resize_w, resize_h;
	char option[128];
	int pause; /* the app goes to the background (the game's pause hook) */
	/* a named place on the screen (see the game's TestAnchors) */
	char anchor[96]; int anchor_mode, anchor_waited; float anchor_dx, anchor_dy; int anchor_n;
	/* (waitr: two places tried again and again while the wait goes on) */
	char rep1[96], rep2[96]; int rep_period;
	/* (seeka: a drag from this place, again and again while the wait goes on;
	 * its finger rests this long before it lifts, so that the list stays
	 * where it was put and does not glide on) */
	char seek[96]; int rest_ms; } sched_t;
enum { ANCHOR_TAP = 1, ANCHOR_WAIT, ANCHOR_TRY, ANCHOR_DRAG, ANCHOR_GONE };
extern void s3d_test_anchors_enable(void);
extern void s3d_test_anchors_frame(void);
extern int s3d_test_anchor(const char *name, float *nx, float *ny);
static int anchor_failures = 0;
static void (*pause_hook)(void);
static unsigned long anchor_timeout = 3000; /* frames */
/* (the game's: sets one of its display options, "Name value") */
extern int s3d_test_set_display_option(const char *name_and_value);
static sched_t *sched = NULL;
static int nsched = 0, capsched = 0, next_sched = 0;

static sched_t *add_sched(unsigned long f)
{
	sched_t *s;
	if (nsched == capsched) {
		capsched = capsched ? capsched * 2 : 256;
		sched = (sched_t *) realloc(sched, sizeof(sched_t) * capsched);
	}
	s = &sched[nsched++];
	memset(s, 0, sizeof(*s));
	s->frame = f;
	return s;
}

static void add_touch(unsigned long f, int action, int id, float x, float y)
{
	sched_t *s = add_sched(f);
	s->ev.type = S3DP_EV_TOUCH;
	s->ev.action = action;
	s->ev.id = id;
	s->ev.x = x;
	s->ev.y = y;
}

static int cmp_sched(const void *a, const void *b)
{
	const sched_t *x = (const sched_t *) a, *y = (const sched_t *) b;
	if (x->frame != y->frame) return x->frame < y->frame ? -1 : 1;
	return x < y ? -1 : 1;
}

static void load_script(const char *path)
{
	char line[512];
	unsigned long last = 0;
	FILE *f = fopen(path, "r");
	if (!f) { fprintf(stderr, "[headless] cannot open script %s\n", path); return; }
	while (fgets(line, sizeof(line), f)) {
		char cmd[32] = {0}, rest[400] = {0}, fstr[32] = {0};
		unsigned long fr;
		char *hash = strchr(line, '#');
		if (hash) *hash = 0;
		if (sscanf(line, "%31s %31s %399[^\n]", fstr, cmd, rest) < 2) continue;
		fr = fstr[0] == '+' ? last + strtoul(fstr + 1, NULL, 10) : strtoul(fstr, NULL, 10);
		last = fr;
		if (!strcmp(cmd, "tap")) {
			float x, y;
			sscanf(rest, "%f %f", &x, &y);
			add_touch(fr, S3DP_TOUCH_DOWN, 9, x, y);
			add_touch(fr + 2, S3DP_TOUCH_UP, 9, x, y);
		} else if (!strcmp(cmd, "down") || !strcmp(cmd, "move") || !strcmp(cmd, "up")) {
			int id; float x, y;
			sscanf(rest, "%d %f %f", &id, &x, &y);
			add_touch(fr, cmd[0] == 'd' ? S3DP_TOUCH_DOWN : cmd[0] == 'm' ? S3DP_TOUCH_MOVE : S3DP_TOUCH_UP, id, x, y);
		} else if (!strcmp(cmd, "drag")) {
			int id, n, i; float x0, y0, x1, y1;
			sscanf(rest, "%d %f %f %f %f %d", &id, &x0, &y0, &x1, &y1, &n);
			if (n < 1) n = 1;
			add_touch(fr, S3DP_TOUCH_DOWN, id, x0, y0);
			for (i = 1; i <= n; i++)
				add_touch(fr + i, S3DP_TOUCH_MOVE, id, x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n);
			add_touch(fr + n + 1, S3DP_TOUCH_UP, id, x1, y1);
		} else if (!strcmp(cmd, "drag2")) {
			/* two fingers moving together: drag2 xa ya xb yb dx dy nframes */
			float xa, ya, xb, yb, dx, dy; int n, i;
			sscanf(rest, "%f %f %f %f %f %f %d", &xa, &ya, &xb, &yb, &dx, &dy, &n);
			if (n < 1) n = 1;
			add_touch(fr, S3DP_TOUCH_DOWN, 1, xa, ya);
			add_touch(fr, S3DP_TOUCH_DOWN, 2, xb, yb);
			for (i = 1; i <= n; i++) {
				add_touch(fr + i, S3DP_TOUCH_MOVE, 1, xa + dx * i / n, ya + dy * i / n);
				add_touch(fr + i, S3DP_TOUCH_MOVE, 2, xb + dx * i / n, yb + dy * i / n);
			}
			add_touch(fr + n + 1, S3DP_TOUCH_UP, 1, xa + dx, ya + dy);
			add_touch(fr + n + 1, S3DP_TOUCH_UP, 2, xb + dx, yb + dy);
		} else if (!strcmp(cmd, "pinch")) {
			float cx, cy, d0, d1; int n, i;
			sscanf(rest, "%f %f %f %f %d", &cx, &cy, &d0, &d1, &n);
			if (n < 1) n = 1;
			add_touch(fr, S3DP_TOUCH_DOWN, 1, cx - d0 / 2, cy);
			add_touch(fr, S3DP_TOUCH_DOWN, 2, cx + d0 / 2, cy);
			for (i = 1; i <= n; i++) {
				float d = d0 + (d1 - d0) * i / n;
				add_touch(fr + i, S3DP_TOUCH_MOVE, 1, cx - d / 2, cy);
				add_touch(fr + i, S3DP_TOUCH_MOVE, 2, cx + d / 2, cy);
			}
			add_touch(fr + n + 1, S3DP_TOUCH_UP, 1, cx - d1 / 2, cy);
			add_touch(fr + n + 1, S3DP_TOUCH_UP, 2, cx + d1 / 2, cy);
		} else if (!strcmp(cmd, "key")) {
			int sym = atoi(rest);
			sched_t *s = add_sched(fr);
			s->ev.type = S3DP_EV_KEY; s->ev.action = 1; s->ev.sym = sym;
			s->ev.unicode = (sym >= 32 && sym < 127) ? sym : 0;
			s = add_sched(fr + 2);
			s->ev.type = S3DP_EV_KEY; s->ev.action = 0; s->ev.sym = sym;
		} else if (!strcmp(cmd, "text")) {
			size_t i;
			for (i = 0; rest[i]; i++) {
				sched_t *s = add_sched(fr + i * 2);
				int c = (unsigned char) rest[i];
				s->ev.type = S3DP_EV_KEY; s->ev.action = 1;
				s->ev.sym = (c >= 'A' && c <= 'Z') ? c + 32 : c; s->ev.unicode = c;
				s = add_sched(fr + i * 2 + 1);
				s->ev.type = S3DP_EV_KEY; s->ev.action = 0;
				s->ev.sym = (c >= 'A' && c <= 'Z') ? c + 32 : c;
			}
		} else if (!strcmp(cmd, "shot")) {
			sched_t *s = add_sched(fr);
			snprintf(s->shot, sizeof(s->shot), "%s", rest);
		} else if (!strcmp(cmd, "pause")) {
			add_sched(fr)->pause = 1;
		} else if (!strcmp(cmd, "quit")) {
			add_sched(fr)->quit = 1;
		} else if (!strcmp(cmd, "log")) {
			snprintf(add_sched(fr)->log, 256, "%s", rest);
		} else if (!strcmp(cmd, "option")) {
			/* option Name value: one of the game's display options, at once
			 * (e.g. "option NoGLDrawElements on") */
			snprintf(add_sched(fr)->option, 128, "%s", rest);
		} else if (!strcmp(cmd, "resize")) {
			/* resize W H: the phone turned (a new pbuffer of that size) */
			sched_t *s = add_sched(fr);
			sscanf(rest, "%d %d", &s->resize_w, &s->resize_h);
		} else if (!strcmp(cmd, "tapa") || !strcmp(cmd, "waita") || !strcmp(cmd, "trya") ||
			!strcmp(cmd, "gonea")) {
			/* tapa <name>: waits until something called <name> is on the
			 * screen and taps it (everything after it in the script waits
			 * too); waita <name>: only waits; trya <name>: taps it if it is
			 * there, goes on if not; gonea <name>: waits until it is gone */
			sched_t *s = add_sched(fr);
			size_t n;
			snprintf(s->anchor, sizeof(s->anchor), "%s", rest);
			n = strlen(s->anchor);
			while (n > 0 && (s->anchor[n - 1] == ' ' || s->anchor[n - 1] == '\t' || s->anchor[n - 1] == '\r'))
				s->anchor[--n] = 0;
			s->anchor_mode = !strcmp(cmd, "tapa") ? ANCHOR_TAP : !strcmp(cmd, "waita") ? ANCHOR_WAIT :
				!strcmp(cmd, "trya") ? ANCHOR_TRY : ANCHOR_GONE;
		} else if (!strcmp(cmd, "waitr")) {
			/* waitr <period> <name> | <first> | <second>: waits for <name>
			 * as waita does, and while it is not there taps <first> and
			 * then <second> (each only if it is on the screen) every
			 * <period> frames.  For two instances that have to meet: one
			 * says something again and again until the other, which may
			 * get there earlier or later, has heard it and moved on. */
			sched_t *s = add_sched(fr);
			char *bar1 = strchr(rest, '|'), *bar2 = bar1 ? strchr(bar1 + 1, '|') : NULL;
			char *name = rest;
			size_t n;
			s->rep_period = (int) strtol(rest, &name, 10);
			if (s->rep_period < 30) s->rep_period = 30;
			if (bar1) *bar1 = 0;
			if (bar2) *bar2 = 0;
			while (*name == ' ' || *name == '\t') name++;
			snprintf(s->anchor, sizeof(s->anchor), "%s", name);
			if (bar1) { char *t = bar1 + 1; while (*t == ' ' || *t == '\t') t++; snprintf(s->rep1, sizeof(s->rep1), "%s", t); }
			if (bar2) { char *t = bar2 + 1; while (*t == ' ' || *t == '\t') t++; snprintf(s->rep2, sizeof(s->rep2), "%s", t); }
			n = strlen(s->anchor);
			while (n > 0 && (s->anchor[n - 1] == ' ' || s->anchor[n - 1] == '\t' || s->anchor[n - 1] == '\r')) s->anchor[--n] = 0;
			n = strlen(s->rep1);
			while (n > 0 && (s->rep1[n - 1] == ' ' || s->rep1[n - 1] == '\t' || s->rep1[n - 1] == '\r')) s->rep1[--n] = 0;
			n = strlen(s->rep2);
			while (n > 0 && (s->rep2[n - 1] == ' ' || s->rep2[n - 1] == '\t' || s->rep2[n - 1] == '\r')) s->rep2[--n] = 0;
			s->anchor_mode = ANCHOR_WAIT;
		} else if (!strcmp(cmd, "seeka")) {
			/* seeka <dx> <dy> <frames> <place> | <name>: waits for <name> as
			 * waita does, and while it is not there a finger goes down on
			 * <place> and moves by that many pixels, every thirty frames -
			 * a list is rolled on until what is looked for comes into
			 * view, wherever in the list it is. */
			sched_t *s = add_sched(fr);
			char *bar = strchr(rest, '|');
			size_t n;
			if (bar) {
				char *t = bar + 1;
				*bar = 0;
				while (*t == ' ' || *t == '\t') t++;
				snprintf(s->anchor, sizeof(s->anchor), "%s", t);
			}
			sscanf(rest, "%f %f %d %95[^\n]", &s->anchor_dx, &s->anchor_dy, &s->anchor_n, s->seek);
			n = strlen(s->anchor);
			while (n > 0 && (s->anchor[n - 1] == ' ' || s->anchor[n - 1] == '\t' || s->anchor[n - 1] == '\r')) s->anchor[--n] = 0;
			n = strlen(s->seek);
			while (n > 0 && (s->seek[n - 1] == ' ' || s->seek[n - 1] == '\t' || s->seek[n - 1] == '\r')) s->seek[--n] = 0;
			if (s->anchor_n < 1) s->anchor_n = 1;
			s->anchor_mode = ANCHOR_WAIT;
		} else if (!strcmp(cmd, "draga")) {
			/* draga <dx> <dy> <frames> <name>: a finger goes down on <name>
			 * and moves by that many pixels */
			sched_t *s = add_sched(fr);
			size_t n;
			sscanf(rest, "%f %f %d %95[^\n]", &s->anchor_dx, &s->anchor_dy, &s->anchor_n, s->anchor);
			n = strlen(s->anchor);
			while (n > 0 && (s->anchor[n - 1] == ' ' || s->anchor[n - 1] == '\t' || s->anchor[n - 1] == '\r'))
				s->anchor[--n] = 0;
			if (s->anchor_n < 1) s->anchor_n = 1;
			s->anchor_mode = ANCHOR_DRAG;
		}
	}
	fclose(f);
	qsort(sched, nsched, sizeof(sched_t), cmp_sched);
	fprintf(stderr, "[headless] %d scripted events\n", nsched);
}

/* ---- backend API ---- */

unsigned int s3dp_ticks(void)
{
	struct timespec t;
	clock_gettime(CLOCK_MONOTONIC, &t);
	return (unsigned int) ((t.tv_sec - t0.tv_sec) * 1000 + (t.tv_nsec - t0.tv_nsec) / 1000000);
}

int s3dp_startup(void)
{
	const char *size = getenv("S3D_TEST_SIZE");
	const char *data = getenv("S3D_TEST_DATA");
	const char *home = getenv("S3D_TEST_HOME");
	const char *mf = getenv("S3D_TEST_MAX_FRAMES");
	const char *script = getenv("S3D_TEST_SCRIPT");
	clock_gettime(CLOCK_MONOTONIC, &t0);
	if (size) sscanf(size, "%dx%d", &win_w, &win_h);
	if (getenv("S3D_TEST_INSETS"))
		sscanf(getenv("S3D_TEST_INSETS"), "%d,%d,%d,%d", &insets[0], &insets[1], &insets[2], &insets[3]);
	if (getenv("S3D_TEST_CORNERS"))
		sscanf(getenv("S3D_TEST_CORNERS"), "%d,%d,%d,%d", &corners[0], &corners[1], &corners[2], &corners[3]);
	if (getenv("S3D_TEST_OUT")) out_dir = getenv("S3D_TEST_OUT");
	if (mf) max_frames = strtoul(mf, NULL, 10);
	if (!home) home = "test-home";
	mkdir(home, 0755);
	{
		char abs[PATH_MAX];
		if (realpath(home, abs)) setenv("HOME", abs, 1);
	}
	if (data && chdir(data) != 0) { perror("chdir data"); return -1; }
	if (getenv("S3D_TEST_ANCHOR_WAIT")) anchor_timeout = strtoul(getenv("S3D_TEST_ANCHOR_WAIT"), NULL, 10);
	s3d_test_anchors_enable();
	if (script) load_script(script);
	setvbuf(stdout, NULL, _IOLBF, 0);
	return 0;
}

void s3dp_get_window_size(int *w, int *h) { *w = win_w; *h = win_h; }

void s3dp_set_orientation(int orientation)
{
	orientation_setting = orientation;
	fprintf(stderr, "[headless] orientation %d\n", orientation);
}
int s3dp_get_orientation(void) { return orientation_setting; }

void s3dp_get_safe_insets(int *left, int *top, int *right, int *bottom)
{
	*left = insets[0]; *top = insets[1]; *right = insets[2]; *bottom = insets[3];
}

void s3dp_get_corner_radii(int radii[4])
{
	int i;
	for (i = 0; i < 4; i++) radii[i] = corners[i];
}

/* Playing with phones nearby: a Linux box has neither Bluetooth nor Wi-Fi
 * Direct here (the Android code is tested on the mocked Android); network
 * play over the LAN / loopback works as on a phone. */
int s3dp_net_permission(int kind, int ask) { (void) kind; (void) ask; return 1; }
void s3dp_net_open_app_settings(void) {}
void s3dp_net_multicast_lock(int on) { (void) on; }
int s3dp_bt_state(void) { return -1; }
void s3dp_bt_request_enable(void) {}
void s3dp_bt_request_discoverable(int seconds) { (void) seconds; }
void s3dp_bt_open_settings(void) {}
int s3dp_bt_devices(s3dp_bt_device *out, int max) { (void) out; (void) max; return 0; }
int s3dp_bt_search(int on) { (void) on; return 0; }
int s3dp_bt_host_start(int port) { (void) port; return 0; }
void s3dp_bt_host_stop(void) {}
int s3dp_bt_host_count(void) { return 0; }
int s3dp_bt_join_start(const char *address) { (void) address; return 0; }
int s3dp_bt_join_state(int *port) { if (port) *port = 0; return -1; }
void s3dp_bt_join_stop(void) {}
void s3dp_bt_boost(int on) { (void) on; }
int s3dp_bt_link(void) { return 0; }
int s3dp_p2p_state(void) { return -1; }
int s3dp_p2p_host_start(void) { return 0; }
int s3dp_p2p_host_state(void) { return 0; }
void s3dp_p2p_stop(void) {}
int s3dp_p2p_search(int on) { (void) on; return 0; }
int s3dp_p2p_peers(s3dp_p2p_peer *out, int max) { (void) out; (void) max; return 0; }
int s3dp_p2p_connect(const char *address) { (void) address; return 0; }
int s3dp_p2p_group(char owner_ip[48], int *is_owner) { if (owner_ip) owner_ip[0] = 0; if (is_owner) *is_owner = 0; return 0; }

/* the scripted "resize": a new pbuffer, as a rotated phone gets a new surface */
static void resize_surface(int w, int h)
{
	EGLint pb_attr[] = { EGL_WIDTH, w, EGL_HEIGHT, h, EGL_NONE };
	EGLSurface ns = eglCreatePbufferSurface(dpy, surf_cfg, pb_attr);
	if (ns == EGL_NO_SURFACE || !eglMakeCurrent(dpy, ns, ns, ctx)) {
		fprintf(stderr, "[headless] resize to %dx%d failed 0x%x\n", w, h, eglGetError());
		return;
	}
	eglDestroySurface(dpy, surf);
	surf = ns;
	if ((w > h) != (win_w > win_h)) {
		/* turned a quarter (counter-clockwise from portrait): the cutout
		 * at the top is at the left now */
		int l = insets[0], t = insets[1], r = insets[2], b = insets[3];
		if (w > h) { insets[0] = t; insets[1] = r; insets[2] = b; insets[3] = l; }
		else { insets[0] = b; insets[1] = l; insets[2] = t; insets[3] = r; }
		/* the corners turn the same way (tl, tr, br, bl) */
		{
			int c0 = corners[0], c1 = corners[1], c2 = corners[2], c3 = corners[3];
			if (w > h) { corners[0] = c1; corners[1] = c2; corners[2] = c3; corners[3] = c0; }
			else { corners[0] = c3; corners[1] = c0; corners[2] = c1; corners[3] = c2; }
		}
	}
	win_w = w;
	win_h = h;
	fprintf(stderr, "[headless] resized to %dx%d (cutout insets %d %d %d %d)\n", w, h,
		insets[0], insets[1], insets[2], insets[3]);
}

void s3dp_get_display_info(int *pw, int *ph, float *dpi)
{
	const char *d = getenv("S3D_TEST_DPI");
	*pw = win_w; *ph = win_h;
	*dpi = d ? (float) atof(d) : 400.0f; /* a typical phone */
}

int s3dp_gl_samples(void) { return 0; }
void s3dp_set_samples(int samples) { (void) samples; }

int s3dp_gl_create(int depth_bits, int samples)
{
	(void) samples; /* the pbuffer stays single sampled */
	EGLint n, major, minor;
	EGLConfig cfg;
	EGLint cfg_attr[] = {
		EGL_SURFACE_TYPE, EGL_PBUFFER_BIT, EGL_RENDERABLE_TYPE, EGL_OPENGL_ES2_BIT,
		EGL_RED_SIZE, 8, EGL_GREEN_SIZE, 8, EGL_BLUE_SIZE, 8, EGL_ALPHA_SIZE, 8,
		EGL_DEPTH_SIZE, depth_bits > 0 ? depth_bits : 24, EGL_STENCIL_SIZE, 8, EGL_NONE };
	EGLint pb_attr[] = { EGL_WIDTH, win_w, EGL_HEIGHT, win_h, EGL_NONE };
	EGLint ctx_attr[] = { EGL_CONTEXT_CLIENT_VERSION, 2, EGL_NONE };

	setenv("EGL_PLATFORM", "surfaceless", 0);
	setenv("LIBGL_ES", "2", 0);
	setenv("LIBGL_GL", "21", 0);
	setenv("LIBGL_NOBANNER", "0", 0);
	initialize_gl4es();

	dpy = eglGetDisplay(EGL_DEFAULT_DISPLAY);
	if (dpy == EGL_NO_DISPLAY || !eglInitialize(dpy, &major, &minor)) {
		fprintf(stderr, "[headless] eglInitialize failed 0x%x\n", eglGetError());
		return -1;
	}
	eglBindAPI(EGL_OPENGL_ES_API);
	if (!eglChooseConfig(dpy, cfg_attr, &cfg, 1, &n) || n < 1) {
		fprintf(stderr, "[headless] no EGL config\n");
		return -1;
	}
	surf_cfg = cfg;
	surf = eglCreatePbufferSurface(dpy, cfg, pb_attr);
	ctx = eglCreateContext(dpy, cfg, EGL_NO_CONTEXT, ctx_attr);
	if (surf == EGL_NO_SURFACE || ctx == EGL_NO_CONTEXT || !eglMakeCurrent(dpy, surf, surf, ctx)) {
		fprintf(stderr, "[headless] EGL surface/context failed 0x%x\n", eglGetError());
		return -1;
	}
	fprintf(stderr, "[headless] EGL %d.%d, GLES renderer %s, %dx%d\n", major, minor,
		(const char *) glGetString(GL_RENDERER), win_w, win_h);
	return 0;
}

static void write_png(const char *name)
{
	char path[1024];
	int y;
	FILE *f;
	png_structp png;
	png_infop info;
	unsigned char *px = (unsigned char *) malloc((size_t) win_w * win_h * 4);
	glReadPixels(0, 0, win_w, win_h, GL_RGBA, GL_UNSIGNED_BYTE, px);
	snprintf(path, sizeof(path), "%s/%s.png", out_dir, name);
	f = fopen(path, "wb");
	if (!f) { free(px); return; }
	png = png_create_write_struct(PNG_LIBPNG_VER_STRING, NULL, NULL, NULL);
	info = png_create_info_struct(png);
	png_init_io(png, f);
	png_set_IHDR(png, info, win_w, win_h, 8, PNG_COLOR_TYPE_RGBA, PNG_INTERLACE_NONE,
		PNG_COMPRESSION_TYPE_DEFAULT, PNG_FILTER_TYPE_DEFAULT);
	png_write_info(png, info);
	for (y = win_h - 1; y >= 0; y--) {
		unsigned char *row = px + (size_t) y * win_w * 4;
		int x;
		for (x = 0; x < win_w; x++) row[x * 4 + 3] = 255;
		png_write_row(png, row);
	}
	png_write_end(png, NULL);
	png_destroy_write_struct(&png, &info);
	fclose(f);
	free(px);
	fprintf(stderr, "[headless] frame %lu: screenshot %s\n", frame, path);
}

static int quit_requested = 0;

static int target_fps_setting = 60;
static unsigned int last_input = 0;

/* like the Android backend: frames at the requested rate on an emulated
 * 60 Hz display (the game's own frame limiter is off on mobile builds) */
static int64_t mono_ns(void)
{
	struct timespec t;
	clock_gettime(CLOCK_MONOTONIC, &t);
	return (int64_t) t.tv_sec * 1000000000LL + t.tv_nsec;
}

static void pace_frame(void)
{
	static int64_t next;
	int fps = target_fps_setting > 0 && target_fps_setting < 60 ? target_fps_setting : 60;
	int64_t period = 1000000000LL / fps, now = mono_ns();
	if (getenv("S3D_TEST_NO_PACING")) return;
	if (next == 0 || now > next + period / 2) next = now;
	else if (now < next) {
		struct timespec t;
		t.tv_sec = (time_t) (next / 1000000000LL);
		t.tv_nsec = (long) (next % 1000000000LL);
		clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, &t, NULL);
	}
	next += period;
}

/* S3D_TEST_CPU_FRAMES=<from>-<to>[,<from>-<to>...]: prints the CPU time the
 * game's thread used between two frames and the time that passed (to
 * compare two ways of drawing the same scene in one run) */
static void cpu_frames(void)
{
	static const char *spec;
	static unsigned long from, to;
	static int state; /* 0: not read, 1: waiting, 2: measuring, -1: off */
	static struct timespec cpu0, wall0;
	struct timespec cpu, wall;
	if (state == 0) {
		spec = getenv("S3D_TEST_CPU_FRAMES");
		state = -1;
	}
	if (state == -1 && spec && sscanf(spec, "%lu-%lu", &from, &to) == 2 && to > from) {
		spec = strchr(spec, ',');
		if (spec) spec++;
		state = 1;
	}
	if (state == 1 && frame >= from) {
		clock_gettime(CLOCK_THREAD_CPUTIME_ID, &cpu0);
		clock_gettime(CLOCK_MONOTONIC, &wall0);
		from = frame;
		state = 2;
	} else if (state == 2 && frame >= to) {
		double c, w;
		clock_gettime(CLOCK_THREAD_CPUTIME_ID, &cpu);
		clock_gettime(CLOCK_MONOTONIC, &wall);
		c = (double) (cpu.tv_sec - cpu0.tv_sec) * 1e3 + (double) (cpu.tv_nsec - cpu0.tv_nsec) / 1e6;
		w = (double) (wall.tv_sec - wall0.tv_sec) * 1e3 + (double) (wall.tv_nsec - wall0.tv_nsec) / 1e6;
		fprintf(stderr, "[headless] frames %lu-%lu: game thread %.2f ms CPU a frame, %.2f ms a frame passed\n",
			from, frame, c / (double) (frame - from), w / (double) (frame - from));
		state = -1;
	}
}

/* S3D_TEST_LOAD=1: every second, what the game did in it - the frames it
 * drew, the rate it asked for, the CPU time of its own thread and of the
 * whole process (here the rest is mostly Mesa drawing in software: a
 * measure of what a GPU would be given to do).  The seconds are those of
 * CLOCK_MONOTONIC, as tests/tools/glcount.c counts them. */
static void load_second(void)
{
	static int on = -1;
	static long last_sec;
	static unsigned long last_frame;
	static double last_thread, last_process;
	struct timespec t, c;
	double thread, process;
	if (on < 0) on = getenv("S3D_TEST_LOAD") ? 1 : 0;
	if (!on) return;
	clock_gettime(CLOCK_MONOTONIC_COARSE, &t);
	if (t.tv_sec == last_sec) return;
	clock_gettime(CLOCK_THREAD_CPUTIME_ID, &c);
	thread = (double) c.tv_sec * 1e3 + (double) c.tv_nsec / 1e6;
	clock_gettime(CLOCK_PROCESS_CPUTIME_ID, &c);
	process = (double) c.tv_sec * 1e3 + (double) c.tv_nsec / 1e6;
	if (last_sec)
		fprintf(stderr, "[load] sec %ld (x%ld): frames %lu (to %lu), asked %d fps, game thread %.0f ms CPU, process %.0f ms CPU\n",
			last_sec, (long) (t.tv_sec - last_sec), frame - last_frame, frame, target_fps_setting,
			thread - last_thread, process - last_process);
	last_sec = t.tv_sec;
	last_frame = frame;
	last_thread = thread;
	last_process = process;
}

void s3dp_gl_swap(void)
{
	/* screenshots scheduled for this frame are taken before the swap */
	int i;
	for (i = 0; i < nsched && sched[i].frame <= frame; i++) {
		if (sched[i].shot[0]) { write_png(sched[i].shot); sched[i].shot[0] = 0; }
		if (sched[i].log[0]) { fprintf(stderr, "[headless] frame %lu: %s\n", frame, sched[i].log); sched[i].log[0] = 0; }
	}
	eglSwapBuffers(dpy, surf);
	s3d_test_anchors_frame();
	pace_frame();
	frame++;
	cpu_frames();
	load_second();
	if (frame >= max_frames) quit_requested = 1;
	if (frame % 500 == 0) fprintf(stderr, "[headless] frame %lu (%u ms)\n", frame, s3dp_ticks());
}

void s3dp_gl_destroy(void)
{
	if (dpy != EGL_NO_DISPLAY) {
		eglMakeCurrent(dpy, EGL_NO_SURFACE, EGL_NO_SURFACE, EGL_NO_CONTEXT);
		if (ctx != EGL_NO_CONTEXT) eglDestroyContext(dpy, ctx);
		if (surf != EGL_NO_SURFACE) eglDestroySurface(dpy, surf);
	}
	ctx = EGL_NO_CONTEXT;
	surf = EGL_NO_SURFACE;
}


int s3dp_poll_event(s3dp_event *ev)
{
	static int quit_sent = 0;
	while (next_sched < nsched && sched[next_sched].frame <= frame) {
		sched_t *s = &sched[next_sched];
		if (s->anchor[0]) {
			float nx = 0, ny = 0, x, y;
			int found = s3d_test_anchor(s->anchor, &nx, &ny), i;
			if (s->anchor_mode == ANCHOR_GONE) found = !found;
			if (!found && s->anchor_mode == ANCHOR_TRY) {
				fprintf(stderr, "[headless] frame %lu: no '%s' (fine)\n", frame, s->anchor);
				next_sched++;
				continue;
			}
			if (!found) {
				if ((unsigned long) ++s->anchor_waited > anchor_timeout) {
					fprintf(stderr, "[headless] ERROR: frame %lu: '%s' %s\n", frame, s->anchor,
						s->anchor_mode == ANCHOR_GONE ? "did not go away" : "did not appear");
					anchor_failures++;
					next_sched++;
					continue;
				}
				if (s->rep_period > 0 && s->rep1[0] && (s->anchor_waited - 1) % s->rep_period == 0) {
					/* (waitr) the two places are tried now, ahead of the
					 * wait: this entry and what follows it stand back */
					int at = next_sched, k;
					char first[96], second[96];
					snprintf(first, sizeof(first), "%s", s->rep1);
					snprintf(second, sizeof(second), "%s", s->rep2);
					while (nsched + 2 > capsched) {
						capsched = capsched ? capsched * 2 : 256;
						sched = (sched_t *) realloc(sched, sizeof(sched_t) * capsched);
					}
					k = second[0] ? 2 : 1;
					memmove(&sched[at + k], &sched[at], sizeof(sched_t) * (size_t) (nsched - at));
					nsched += k;
					memset(&sched[at], 0, sizeof(sched_t));
					sched[at].frame = frame;
					snprintf(sched[at].anchor, sizeof(sched[at].anchor), "%s", first);
					sched[at].anchor_mode = ANCHOR_TRY;
					if (k == 2) {
						memset(&sched[at + 1], 0, sizeof(sched_t));
						sched[at + 1].frame = frame + 15;
						snprintf(sched[at + 1].anchor, sizeof(sched[at + 1].anchor), "%s", second);
						sched[at + 1].anchor_mode = ANCHOR_TRY;
					}
					for (i = at + k; i < nsched; i++) sched[i].frame += 25;
					continue;
				}
				if (s->seek[0] && (s->anchor_waited - 1) % 30 == 0) {
					/* (seeka) a drag now, ahead of the wait: this entry and
					 * what follows it stand back until it is done */
					int at = next_sched, n = s->anchor_n;
					float dx = s->anchor_dx, dy = s->anchor_dy;
					char place[96];
					snprintf(place, sizeof(place), "%s", s->seek);
					while (nsched + 1 > capsched) {
						capsched = capsched ? capsched * 2 : 256;
						sched = (sched_t *) realloc(sched, sizeof(sched_t) * capsched);
					}
					memmove(&sched[at + 1], &sched[at], sizeof(sched_t) * (size_t) (nsched - at));
					nsched += 1;
					memset(&sched[at], 0, sizeof(sched_t));
					sched[at].frame = frame;
					snprintf(sched[at].anchor, sizeof(sched[at].anchor), "%s", place);
					sched[at].anchor_mode = ANCHOR_DRAG;
					sched[at].anchor_dx = dx;
					sched[at].anchor_dy = dy;
					sched[at].anchor_n = n;
					sched[at].rest_ms = 160;
					for (i = at + 1; i < nsched; i++) sched[i].frame += 12;
					continue;
				}
				/* everything waits with it */
				for (i = next_sched; i < nsched; i++) sched[i].frame++;
				break;
			}
			x = nx * (float) win_w;
			y = ny * (float) win_h;
			if (s->anchor_mode == ANCHOR_GONE)
				fprintf(stderr, "[headless] frame %lu: '%s' gone (waited %d)\n", frame, s->anchor, s->anchor_waited);
			else
				fprintf(stderr, "[headless] frame %lu: '%s' at %.0f,%.0f (waited %d)\n", frame, s->anchor, x, y, s->anchor_waited);
			if (s->anchor_mode == ANCHOR_WAIT || s->anchor_mode == ANCHOR_GONE) {
				next_sched++;
				continue;
			}
			memset(ev, 0, sizeof(*ev));
			ev->type = S3DP_EV_TOUCH;
			ev->action = S3DP_TOUCH_DOWN;
			ev->id = 9;
			ev->x = x;
			ev->y = y;
			ev->time_ms = s3dp_ticks();
			last_input = ev->time_ms;
			if (s->anchor_mode == ANCHOR_DRAG) {
				/* the moves and the release follow, a frame apart */
				int n = s->anchor_n, at = next_sched + 1, rest = s->rest_ms;
				float dx = s->anchor_dx, dy = s->anchor_dy;
				while (nsched + n + 1 > capsched) {
					capsched = capsched ? capsched * 2 : 256;
					sched = (sched_t *) realloc(sched, sizeof(sched_t) * capsched);
				}
				memmove(&sched[at + n + 1], &sched[at], sizeof(sched_t) * (size_t) (nsched - at));
				nsched += n + 1;
				for (i = 1; i <= n + 1; i++) {
					sched_t *m = &sched[at + i - 1];
					int k = i <= n ? i : n;
					memset(m, 0, sizeof(*m));
					m->frame = frame + (unsigned long) i;
					m->ev.type = S3DP_EV_TOUCH;
					m->ev.action = i <= n ? S3DP_TOUCH_MOVE : S3DP_TOUCH_UP;
					m->ev.id = 9;
					m->ev.x = x + dx * (float) k / (float) n;
					m->ev.y = y + dy * (float) k / (float) n;
					if (i > n) m->rest_ms = rest;
				}
				/* (what follows in the script keeps its distance) */
				for (i = at + n + 1; i < nsched; i++) sched[i].frame += (unsigned long) n + 1;
				next_sched++;
			} else {
				/* this entry becomes the release, two frames on */
				s->anchor[0] = 0;
				s->anchor_mode = 0;
				s->frame = frame + 2;
				s->ev.type = S3DP_EV_TOUCH;
				s->ev.action = S3DP_TOUCH_UP;
				s->ev.id = 9;
				s->ev.x = x;
				s->ev.y = y;
			}
			return 1;
		}
		if (s->rest_ms > 0 && s->ev.type != S3DP_EV_NONE && s3dp_ticks() - last_input < (unsigned int) s->rest_ms) {
			/* (the end of a seeka drag) the finger rests before it lifts */
			int k;
			for (k = next_sched; k < nsched; k++) sched[k].frame++;
			break;
		}
		next_sched++;
		if (s->quit) quit_requested = 1;
		if (s->pause) {
			fprintf(stderr, "[headless] frame %lu: pause\n", frame);
			if (pause_hook) pause_hook();
		}
		if (s->option[0]) fprintf(stderr, "[headless] option %s: %s\n", s->option,
			s3d_test_set_display_option(s->option) ? "set" : "NOT set");
		if (s->resize_w > 0 && s->resize_h > 0) {
			resize_surface(s->resize_w, s->resize_h);
			memset(ev, 0, sizeof(*ev));
			ev->type = S3DP_EV_RESIZE;
			ev->x = (float) win_w;
			ev->y = (float) win_h;
			ev->time_ms = s3dp_ticks();
			return 1;
		}
		if (s->ev.type != S3DP_EV_NONE) {
			*ev = s->ev;
			ev->time_ms = s3dp_ticks();
			last_input = ev->time_ms;
			return 1;
		}
	}
	if (quit_requested && !quit_sent) {
		quit_sent = 1;
		memset(ev, 0, sizeof(*ev));
		ev->type = S3DP_EV_QUIT;
		fprintf(stderr, "[headless] quit at frame %lu\n", frame);
		return 1;
	}
	if (quit_requested && frame > max_frames + 600) {
		fprintf(stderr, "[headless] game did not exit, forcing\n");
		exit(3);
	}
	return 0;
}

void s3dp_show_keyboard(int show) { fprintf(stderr, "[headless] keyboard %s\n", show ? "shown" : "hidden"); }
int s3dp_keyboard_dismissed(void) { return 0; }
void s3dp_open_url(const char *url) { fprintf(stderr, "[headless] open url %s\n", url); }
void s3dp_set_target_fps(int fps)
{
	if (fps != target_fps_setting) fprintf(stderr, "[headless] target fps %d\n", fps);
	target_fps_setting = fps;
}
float s3dp_get_display_refresh(void) { return 60.0f; }
unsigned int s3dp_last_input_ms(void) { return last_input; }
int s3dp_power_fps_cap(void) { return 0; }
void s3dp_keep_screen_on(int on) { fprintf(stderr, "[headless] keep screen on: %d\n", on); }

static int render_height_setting = 900;
int s3dp_get_render_height(void) { return render_height_setting; }
void s3dp_set_render_height(int height)
{
	render_height_setting = height;
	fprintf(stderr, "[headless] render height set to %d\n", height);
}
/* what happened last time: here a test names a file with a report
 * (S3D_TEST_CRASH_REPORT), and the state goes to the log when asked */
void s3dp_crash_note(const char *line) { (void) line; }
void s3dp_crash_state(const char *state)
{
	static char last[256];
	if (!state || !getenv("S3D_TEST_CRASH_STATE") || !strcmp(last, state)) return;
	snprintf(last, sizeof(last), "%s", state);
	fprintf(stderr, "[headless] state: %s\n", state);
}
static char *crash_report;
static int crash_report_read;
const char *s3dp_crash_last_report(void)
{
	const char *path = getenv("S3D_TEST_CRASH_REPORT");
	if (!crash_report_read && path) {
		FILE *f = fopen(path, "r");
		crash_report_read = 1;
		if (f) {
			size_t n;
			crash_report = (char *) malloc(40001);
			n = crash_report ? fread(crash_report, 1, 40000, f) : 0;
			if (crash_report) crash_report[n] = 0;
			fclose(f);
		}
	}
	return crash_report;
}
void s3dp_crash_dismiss(void)
{
	fprintf(stderr, "[headless] the report was put away\n");
	crash_report = NULL;
	crash_report_read = 1;
}
int s3dp_share_text(const char *title, const char *text)
{
	fprintf(stderr, "[headless] share \"%s\": %d characters\n", title ? title : "", text ? (int) strlen(text) : 0);
	return 1;
}
void s3dp_vibrate(int ms) {}
void s3dp_set_vibration(int on) {}
void s3dp_set_pause_hook(void (*hook)(void)) { pause_hook = hook; }
const char *s3dp_platform_name(void) { return "headless"; }

/* ------------------------------------------------------------------ */
/* A sampling profiler for finding where the CPU time goes:
 * S3D_TEST_PROFILE=<file> records the call stack of whatever runs every
 * millisecond of CPU time between the frames S3D_TEST_PROFILE_FROM and
 * S3D_TEST_PROFILE_TO (default: all), and writes the stacks (addresses,
 * one sample a line) and the memory map to the file when the game ends.
 * tests/tools/profile_report.py turns that into a table of functions. */
#include <execinfo.h>
#include <signal.h>
#include <sys/time.h>
#include <sys/syscall.h>

#define PROF_DEPTH 40
#define PROF_MAX 200000
static void **prof_samples;
static volatile int prof_count, prof_on;
static const char *prof_path;
static unsigned long prof_from, prof_to = ~0ul;

static void prof_signal(int sig)
{
	int n = prof_count;
	(void) sig;
	if (!prof_on || n >= PROF_MAX) return;
	if (frame < prof_from || frame > prof_to) return;
	prof_count = n + 1;
	{
		void **slot = prof_samples + (size_t) n * PROF_DEPTH;
		int got = backtrace(slot, PROF_DEPTH);
		if (got < PROF_DEPTH) slot[got] = NULL;
		slot[0] = (void *) (frame + 1); /* (in place of this handler: the frame it was taken in) */
	}
}

static void prof_write(void)
{
	FILE *f, *maps;
	char line[512];
	int i, j;
	if (!prof_on) return; /* (written already) */
	prof_on = 0;
	f = fopen(prof_path, "w");
	if (!f) return;
	maps = fopen("/proc/self/maps", "r");
	while (maps && fgets(line, sizeof(line), maps)) if (strstr(line, " r-xp ")) fprintf(f, "M %s", line);
	if (maps) fclose(maps);
	for (i = 0; i < prof_count; i++) {
		fputc('S', f);
		for (j = 0; j < PROF_DEPTH && prof_samples[(size_t) i * PROF_DEPTH + j]; j++)
			fprintf(f, " %p", prof_samples[(size_t) i * PROF_DEPTH + j]);
		fputc('\n', f);
	}
	fclose(f);
	fprintf(stderr, "[headless] profile: %d samples in %s\n", prof_count, prof_path);
}

static void prof_start(void)
{
	struct sigaction sa;
	struct itimerval timer;
	void *warm[4];
	prof_path = getenv("S3D_TEST_PROFILE");
	if (!prof_path) return;
	if (getenv("S3D_TEST_PROFILE_FROM")) prof_from = strtoul(getenv("S3D_TEST_PROFILE_FROM"), NULL, 10);
	if (getenv("S3D_TEST_PROFILE_TO")) prof_to = strtoul(getenv("S3D_TEST_PROFILE_TO"), NULL, 10);
	prof_samples = calloc((size_t) PROF_MAX * PROF_DEPTH, sizeof(void *));
	if (!prof_samples) return;
	backtrace(warm, 4); /* (loads the unwinder outside the signal handler) */
	memset(&sa, 0, sizeof(sa));
	sa.sa_handler = prof_signal;
	sa.sa_flags = SA_RESTART;
	sigaction(SIGPROF, &sa, NULL);
	/* the CPU time of this (the game's) thread only: a timer on the whole
	 * process mostly interrupts the renderer's and the sound's threads */
	{
		struct sigevent ev;
		struct itimerspec spec;
		timer_t id;
		memset(&ev, 0, sizeof(ev));
		ev.sigev_notify = SIGEV_THREAD_ID;
		ev.sigev_signo = SIGPROF;
		ev._sigev_un._tid = (pid_t) syscall(SYS_gettid);
		prof_on = 1;
		if (timer_create(CLOCK_THREAD_CPUTIME_ID, &ev, &id) == 0) {
			spec.it_interval.tv_sec = 0;
			spec.it_interval.tv_nsec = 1000000;
			spec.it_value = spec.it_interval;
			timer_settime(id, 0, &spec, NULL);
		} else {
			timer.it_interval.tv_sec = 0;
			timer.it_interval.tv_usec = 1000;
			timer.it_value = timer.it_interval;
			setitimer(ITIMER_PROF, &timer, NULL);
		}
	}
	atexit(prof_write);
}

/* the script's verdict, when the game ends by itself or by "quit" */
static void script_result(void)
{
	int left = 0, i;
	for (i = next_sched; i < nsched; i++)
		if (!sched[i].quit) left++;
	if (anchor_failures || left) {
		fprintf(stderr, "[headless] RESULT: FAILED (%d places not found, %d script lines not reached)\n",
			anchor_failures, left);
		fflush(stderr);
		_exit(4);
	}
	if (nsched) fprintf(stderr, "[headless] RESULT: OK (script done)\n");
}

int main(int argc, char *argv[])
{
	if (s3dp_startup() != 0) return 1;
	prof_start();
	atexit(script_result);
	return s3d_game_main(argc, argv);
}
