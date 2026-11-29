/*
 * A stand-in for the parts of Android that the NativeActivity backend uses,
 * so that platform/android/android_backend.c - unchanged - can be run and
 * tested on a Linux desktop:
 *
 *   ANativeActivity + lifecycle callbacks (driven by a script, from the main
 *   thread acting as the Android UI thread), ALooper, AInputQueue and motion
 *   and key events, ANativeWindow, AAssetManager (reading the real APK),
 *   AConfiguration, liblog and a JNI environment that records the calls.
 *   EGL window surfaces become Mesa surfaceless pbuffers.
 *
 * The mock also checks the rules a real device enforces: no rendering into a
 * window after onNativeWindowDestroyed() returned, input events finished,
 * the activity never touched after onDestroy(), ...
 *
 * Environment:
 *   S3D_TEST_APK     the APK whose assets/ are served by the AAssetManager
 *   S3D_TEST_HOME    internalDataPath (game data is extracted below it)
 *   S3D_TEST_SIZE    window size in pixels, default 2400x1080
 *   S3D_TEST_DPI     screen density, default 420
 *   S3D_TEST_SDK     API level reported to the backend, default 34
 *   S3D_TEST_SCRIPT  script file (see run_script())
 *   S3D_TEST_OUT     directory for screenshots
 *   S3D_TEST_REFRESH display refresh modes in Hz, e.g. "60,120" (default 60);
 *                    the display starts in the highest one
 *
 * Released under the GPL v2 or later, like Scorched3D.
 */
#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif
#include <android/asset_manager.h>
#include <android/configuration.h>
#include <android/input.h>
#include <android/keycodes.h>
#include <android/log.h>
#include <android/looper.h>
#include <android/native_activity.h>
#include <android/native_window.h>
#include <android/window.h>
#include <jni.h>

#include <EGL/egl.h>
#include <GL/gl.h>
#include <png.h>
#include <zlib.h>

#include <dlfcn.h>
#include <errno.h>
#include <math.h>
#include <fcntl.h>
#include <poll.h>
#include <pthread.h>
#include <signal.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <time.h>
#include <unistd.h>

static int failures;
static int log_fd = 2;  /* a dup of the original stderr: the backend redirects fd 2 into logcat */
#define MOCK_FAIL(...) do { dprintf(log_fd, "[mock] ERROR: " __VA_ARGS__); dprintf(log_fd, "\n"); failures++; } while (0)
#define MOCK_LOG(...) do { dprintf(log_fd, "[mock] " __VA_ARGS__); dprintf(log_fd, "\n"); } while (0)

static pthread_t ui_thread;
static int on_ui_thread(void) { return pthread_equal(pthread_self(), ui_thread); }

/* ------------------------------------------------------------------ */
/* liblog                                                               */

int __android_log_write(int prio, const char *tag, const char *text)
{
	static const char lv[] = "??VDIWEFS";
	dprintf(log_fd, "%c/%s: %s\n", prio >= 0 && prio < 9 ? lv[prio] : '?', tag ? tag : "", text);
	return 0;
}

int __android_log_vprint(int prio, const char *tag, const char *fmt, va_list ap)
{
	char buf[2048];
	vsnprintf(buf, sizeof(buf), fmt, ap);
	return __android_log_write(prio, tag, buf);
}

int __android_log_print(int prio, const char *tag, const char *fmt, ...)
{
	va_list ap;
	int r;
	va_start(ap, fmt);
	r = __android_log_vprint(prio, tag, fmt, ap);
	va_end(ap);
	return r;
}

void __android_log_assert(const char *cond, const char *tag, const char *fmt, ...)
{
	MOCK_FAIL("__android_log_assert(%s)", cond ? cond : "");
	abort();
}

/* ------------------------------------------------------------------ */
/* ALooper: poll() over the registered file descriptors                 */

#define MAX_FDS 8
struct ALooper {
	struct { int fd, ident, events; void *data; } fds[MAX_FDS];
	int nfds, next;
};
static __thread ALooper *tls_looper;

ALooper *ALooper_prepare(int opts)
{
	(void) opts;
	if (!tls_looper) tls_looper = (ALooper *) calloc(1, sizeof(ALooper));
	return tls_looper;
}

ALooper *ALooper_forThread(void) { return tls_looper; }

int ALooper_addFd(ALooper *l, int fd, int ident, int events, ALooper_callbackFunc cb, void *data)
{
	int i;
	if (cb) MOCK_FAIL("ALooper callbacks are not mocked");
	for (i = 0; i < l->nfds; i++) if (l->fds[i].fd == fd) break;
	if (i == l->nfds) {
		if (l->nfds == MAX_FDS) return -1;
		l->nfds++;
	}
	l->fds[i].fd = fd; l->fds[i].ident = ident; l->fds[i].events = events; l->fds[i].data = data;
	return 1;
}

int ALooper_removeFd(ALooper *l, int fd)
{
	int i;
	for (i = 0; i < l->nfds; i++) {
		if (l->fds[i].fd == fd) {
			l->fds[i] = l->fds[--l->nfds];
			return 1;
		}
	}
	return 0;
}

int ALooper_pollOnce(int timeoutMillis, int *outFd, int *outEvents, void **outData)
{
	ALooper *l = tls_looper;
	struct pollfd p[MAX_FDS];
	int i, n;
	if (!l) { MOCK_FAIL("ALooper_pollOnce without ALooper_prepare"); return ALOOPER_POLL_ERROR; }
	if (on_ui_thread()) MOCK_FAIL("ALooper_pollOnce on the UI thread");
	for (i = 0; i < l->nfds; i++) { p[i].fd = l->fds[i].fd; p[i].events = POLLIN; p[i].revents = 0; }
	n = poll(p, (nfds_t) l->nfds, timeoutMillis);
	if (n < 0) return errno == EINTR ? ALOOPER_POLL_WAKE : ALOOPER_POLL_ERROR;
	if (n == 0) return ALOOPER_POLL_TIMEOUT;
	for (i = 0; i < l->nfds; i++) {
		int k = (l->next + i) % l->nfds;
		if (p[k].revents & (POLLIN | POLLHUP | POLLERR)) {
			l->next = k + 1;
			if (outFd) *outFd = l->fds[k].fd;
			if (outEvents) *outEvents = ALOOPER_EVENT_INPUT;
			if (outData) *outData = l->fds[k].data;
			return l->fds[k].ident;
		}
	}
	return ALOOPER_POLL_TIMEOUT;
}

int ALooper_pollAll(int timeoutMillis, int *outFd, int *outEvents, void **outData)
{
	return ALooper_pollOnce(timeoutMillis, outFd, outEvents, outData);
}

void ALooper_wake(ALooper *l) { (void) l; }
void ALooper_acquire(ALooper *l) { (void) l; }
void ALooper_release(ALooper *l) { (void) l; }

/* ------------------------------------------------------------------ */
/* input events and queue                                               */

#define MAXP 10
struct AInputEvent {
	int type, source, action, keycode, meta, repeat;
	int n, ids[MAXP], tool;
	float xs[MAXP], ys[MAXP];
	int buttons;
	float vscroll;
};

struct AInputQueue {
	int rd, wr;
	ALooper *looper;
	int attached;
	int in_flight;
	int finished, handled;
};

int32_t AInputEvent_getType(const AInputEvent *e) { return e->type; }
int32_t AInputEvent_getSource(const AInputEvent *e) { return e->source; }
int32_t AInputEvent_getDeviceId(const AInputEvent *e) { (void) e; return 1; }
int32_t AKeyEvent_getKeyCode(const AInputEvent *e) { return e->keycode; }
int32_t AKeyEvent_getAction(const AInputEvent *e) { return e->action; }
int32_t AKeyEvent_getMetaState(const AInputEvent *e) { return e->meta; }
int32_t AKeyEvent_getRepeatCount(const AInputEvent *e) { return e->repeat; }
int32_t AMotionEvent_getAction(const AInputEvent *e) { return e->action; }
size_t AMotionEvent_getPointerCount(const AInputEvent *e) { return (size_t) e->n; }
static int pidx(const AInputEvent *e, size_t i)
{
	if ((int) i >= e->n) { MOCK_FAIL("pointer index %zu out of range (%d pointers)", i, e->n); return 0; }
	return (int) i;
}
int32_t AMotionEvent_getPointerId(const AInputEvent *e, size_t i) { return e->ids[pidx(e, i)]; }
float AMotionEvent_getX(const AInputEvent *e, size_t i) { return e->xs[pidx(e, i)]; }
float AMotionEvent_getY(const AInputEvent *e, size_t i) { return e->ys[pidx(e, i)]; }
float AMotionEvent_getRawX(const AInputEvent *e, size_t i) { return e->xs[pidx(e, i)]; }
float AMotionEvent_getRawY(const AInputEvent *e, size_t i) { return e->ys[pidx(e, i)]; }
int32_t AMotionEvent_getButtonState(const AInputEvent *e) { return e->buttons; }
int32_t AMotionEvent_getToolType(const AInputEvent *e, size_t i) { (void) i; return e->tool; }
float AMotionEvent_getAxisValue(const AInputEvent *e, int32_t axis, size_t i)
{
	(void) i;
	return axis == AMOTION_EVENT_AXIS_VSCROLL ? e->vscroll : 0.0f;
}

static AInputQueue *queue_new(void)
{
	int p[2];
	AInputQueue *q = (AInputQueue *) calloc(1, sizeof(AInputQueue));
	if (pipe2(p, O_NONBLOCK) != 0) abort();
	q->rd = p[0]; q->wr = p[1];
	return q;
}

static void queue_post(AInputQueue *q, AInputEvent *e)
{
	if (write(q->wr, &e, sizeof(e)) != sizeof(e)) MOCK_FAIL("input queue full");
}

void AInputQueue_attachLooper(AInputQueue *q, ALooper *l, int ident, ALooper_callbackFunc cb, void *data)
{
	if (q->attached) MOCK_FAIL("input queue attached twice");
	ALooper_addFd(l, q->rd, ident, ALOOPER_EVENT_INPUT, cb, data);
	q->looper = l;
	q->attached = 1;
}

void AInputQueue_detachLooper(AInputQueue *q)
{
	if (!q->attached) MOCK_FAIL("detaching an input queue that is not attached");
	ALooper_removeFd(q->looper, q->rd);
	q->attached = 0;
}

int32_t AInputQueue_hasEvents(AInputQueue *q)
{
	struct pollfd p = { q->rd, POLLIN, 0 };
	return poll(&p, 1, 0) > 0;
}

int32_t AInputQueue_getEvent(AInputQueue *q, AInputEvent **out)
{
	AInputEvent *e;
	if (q->in_flight) MOCK_FAIL("getEvent before the previous event was finished");
	if (read(q->rd, &e, sizeof(e)) != sizeof(e)) return -11; /* -EAGAIN */
	q->in_flight = 1;
	*out = e;
	return 0;
}

int32_t AInputQueue_preDispatchEvent(AInputQueue *q, AInputEvent *e) { (void) q; (void) e; return 0; }

void AInputQueue_finishEvent(AInputQueue *q, AInputEvent *e, int handled)
{
	if (!q->in_flight) MOCK_FAIL("finishEvent without getEvent");
	q->in_flight = 0;
	q->finished++;
	if (handled) q->handled++;
	if (e->type == AINPUT_EVENT_TYPE_KEY && e->keycode == AKEYCODE_BACK && !handled)
		MOCK_FAIL("BACK not handled: Android would close the game");
	if (e->type == AINPUT_EVENT_TYPE_KEY && e->keycode == AKEYCODE_VOLUME_UP && handled)
		MOCK_FAIL("VOLUME_UP swallowed: the volume could not be changed");
	free(e);
}

/* ------------------------------------------------------------------ */
/* the display: refresh modes, vsync, frame rate votes                  */

static float modes[8] = { 60.0f };
static int nmodes = 1;
static float display_hz = 60.0f;
static float vote = -1.0f;
static int power_save, thermal_status, game_mode;  /* reported through JNI */

static int64_t mono_ns(void)
{
	struct timespec t;
	clock_gettime(CLOCK_MONOTONIC, &t);
	return (int64_t) t.tv_sec * 1000000000LL + t.tv_nsec;
}

/* roughly SurfaceFlinger's choice: the lowest mode that is a multiple of the
 * voted rate, else the lowest one above it, else the highest */
static void choose_mode(float rate)
{
	float best = 0.0f, top = 0.0f;
	int i;
	for (i = 0; i < nmodes; i++) if (modes[i] > top) top = modes[i];
	if (rate > 0.0f) {
		for (i = 0; i < nmodes; i++) {
			float k = modes[i] / rate;
			if (modes[i] >= rate - 0.5f && fabsf(k - roundf(k)) < 0.02f && (best == 0.0f || modes[i] < best)) best = modes[i];
		}
		for (i = 0; i < nmodes && best == 0.0f; i++) if (modes[i] >= rate && (best == 0.0f || modes[i] < best)) best = modes[i];
	}
	if (best == 0.0f) best = top;
	if (best != display_hz) MOCK_LOG("display switches to %.0f Hz (frame rate vote %.0f)", best, rate);
	display_hz = best;
}

/* ------------------------------------------------------------------ */
/* ANativeWindow                                                        */

struct ANativeWindow {
	int w, h;           /* window size */
	int user_w, user_h; /* setBuffersGeometry */
	int format;
	int alive;
	int surfaces;       /* live EGL surfaces */
	int id;
};

int32_t ANativeWindow_getWidth(ANativeWindow *w) { return w->user_w ? w->user_w : w->w; }
int32_t ANativeWindow_getHeight(ANativeWindow *w) { return w->user_h ? w->user_h : w->h; }
int32_t ANativeWindow_getFormat(ANativeWindow *w) { return w->format; }
void ANativeWindow_acquire(ANativeWindow *w) { (void) w; }
void ANativeWindow_release(ANativeWindow *w) { (void) w; }
/* exported to the backend's dlsym() (see CMakeLists.txt) */
int32_t ANativeWindow_setFrameRateWithChangeStrategy(ANativeWindow *w, float rate, int8_t compat, int8_t strategy)
{
	if (on_ui_thread()) MOCK_FAIL("ANativeWindow_setFrameRate on the UI thread");
	if (!w || !w->alive) { MOCK_FAIL("ANativeWindow_setFrameRate on a destroyed window"); return -22; }
	if (rate < 0.0f || compat < 0 || compat > 1 || strategy < 0 || strategy > 1) {
		MOCK_FAIL("ANativeWindow_setFrameRate(%f, %d, %d): bad arguments", rate, compat, strategy);
		return -22;
	}
	if (strategy != 0) MOCK_FAIL("non-seamless refresh rate switch requested (blanks the screen)");
	if (rate != vote) MOCK_LOG("frame rate vote %.0f", rate);
	vote = rate;
	choose_mode(rate);
	return 0;
}

int32_t ANativeWindow_setFrameRate(ANativeWindow *w, float rate, int8_t compat)
{
	return ANativeWindow_setFrameRateWithChangeStrategy(w, rate, compat, 0);
}

int32_t ANativeWindow_setBuffersGeometry(ANativeWindow *w, int32_t width, int32_t height, int32_t format)
{
	if (!w->alive) MOCK_FAIL("setBuffersGeometry on destroyed window %d", w->id);
	if ((width == 0) != (height == 0)) return -22;
	w->user_w = width; w->user_h = height;
	w->format = format;
	return 0;
}

/* ------------------------------------------------------------------ */
/* AAssetManager over the APK's assets/ directory                       */

typedef struct { char *name; uint32_t off, csize, usize; int method; } zent;
static zent *zents;
static size_t nzents;
static FILE *apk;

struct AAssetManager { int dummy; };
struct AAsset { unsigned char *data; off_t len, pos; };
struct AConfiguration { int density; };

static int zcmp(const void *a, const void *b) { return strcmp(((const zent *) a)->name, ((const zent *) b)->name); }

static void apk_open(const char *path)
{
	unsigned char tail[22], *cd;
	long size;
	uint32_t cd_off, cd_size, i, p;
	uint16_t count;
	apk = fopen(path, "rb");
	if (!apk) { perror(path); exit(1); }
	fseek(apk, 0, SEEK_END);
	size = ftell(apk);
	fseek(apk, size - 22, SEEK_SET);
	if (fread(tail, 1, 22, apk) != 22 || memcmp(tail, "PK\5\6", 4)) { fprintf(stderr, "no EOCD\n"); exit(1); }
	count = (uint16_t) (tail[10] | tail[11] << 8);
	cd_size = tail[12] | tail[13] << 8 | tail[14] << 16 | (uint32_t) tail[15] << 24;
	cd_off = tail[16] | tail[17] << 8 | tail[18] << 16 | (uint32_t) tail[19] << 24;
	cd = (unsigned char *) malloc(cd_size);
	fseek(apk, cd_off, SEEK_SET);
	if (fread(cd, 1, cd_size, apk) != cd_size) exit(1);
	zents = (zent *) calloc(count, sizeof(zent));
	for (i = 0, p = 0; i < count; i++) {
		unsigned char *c = cd + p;
		uint16_t nl = (uint16_t) (c[28] | c[29] << 8), el = (uint16_t) (c[30] | c[31] << 8), cl = (uint16_t) (c[32] | c[33] << 8);
		zent *z = &zents[nzents++];
		z->method = c[10] | c[11] << 8;
		z->csize = c[20] | c[21] << 8 | c[22] << 16 | (uint32_t) c[23] << 24;
		z->usize = c[24] | c[25] << 8 | c[26] << 16 | (uint32_t) c[27] << 24;
		z->off = c[42] | c[43] << 8 | c[44] << 16 | (uint32_t) c[45] << 24;
		z->name = strndup((char *) c + 46, nl);
		p += 46 + nl + el + cl;
	}
	free(cd);
	qsort(zents, nzents, sizeof(zent), zcmp);
	MOCK_LOG("APK %s: %zu entries", path, nzents);
}

AAsset *AAssetManager_open(AAssetManager *mgr, const char *filename, int mode)
{
	char name[1024];
	zent key, *z;
	unsigned char lh[30];
	unsigned char *comp;
	AAsset *a;
	(void) mgr; (void) mode;
	snprintf(name, sizeof(name), "assets/%s", filename);
	key.name = name;
	z = (zent *) bsearch(&key, zents, nzents, sizeof(zent), zcmp);
	if (!z) return NULL;
	fseek(apk, z->off, SEEK_SET);
	if (fread(lh, 1, 30, apk) != 30 || memcmp(lh, "PK\3\4", 4)) { MOCK_FAIL("bad local header for %s", name); return NULL; }
	fseek(apk, z->off + 30 + (lh[26] | lh[27] << 8) + (lh[28] | lh[29] << 8), SEEK_SET);
	a = (AAsset *) calloc(1, sizeof(AAsset));
	a->len = z->usize;
	a->data = (unsigned char *) malloc(z->usize + 1);
	comp = (unsigned char *) malloc(z->csize + 1);
	if (fread(comp, 1, z->csize, apk) != z->csize) MOCK_FAIL("short read %s", name);
	if (z->method == 0) {
		memcpy(a->data, comp, z->usize);
	} else {
		z_stream s;
		memset(&s, 0, sizeof(s));
		inflateInit2(&s, -15);
		s.next_in = comp; s.avail_in = z->csize;
		s.next_out = a->data; s.avail_out = z->usize;
		if (inflate(&s, Z_FINISH) != Z_STREAM_END || s.total_out != z->usize) MOCK_FAIL("inflate %s", name);
		inflateEnd(&s);
	}
	if ((crc32(0, a->data, z->usize) & 0xffffffffu) == 0 && z->usize) MOCK_LOG("note: zero crc %s", name);
	free(comp);
	return a;
}

off_t AAsset_getLength(AAsset *a) { return a->len; }
off_t AAsset_getRemainingLength(AAsset *a) { return a->len - a->pos; }
const void *AAsset_getBuffer(AAsset *a) { return a->data; }
int AAsset_read(AAsset *a, void *buf, size_t count)
{
	off_t n = a->len - a->pos;
	if ((off_t) count < n) n = (off_t) count;
	memcpy(buf, a->data + a->pos, (size_t) n);
	a->pos += n;
	return (int) n;
}
void AAsset_close(AAsset *a) { free(a->data); free(a); }

static int mock_density = 420;
static int mock_sdk = 34;
AConfiguration *AConfiguration_new(void) { return (AConfiguration *) calloc(1, sizeof(AConfiguration)); }
void AConfiguration_delete(AConfiguration *c) { free(c); }
void AConfiguration_fromAssetManager(AConfiguration *c, AAssetManager *m) { (void) m; c->density = mock_density; }
int32_t AConfiguration_getDensity(AConfiguration *c) { return c->density; }

/* ------------------------------------------------------------------ */
/* JNI: records what the backend asks Java to do                       */

static struct JNINativeInterface jni_fns;
static struct JNIInvokeInterface jvm_fns;
static JNIEnv jni_env = &jni_fns;
static JavaVM jvm = &jvm_fns;
static __thread int jni_attached;
static char last_method[128];
static int immersive_flags = -1, cutout_mode = -1, url_opened;
static int last_pid; /* the process before this one, by the game's journal */
static int requested_orientation = -1;   /* Activity.setRequestedOrientation() */
static int cut_insets[4];                /* DisplayCutout safe insets, window pixels */
static int mock_rotation;                /* Display.getRotation() */
static int corner_r[4] = { -1, -1, -1, -1 }; /* RoundedCorner radii TL,TR,BR,BL; -1: none */

/* handles are pointers to interned strings ("class:..", "method:name(sig)") */
static const char *intern(const char *kind, const char *a, const char *b)
{
	static char pool[1024][160];
	static int n;
	static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
	char buf[160];
	const char *r = NULL;
	int i;
	snprintf(buf, sizeof(buf), "%s:%s%s", kind, a, b ? b : "");
	pthread_mutex_lock(&lock);
	for (i = 0; i < n && !r; i++) if (!strcmp(pool[i], buf)) r = pool[i];
	if (!r) {
		if (n == 1024) abort();
		snprintf(pool[n], sizeof(pool[n]), "%s", buf);
		r = pool[n++];
	}
	pthread_mutex_unlock(&lock);
	return r;
}

/* ---- Java objects with state: what android_net.c talks to ---------- */
/* Bluetooth between two mock processes: a host's BluetoothServerSocket is a
 * Unix socket at /tmp/s3dmock-bt-<its S3D_TEST_BT_ADDRESS>, a joining
 * phone's BluetoothSocket.connect() connects to the one of the address it
 * asks for.  S3D_TEST_BT=1 gives the phone Bluetooth, S3D_TEST_BT_PAIRED=
 * "Name=address,..." its paired phones.  The game's second Bluetooth
 * service (Bluetooth + Wi-Fi Direct, a UUID that ends in ...f2) listens at
 * the same path with "-t" behind it.  The helper DEX is checked and its
 * native methods recorded.
 * Wi-Fi Direct (S3D_TEST_P2P=1; no "wifip2p" service without it): a phone
 * that makes a group owns one whose name and passphrase are in the file
 * /tmp/s3dmock-p2p-<name>; another phone joins it with a WifiP2pConfig
 * built from that name and passphrase.  The group owner's address is
 * 127.0.0.1 - the two phones are processes on one machine.  Searching
 * finds nobody, and nothing is asked of anybody: only what "Bluetooth +
 * Wi-Fi Direct" uses is there. */
enum { MO_ADAPTER = 1, MO_SET, MO_ARRAY, MO_DEVICE, MO_SERVER, MO_SOCKET, MO_INSTREAM, MO_OUTSTREAM,
	MO_BYTES, MO_LOADER, MO_DEXLOADER, MO_CLASS, MO_BUFFER, MO_HANDLER, MO_RECEIVER, MO_WIFI, MO_LOCK,
	MO_FILTER, MO_TEXTVIEW, MO_TEXTCONN, MO_IMM, MO_PROXY, MO_METHOD, MO_KEYEVENT, MO_VIBRATOR,
	MO_P2P, MO_P2PCHANNEL, MO_P2PINFO, MO_P2PGROUP, MO_P2PBUILDER, MO_P2PCONFIG, MO_P2PPEERS, MO_INET };
typedef struct mobj {
	int kind;
	int fd, closed;
	char name[96], addr[32];
	struct mobj *items[16];
	int nitems;
	jbyte *bytes;
	int len;
	jlong tag;
	struct mobj *sock;
} mobj;
#define MOBJS 65536 /* (never freed: Wi-Fi Direct's answers come every second) */
static mobj mobjs[MOBJS];
static int nmobjs;
static pthread_mutex_t mobj_lock = PTHREAD_MUTEX_INITIALIZER;
static __thread int pending_exception;
static int helper_natives;   /* RegisterNatives calls that matched */

/* the keyboard: the helper DEX's text editor view and input connection */
static void *handler_invoke_fn;  /* NativeHandler.invoke */
static struct {
	void *is_editor, *create_connection;                    /* NativeTextView */
	void *commit, *compose, *finish, *del, *del_cp, *key, *action; /* NativeInputConnection */
	struct mobj *view, *conn;
	int view_added, input_type, ime_options, soft_input_mode;
} ime;
/* Runnables for the UI thread (runOnUiThread, postDelayed): run by the
 * script thread, which is the mock's UI thread */
#define UI_TASKS 256
static struct mobj *ui_tasks[UI_TASKS];
static char ui_task_method[UI_TASKS][40];
static struct mobj *ui_task_arg[UI_TASKS];
static int ui_task_count;
static pthread_mutex_t ui_task_lock = PTHREAD_MUTEX_INITIALIZER;
static void ui_post(struct mobj *runnable);
/* a listener's method, called on the UI thread with one argument (or none) */
static void ui_post_call(struct mobj *proxy, const char *method, struct mobj *arg);
/* this phone's Wi-Fi Direct */
static struct {
	int group;               /* 0 none, 1 this phone owns one, 2 it has joined one */
	char ssid[64], pass[32];
} p2p_mock;
static void ime_connect(JNIEnv *e);
static int soft_input_shown;

static mobj *mo_new(int kind)
{
	mobj *o;
	pthread_mutex_lock(&mobj_lock);
	if (nmobjs == MOBJS) abort();
	o = &mobjs[nmobjs++];
	pthread_mutex_unlock(&mobj_lock);
	memset(o, 0, sizeof(*o));
	o->kind = kind;
	o->fd = -1;
	return o;
}

static mobj *mo(const void *o)
{
	return ((const mobj *) o >= mobjs && (const mobj *) o < mobjs + MOBJS) ? (mobj *) o : NULL;
}

static jstring jni_NewStringUTF(JNIEnv *e, const char *s);

/* the text of a jstring (interned "string:..."), or "" */
static const char *jtext(jobject s)
{
	const char *t = (const char *) s;
	if (!s || mo(s)) return "";
	return strncmp(t, "string:", 7) ? "" : t + 7;
}

static void bt_path(const char *addr, char *out, size_t size)
{
	snprintf(out, size, "/tmp/s3dmock-bt-%s", addr);
}

static int mock_bt(void) { return getenv("S3D_TEST_BT") != NULL; }

/* "-t" for the UUID of the game's second Bluetooth service */
static const char *bt_service(jobject uuid)
{
	const char *u = (const char *) uuid;
	return (u && !mo(uuid) && !strncmp(u, "uuid:", 5) && strlen(u) > 2 && !strcmp(u + strlen(u) - 2, "f2")) ? "-t" : "";
}

static void p2p_path(const char *ssid, char *out, size_t size)
{
	size_t i;
	snprintf(out, size, "/tmp/s3dmock-p2p-%s", ssid);
	for (i = 17; out[i]; i++) if (out[i] == '/' || out[i] == ' ') out[i] = '_';
}

static void p2p_leave(void)
{
	char path[160];
	if (p2p_mock.group == 1) {
		p2p_path(p2p_mock.ssid, path, sizeof(path));
		unlink(path);
		MOCK_LOG("Wi-Fi Direct: the group %s is no more", p2p_mock.ssid);
	} else if (p2p_mock.group == 2) MOCK_LOG("Wi-Fi Direct: left the group %s", p2p_mock.ssid);
	p2p_mock.group = 0;
}

/* WifiP2pManager.<method>(channel, [config,] listener) */
static void p2p_call(const char *n, mobj *config, mobj *listener)
{
#define IS(name) (!strncmp(n, name "(", strlen(name) + 1))
	if (IS("createGroup")) {
		const char *me = getenv("S3D_TEST_BT_ADDRESS");
		char path[160];
		FILE *f;
		if (p2p_mock.group) { MOCK_LOG("Wi-Fi Direct: createGroup while in a group"); return; }
		snprintf(p2p_mock.ssid, sizeof(p2p_mock.ssid), "DIRECT-mk-%s", me ? me : "phone");
		snprintf(p2p_mock.pass, sizeof(p2p_mock.pass), "pass%08d", (int) getpid());
		p2p_path(p2p_mock.ssid, path, sizeof(path));
		f = fopen(path, "w");
		if (f) { fputs(p2p_mock.pass, f); fclose(f); }
		p2p_mock.group = 1;
		MOCK_LOG("Wi-Fi Direct: a group, %s", p2p_mock.ssid);
		if (listener) ui_post_call(listener, "onSuccess", NULL);
	} else if (IS("removeGroup")) {
		p2p_leave();
		if (listener) ui_post_call(listener, "onSuccess", NULL);
	} else if (IS("connect")) {
		char path[160], pass[64] = "";
		FILE *f;
		if (mock_sdk < 29) MOCK_FAIL("joining a group by its name needs API 29");
		if (!config || config->kind != MO_P2PCONFIG) { MOCK_FAIL("WifiP2pManager.connect without a built WifiP2pConfig"); return; }
		if (strncmp(config->name, "DIRECT-", 7) || strlen(config->addr) < 8) MOCK_FAIL("a WifiP2pConfig with the name '%s'", config->name);
		p2p_path(config->name, path, sizeof(path));
		f = fopen(path, "r");
		if (f) { if (!fgets(pass, sizeof(pass), f)) pass[0] = '\0'; fclose(f); }
		if (!f || strcmp(pass, config->addr)) {
			/* (onFailure would say so; the game asks again anyway) */
			MOCK_LOG("Wi-Fi Direct: no group %s with that passphrase", config->name);
			return;
		}
		snprintf(p2p_mock.ssid, sizeof(p2p_mock.ssid), "%s", config->name);
		p2p_mock.group = 2;
		MOCK_LOG("Wi-Fi Direct: joined the group %s by its name and passphrase", config->name);
		if (listener) ui_post_call(listener, "onSuccess", NULL);
	} else if (IS("requestConnectionInfo")) {
		if (listener) ui_post_call(listener, "onConnectionInfoAvailable", mo_new(MO_P2PINFO));
	} else if (IS("requestGroupInfo")) {
		if (listener) ui_post_call(listener, "onGroupInfoAvailable", p2p_mock.group ? mo_new(MO_P2PGROUP) : NULL);
	} else if (IS("requestPeers")) {
		if (listener) ui_post_call(listener, "onPeersAvailable", mo_new(MO_P2PPEERS));
	} else if (IS("discoverPeers") || IS("stopPeerDiscovery") || IS("cancelConnect")) {
		if (listener) ui_post_call(listener, "onSuccess", NULL);
	} else MOCK_FAIL("WifiP2pManager.%.*s is not mocked", (int) strcspn(n, "("), n);
#undef IS
}

/* methods of the networking classes; *handled = 0 for everything else */
static jvalue net_call(JNIEnv *e, jobject o, const char *m, va_list ap, int *handled)
{
	jvalue r;
	mobj *t = mo(o), *x;
	const char *n = m + 7; /* after "method:" */
	r.j = 0;
	*handled = 1;
#define IS(name) (!strncmp(n, name "(", strlen(name) + 1))
	if (t && t->kind == MO_ADAPTER) {
		if (IS("isEnabled")) r.z = JNI_TRUE;
		else if (IS("cancelDiscovery")) r.z = JNI_TRUE;
		else if (IS("startDiscovery")) r.z = JNI_FALSE;
		else if (IS("getBondedDevices")) {
			const char *list = getenv("S3D_TEST_BT_PAIRED");
			x = mo_new(MO_SET);
			while (list && *list && x->nitems < 16) {
				mobj *d = mo_new(MO_DEVICE);
				const char *eq = strchr(list, '='), *end = strchr(list, ',');
				if (!eq) break;
				if (!end) end = list + strlen(list);
				snprintf(d->name, sizeof(d->name), "%.*s", (int) (eq - list), list);
				snprintf(d->addr, sizeof(d->addr), "%.*s", (int) (end - eq - 1), eq + 1);
				x->items[x->nitems++] = d;
				list = *end ? end + 1 : end;
			}
			r.l = (jobject) x;
		} else if (IS("getRemoteDevice")) {
			x = mo_new(MO_DEVICE);
			snprintf(x->addr, sizeof(x->addr), "%s", jtext(va_arg(ap, jobject)));
			snprintf(x->name, sizeof(x->name), "phone %s", x->addr);
			r.l = (jobject) x;
		} else if (IS("listenUsingInsecureRfcommWithServiceRecord")) {
			struct sockaddr_un a;
			const char *me = getenv("S3D_TEST_BT_ADDRESS");
			const char *service;
			(void) va_arg(ap, jobject); /* the service's name */
			service = bt_service(va_arg(ap, jobject));
			x = mo_new(MO_SERVER);
			memset(&a, 0, sizeof(a));
			a.sun_family = AF_UNIX;
			bt_path(me ? me : "00:00:00:00:00:00", a.sun_path, sizeof(a.sun_path));
			strncat(a.sun_path, service, sizeof(a.sun_path) - strlen(a.sun_path) - 1);
			unlink(a.sun_path);
			x->fd = socket(AF_UNIX, SOCK_STREAM, 0);
			if (x->fd < 0 || bind(x->fd, (struct sockaddr *) &a, sizeof(a)) != 0 || listen(x->fd, 4) != 0) {
				MOCK_FAIL("Bluetooth mock: cannot listen at %s", a.sun_path);
				pending_exception = 1;
				r.l = NULL;
			} else {
				snprintf(x->name, sizeof(x->name), "%s", a.sun_path);
				MOCK_LOG("Bluetooth: listening (as %s%s)", me ? me : "?", service[0] ? ", the service for Bluetooth + Wi-Fi Direct" : "");
				r.l = (jobject) x;
			}
		} else *handled = 0;
	} else if (t && t->kind == MO_SET && IS("toArray")) {
		x = mo_new(MO_ARRAY);
		memcpy(x->items, t->items, sizeof(t->items));
		x->nitems = t->nitems;
		r.l = (jobject) x;
	} else if (t && t->kind == MO_DEVICE) {
		if (IS("getName")) r.l = jni_NewStringUTF(e, t->name);
		else if (IS("getAddress")) r.l = jni_NewStringUTF(e, t->addr);
		else if (IS("createInsecureRfcommSocketToServiceRecord") || IS("createRfcommSocketToServiceRecord")) {
			x = mo_new(MO_SOCKET);
			snprintf(x->addr, sizeof(x->addr), "%s", t->addr);
			snprintf(x->name, sizeof(x->name), "%s", bt_service(va_arg(ap, jobject)));
			r.l = (jobject) x;
		} else *handled = 0;
	} else if (t && t->kind == MO_SERVER) {
		if (IS("accept")) {
			int fd = accept(t->fd, NULL, NULL);
			if (fd < 0) { pending_exception = 1; r.l = NULL; }
			else {
				x = mo_new(MO_SOCKET);
				x->fd = fd;
				MOCK_LOG("Bluetooth: a phone connected");
				r.l = (jobject) x;
			}
		} else if (IS("close")) {
			if (!t->closed) {
				t->closed = 1;
				shutdown(t->fd, SHUT_RDWR); /* accept() returns */
				unlink(t->name);
				MOCK_LOG("Bluetooth: no longer listening");
			}
		} else *handled = 0;
	} else if (t && t->kind == MO_SOCKET) {
		if (IS("connect")) {
			struct sockaddr_un a;
			memset(&a, 0, sizeof(a));
			a.sun_family = AF_UNIX;
			bt_path(t->addr, a.sun_path, sizeof(a.sun_path));
			strncat(a.sun_path, t->name, sizeof(a.sun_path) - strlen(a.sun_path) - 1);
			t->fd = socket(AF_UNIX, SOCK_STREAM, 0);
			if (t->closed || t->fd < 0 || connect(t->fd, (struct sockaddr *) &a, sizeof(a)) != 0) {
				MOCK_LOG("Bluetooth: connecting to %s%s failed", t->addr, t->name[0] ? " (the service for Bluetooth + Wi-Fi Direct)" : "");
				pending_exception = 1;
			} else MOCK_LOG("Bluetooth: connected to %s%s", t->addr, t->name[0] ? " (the service for Bluetooth + Wi-Fi Direct)" : "");
		} else if (IS("getInputStream") || IS("getOutputStream")) {
			x = mo_new(IS("getInputStream") ? MO_INSTREAM : MO_OUTSTREAM);
			x->sock = t;
			r.l = (jobject) x;
		} else if (IS("close")) {
			if (!t->closed) {
				t->closed = 1;
				if (t->fd >= 0) shutdown(t->fd, SHUT_RDWR); /* (closed for good with the process) */
			}
		} else *handled = 0;
	} else if (t && t->kind == MO_INSTREAM && IS("read")) {
		mobj *b = mo(va_arg(ap, jobject));
		ssize_t got = (b && t->sock->fd >= 0) ? recv(t->sock->fd, b->bytes, (size_t) b->len, 0) : -1;
		if (got < 0) { pending_exception = 1; r.i = -1; }
		else r.i = got == 0 ? -1 : (jint) got;
	} else if (t && t->kind == MO_OUTSTREAM && IS("write")) {
		mobj *b = mo(va_arg(ap, jobject));
		jint off = va_arg(ap, jint), len = va_arg(ap, jint);
		if (!b || t->sock->fd < 0 || send(t->sock->fd, b->bytes + off, (size_t) len, MSG_NOSIGNAL) != len)
			pending_exception = 1;
	} else if (t && t->kind == MO_DEXLOADER && IS("loadClass")) {
		const char *name = jtext(va_arg(ap, jobject));
		/* the class must be in this loader's DEX: its descriptor
		 * ("Lorg/scorched3d/Name;") among the DEX's strings */
		char desc[128];
		size_t i, dl;
		int found = 0;
		snprintf(desc, sizeof(desc), "L%s;", name);
		for (i = 0; desc[i]; i++) if (desc[i] == '.') desc[i] = '/';
		dl = strlen(desc);
		for (i = 0; t->bytes && i + dl < (size_t) t->len && !found; i++)
			found = !memcmp(t->bytes + i, desc, dl + 1);
		if (!found) MOCK_LOG("loadClass %s: not in this DEX", name);
		if (!found || (strcmp(name, "org.scorched3d.NativeHandler") && strcmp(name, "org.scorched3d.NativeReceiver") &&
			strcmp(name, "org.scorched3d.NativeTextView") && strcmp(name, "org.scorched3d.NativeInputConnection"))) {
			pending_exception = 1; /* ClassNotFoundException */
			r.l = NULL;
		} else {
			x = mo_new(MO_CLASS);
			snprintf(x->name, sizeof(x->name), "%s", name);
			r.l = (jobject) x;
		}
	} else if (t && t->kind == MO_P2P) {
		if (IS("initialize")) r.l = (jobject) mo_new(MO_P2PCHANNEL);
		else {
			mobj *channel = mo(va_arg(ap, jobject)), *config = NULL, *l;
			if (!channel || channel->kind != MO_P2PCHANNEL) MOCK_FAIL("WifiP2pManager.%.*s without its channel", (int) strcspn(n, "("), n);
			if (IS("connect")) config = mo(va_arg(ap, jobject));
			l = mo(va_arg(ap, jobject));
			if (l && l->kind != MO_PROXY) MOCK_FAIL("a Wi-Fi Direct listener that is no Proxy of a NativeHandler");
			p2p_call(n, config, l);
		}
	} else if (t && t->kind == MO_P2PGROUP) {
		if (IS("getNetworkName")) r.l = jni_NewStringUTF(e, p2p_mock.ssid);
		else if (IS("getPassphrase")) {
			/* (only the owner of a group knows it) */
			r.l = p2p_mock.group == 1 ? jni_NewStringUTF(e, p2p_mock.pass) : NULL;
		} else *handled = 0;
	} else if (t && t->kind == MO_P2PBUILDER) {
		if (IS("setNetworkName")) { snprintf(t->name, sizeof(t->name), "%s", jtext(va_arg(ap, jobject))); r.l = o; }
		else if (IS("setPassphrase")) { snprintf(t->addr, sizeof(t->addr), "%s", jtext(va_arg(ap, jobject))); r.l = o; }
		else if (IS("build")) {
			x = mo_new(MO_P2PCONFIG);
			memcpy(x->name, t->name, sizeof(x->name));
			memcpy(x->addr, t->addr, sizeof(x->addr));
			r.l = (jobject) x;
		} else *handled = 0;
	} else if (t && t->kind == MO_P2PPEERS && IS("getDeviceList")) {
		r.l = (jobject) mo_new(MO_SET); /* nobody */
	} else if (t && t->kind == MO_INET && IS("getHostAddress")) {
		r.l = jni_NewStringUTF(e, "127.0.0.1");
	} else if (t && t->kind == MO_WIFI) {
		if (IS("isWifiEnabled")) r.z = JNI_TRUE;
		else if (IS("createMulticastLock")) r.l = (jobject) mo_new(MO_LOCK);
		else *handled = 0;
	} else if (t && t->kind == MO_LOCK) {
		if (IS("acquire")) MOCK_LOG("multicast lock acquired");
		else if (IS("release")) MOCK_LOG("multicast lock released");
		/* setReferenceCounted: nothing */
	} else if (t && t->kind == MO_FILTER) {
		/* addAction */
	} else if (t && t->kind == MO_TEXTVIEW) {
		if (!on_ui_thread()) MOCK_FAIL("View.%.*s called off the UI thread", (int) strcspn(n, "("), n);
		if (IS("requestFocus")) r.z = JNI_TRUE;
		else if (IS("getWindowToken")) r.l = (jobject) intern("object", "window token", NULL);
		else if (IS("postDelayed")) { ui_post(mo(va_arg(ap, jobject))); r.z = JNI_TRUE; }
		/* setFocusable, setFocusableInTouchMode, clearFocus: nothing */
	} else if (t && t->kind == MO_VIBRATOR) {
		if (IS("hasVibrator")) r.z = JNI_TRUE;
		else if (IS("vibrate")) {
			static int buzzes;
			long long ms = va_arg(ap, jlong);
			if (ms <= 0 || ms > 1000) MOCK_FAIL("Vibrator.vibrate(%lld)", ms);
			if (++buzzes <= 3 || buzzes % 50 == 0) MOCK_LOG("vibrate %lld ms (%d so far)", ms, buzzes);
		}
	} else if (t && t->kind == MO_IMM) {
		if (!on_ui_thread()) MOCK_FAIL("InputMethodManager.%.*s called off the UI thread", (int) strcspn(n, "("), n);
		if (IS("showSoftInput")) {
			mobj *v = mo(va_arg(ap, jobject));
			if (!v || v != ime.view || !ime.view_added) MOCK_FAIL("showSoftInput for a view that is not in the window");
			/* NativeActivity's adjustResize would shrink the game's surface */
			if ((ime.soft_input_mode & 0xF0) != 0x30) MOCK_FAIL("keyboard shown without SOFT_INPUT_ADJUST_NOTHING (mode 0x%x)", ime.soft_input_mode);
			soft_input_shown = 1;
			MOCK_LOG("keyboard shown");
			ime_connect(e);
			r.z = JNI_TRUE;
		} else if (IS("hideSoftInputFromWindow")) {
			soft_input_shown = 0;
			MOCK_LOG("keyboard hidden");
			r.z = JNI_TRUE;
		} else if (IS("restartInput")) {
			ime.conn = NULL; /* a new connection on the next showSoftInput */
		} else *handled = 0;
	} else if (t && t->kind == MO_METHOD && IS("getName")) {
		r.l = jni_NewStringUTF(e, t->name);
	} else if (t && t->kind == MO_KEYEVENT) {
		if (IS("getAction")) r.i = t->len;
		else if (IS("getKeyCode")) r.i = t->fd;
		else if (IS("getUnicodeChar")) r.i = (t->fd >= 29 && t->fd <= 54) ? 'a' + (t->fd - 29) : 0;
		else if (IS("getCharacters")) r.l = jni_NewStringUTF(e, t->name);
		else *handled = 0;
	} else if (!t && IS("toString") && o && !strncmp((const char *) o, "string:", 7)) {
		r.l = o; /* a String's toString() */
	} else if (!t && IS("setSoftInputMode")) {
		ime.soft_input_mode = va_arg(ap, jint);
	} else if (!t && IS("runOnUiThread")) {
		ui_post(mo(va_arg(ap, jobject)));
	} else if (!t && IS("addContentView")) {
		mobj *v = mo(va_arg(ap, jobject));
		if (!on_ui_thread()) MOCK_FAIL("addContentView off the UI thread");
		if (v && v->kind == MO_TEXTVIEW) { ime.view_added = 1; MOCK_LOG("text editor view added"); }
	} else if (!t && IS("getClassLoader")) {
		r.l = (jobject) mo_new(MO_LOADER);
	} else if (!t && IS("getApplicationContext")) {
		r.l = o;
	} else if (!t && IS("checkSelfPermission")) {
		r.i = getenv("S3D_TEST_DENY_PERMISSIONS") ? -1 : 0;
	} else if (!t && IS("requestPermissions")) {
		MOCK_LOG("the game asked for permissions");
	} else if (!t && IS("getSystemService")) {
		const char *name = jtext(va_arg(ap, jobject));
		if (!strcmp(name, "wifi")) r.l = (jobject) mo_new(MO_WIFI);
		else if (!strcmp(name, "input_method")) r.l = (jobject) mo_new(MO_IMM);
		else if (!strcmp(name, "vibrator")) r.l = (jobject) mo_new(MO_VIBRATOR);
		else if (!strcmp(name, "wifip2p")) r.l = getenv("S3D_TEST_P2P") ? (jobject) mo_new(MO_P2P) : NULL;
		else *handled = 0;
	} else if (!t && (IS("registerReceiver") || IS("unregisterReceiver"))) {
		MOCK_LOG("%s", n);
	} else *handled = 0;
#undef IS
	return r;
}

static jobject net_new(JNIEnv *e, jclass c, va_list ap, int *handled)
{
	mobj *k = mo(c);
	const char *name = k ? k->name : (const char *) c;
	*handled = 1;
	if (k && !strcmp(name, "org.scorched3d.NativeHandler")) return (jobject) mo_new(MO_HANDLER);
	if (k && !strcmp(name, "org.scorched3d.NativeReceiver")) return (jobject) mo_new(MO_RECEIVER);
	if (k && !strcmp(name, "org.scorched3d.NativeTextView")) {
		if (!on_ui_thread()) MOCK_FAIL("a View made off the UI thread");
		ime.view = mo_new(MO_TEXTVIEW);
		return (jobject) ime.view;
	}
	if (k && !strcmp(name, "org.scorched3d.NativeInputConnection")) {
		mobj *v = mo(va_arg(ap, jobject));
		if (!v || v->kind != MO_TEXTVIEW) MOCK_FAIL("an InputConnection for no text view");
		return (jobject) mo_new(MO_TEXTCONN);
	}
	if (!k && !strcmp(name, "class:dalvik/system/InMemoryDexClassLoader")) {
		mobj *b = mo(va_arg(ap, jobject));
		if (mock_sdk < 26) MOCK_FAIL("InMemoryDexClassLoader needs API 26");
		if (!b || b->kind != MO_BUFFER || b->len < 0x70 || memcmp(b->bytes, "dex\n035\0", 8) ||
			*(uint32_t *) (b->bytes + 32) != (uint32_t) b->len ||
			*(uint32_t *) (b->bytes + 8) != (uint32_t) adler32(1L, (const Bytef *) b->bytes + 12, (uInt) b->len - 12)) {
			MOCK_FAIL("InMemoryDexClassLoader: not a valid DEX");
			pending_exception = 1;
			return NULL;
		}
		MOCK_LOG("helper DEX loaded (%d bytes)", b->len);
		{
			mobj *l = mo_new(MO_DEXLOADER);
			l->bytes = b->bytes; /* (static data of the library) */
			l->len = b->len;
			return (jobject) l;
		}
	}
	if (!k && !strcmp(name, "class:android/content/IntentFilter")) return (jobject) mo_new(MO_FILTER);
	if (!k && !strcmp(name, "class:android/net/wifi/p2p/WifiP2pConfig$Builder")) {
		if (mock_sdk < 29) MOCK_FAIL("WifiP2pConfig.Builder needs API 29");
		return (jobject) mo_new(MO_P2PBUILDER);
	}
	*handled = 0;
	return NULL;
}

static jint jni_GetVersion(JNIEnv *e) { (void) e; return JNI_VERSION_1_6; }
static jclass jni_FindClass(JNIEnv *e, const char *n) { (void) e; return (jclass) intern("class", n, NULL); }
static jclass jni_GetObjectClass(JNIEnv *e, jobject o) { (void) e; (void) o; return (jclass) intern("class", "?", NULL); }
static jboolean jni_ExceptionCheck(JNIEnv *e) { (void) e; return pending_exception ? JNI_TRUE : JNI_FALSE; }
static void jni_ExceptionClear(JNIEnv *e) { (void) e; pending_exception = 0; }
static jmethodID jni_GetMethodID(JNIEnv *e, jclass c, const char *n, const char *s)
{ (void) e; (void) c; return (jmethodID) intern("method", n, s); }
static jfieldID jni_GetFieldID(JNIEnv *e, jclass c, const char *n, const char *s)
{ (void) e; (void) c; return (jfieldID) intern("field", n, s); }
static jobject jni_CallObjectMethodV(JNIEnv *e, jobject o, jmethodID m, va_list args)
{
	int handled;
	jvalue r;
	va_list cp;
	va_copy(cp, args);
	r = net_call(e, o, (const char *) m, cp, &handled);
	va_end(cp);
	if (handled) return r.l;
	snprintf(last_method, sizeof(last_method), "%s", (const char *) m);
	if (strstr((const char *) m, "getRoundedCorner")) {
		/* WindowInsets.getRoundedCorner(position): null where the display
		 * has no rounded corner there */
		int pos;
		char n[8];
		if (mock_sdk < 31) MOCK_FAIL("getRoundedCorner needs API 31");
		pos = va_arg(args, int);
		if (pos < 0 || pos > 3) MOCK_FAIL("getRoundedCorner(%d): no such position", pos);
		if (corner_r[pos] < 0) return NULL;
		snprintf(n, sizeof(n), "%d", pos);
		return (jobject) intern("corner", n, NULL);
	}
	if (strstr((const char *) m, "getHistoricalProcessExitReasons")) {
		/* ActivityManager: what became of this app's earlier processes */
		if (mock_sdk < 30) MOCK_FAIL("getHistoricalProcessExitReasons needs API 30");
		if (!on_ui_thread()) MOCK_FAIL("the exit reasons were asked for off the UI thread");
		MOCK_LOG("the game asked why its last process ended");
		/* (S3D_TEST_EXIT_ABORT: as if the phone's Java side ended the process
		 * over this question - whatever may go wrong there on a real phone,
		 * the start after it must be an ordinary one) */
		if (getenv("S3D_TEST_EXIT_ABORT")) {
			MOCK_LOG("... and the process is ended for it (S3D_TEST_EXIT_ABORT)");
			abort();
		}
		return (jobject) intern("object", "exitlist", NULL);
	}
	if (strstr((const char *) m, "getDescription"))
		return getenv("S3D_TEST_EXIT_TEXT") ? (jobject) jni_NewStringUTF(e, getenv("S3D_TEST_EXIT_TEXT")) : NULL;
	return (jobject) intern("object", (const char *) m, NULL);
}
static jobject jni_CallObjectMethod(JNIEnv *e, jobject o, jmethodID m, ...)
{
	va_list ap;
	jobject r;
	va_start(ap, m);
	r = jni_CallObjectMethodV(e, o, m, ap);
	va_end(ap);
	return r;
}
static void jni_CallVoidMethodV(JNIEnv *e, jobject o, jmethodID m, va_list ap)
{
	int handled;
	va_list cp;
	va_copy(cp, ap);
	net_call(e, o, (const char *) m, cp, &handled);
	va_end(cp);
	if (handled) return;
	if (strstr((const char *) m, "setSystemUiVisibility")) immersive_flags = va_arg(ap, int);
	else if (strstr((const char *) m, "setRequestedOrientation")) {
		requested_orientation = va_arg(ap, int);
		MOCK_LOG("setRequestedOrientation(%d) from the %s thread", requested_orientation,
			on_ui_thread() ? "UI" : "game");
	}
	if (strstr((const char *) m, "startActivity")) {
		url_opened++;
		MOCK_LOG("startActivity (%d so far)", url_opened);
	}
}
static void jni_CallVoidMethod(JNIEnv *e, jobject o, jmethodID m, ...)
{
	va_list ap;
	va_start(ap, m);
	jni_CallVoidMethodV(e, o, m, ap);
	va_end(ap);
}
static jobject jni_CallStaticObjectMethodV(JNIEnv *e, jclass c, jmethodID m, va_list ap)
{
	const char *n = (const char *) m;
	(void) e;
	if (strstr(n, "smethod:getDefaultAdapter(")) return mock_bt() ? (jobject) mo_new(MO_ADAPTER) : NULL;
	if (strstr(n, "smethod:fromString(")) return (jobject) intern("uuid", jtext(va_arg(ap, jobject)), NULL);
	if (strstr(n, "smethod:newProxyInstance(")) {
		mobj *x = mo_new(MO_PROXY);
		(void) va_arg(ap, jobject); /* loader */
		(void) va_arg(ap, jobject); /* interfaces */
		x->items[0] = mo(va_arg(ap, jobject));
		if (!x->items[0] || x->items[0]->kind != MO_HANDLER) MOCK_FAIL("a Proxy without a NativeHandler");
		return (jobject) x;
	}
	(void) c; (void) ap;
	return (jobject) intern("object", n, NULL);
}
static jobject jni_CallStaticObjectMethod(JNIEnv *e, jclass c, jmethodID m, ...)
{
	va_list ap;
	jobject r;
	va_start(ap, m);
	r = jni_CallStaticObjectMethodV(e, c, m, ap);
	va_end(ap);
	return r;
}
static jmethodID jni_GetStaticMethodID(JNIEnv *e, jclass c, const char *n, const char *s)
{ (void) e; (void) c; return (jmethodID) intern("smethod", n, s); }
static void jni_SetIntField(JNIEnv *e, jobject o, jfieldID f, jint v)
{
	(void) e; (void) o;
	if (strstr((const char *) f, "layoutInDisplayCutoutMode")) cutout_mode = v;
	else if (strstr((const char *) f, "inputType")) ime.input_type = v;
	else if (strstr((const char *) f, "imeOptions")) ime.ime_options = v;
}
static jboolean jni_GetBooleanField(JNIEnv *e, jobject o, jfieldID f)
{
	mobj *t = mo(o);
	(void) e;
	if (t && t->kind == MO_P2PINFO) {
		if (strstr((const char *) f, "groupFormed")) return p2p_mock.group ? JNI_TRUE : JNI_FALSE;
		if (strstr((const char *) f, "isGroupOwner")) return p2p_mock.group == 1 ? JNI_TRUE : JNI_FALSE;
	}
	MOCK_FAIL("unexpected boolean field %s", (const char *) f);
	return JNI_FALSE;
}
static jobject jni_GetObjectField(JNIEnv *e, jobject o, jfieldID f)
{
	mobj *t = mo(o);
	(void) e;
	if (t && t->kind == MO_P2PINFO && strstr((const char *) f, "groupOwnerAddress"))
		return p2p_mock.group ? (jobject) mo_new(MO_INET) : NULL;
	MOCK_FAIL("unexpected object field %s", (const char *) f);
	return NULL;
}
static jint jni_GetIntField(JNIEnv *e, jobject o, jfieldID f)
{
	(void) e; (void) o;
	MOCK_FAIL("unexpected int field %s", (const char *) f);
	return 0;
}
static void jni_SetObjectField(JNIEnv *e, jobject o, jfieldID f, jobject v)
{
	(void) e; (void) o; (void) v;
	MOCK_FAIL("unexpected object field set %s", (const char *) f);
}
static jsize jni_GetStringLength(JNIEnv *e, jstring s) { (void) e; return (jsize) strlen(jtext(s)); }
static void jni_GetStringRegion(JNIEnv *e, jstring s, jsize start, jsize len, jchar *buf)
{
	const char *t = jtext(s);
	jsize i;
	(void) e;
	if (start < 0 || start + len > (jsize) strlen(t)) { MOCK_FAIL("GetStringRegion out of bounds"); return; }
	for (i = 0; i < len; i++) buf[i] = (jchar) (unsigned char) t[start + i];
}
static jstring jni_NewStringUTF(JNIEnv *e, const char *s) { (void) e; return (jstring) intern("string", s, NULL); }
static jobject jni_NewObjectV(JNIEnv *e, jclass c, jmethodID m, va_list ap)
{
	int handled;
	jobject r = net_new(e, c, ap, &handled);
	(void) m;
	return handled ? r : (jobject) c;
}
static jobject jni_NewObject(JNIEnv *e, jclass c, jmethodID m, ...)
{
	va_list ap;
	jobject r;
	va_start(ap, m);
	r = jni_NewObjectV(e, c, m, ap);
	va_end(ap);
	return r;
}
static jint jni_PushLocalFrame(JNIEnv *e, jint n) { (void) e; (void) n; return 0; }
static jobject jni_PopLocalFrame(JNIEnv *e, jobject r) { (void) e; return r; }
static void jni_DeleteLocalRef(JNIEnv *e, jobject o) { (void) e; (void) o; }
static jobject jni_NewGlobalRef(JNIEnv *e, jobject o) { (void) e; return o; }
static void jni_DeleteGlobalRef(JNIEnv *e, jobject o) { (void) e; (void) o; }
static jfloat jni_CallFloatMethod(JNIEnv *e, jobject o, jmethodID m, ...)
{
	(void) e; (void) o;
	if (strstr((const char *) m, "getRefreshRate")) return display_hz;
	MOCK_FAIL("unexpected float method %s", (const char *) m);
	return 0.0f;
}
static jboolean jni_CallBooleanMethodV(JNIEnv *e, jobject o, jmethodID m, va_list ap)
{
	int handled;
	jvalue r = net_call(e, o, (const char *) m, ap, &handled);
	if (handled) return r.z;
	if (strstr((const char *) m, "isPowerSaveMode")) return power_save ? JNI_TRUE : JNI_FALSE;
	MOCK_FAIL("unexpected boolean method %s", (const char *) m);
	return JNI_FALSE;
}
static jboolean jni_CallBooleanMethod(JNIEnv *e, jobject o, jmethodID m, ...)
{
	va_list ap;
	jboolean r;
	va_start(ap, m);
	r = jni_CallBooleanMethodV(e, o, m, ap);
	va_end(ap);
	return r;
}
static jint jni_CallIntMethodV(JNIEnv *e, jobject o, jmethodID m, va_list ap)
{
	int handled;
	jvalue r;
	va_list cp;
	va_copy(cp, ap);
	r = net_call(e, o, (const char *) m, cp, &handled);
	va_end(cp);
	if (handled) return r.i;
	if (strstr((const char *) m, "getCurrentThermalStatus")) {
		if (mock_sdk < 29) MOCK_FAIL("getCurrentThermalStatus needs API 29");
		return thermal_status;
	}
	if (strstr((const char *) m, "getGameMode")) {
		if (mock_sdk < 31) MOCK_FAIL("getGameMode needs API 31");
		return game_mode;
	}
	if (strstr((const char *) m, "getRotation")) return mock_rotation;
	/* a List of ApplicationExitInfo with one entry, when the test says why
	 * the last process ended (S3D_TEST_EXIT_REASON, a REASON_ number) */
	if (strstr((const char *) m, "method:size(")) return getenv("S3D_TEST_EXIT_REASON") ? 1 : 0;
	if (strstr((const char *) m, "method:getPid(")) return last_pid;
	if (strstr((const char *) m, "method:getReason(")) return atoi(getenv("S3D_TEST_EXIT_REASON"));
	if (strstr((const char *) m, "method:getStatus(")) return atoi(getenv("S3D_TEST_EXIT_REASON")) == 2 ? 9 : 0;
	if (strstr((const char *) m, "method:getImportance(")) return 100;
	if (strstr((const char *) m, "getRadius")) {
		const char *n = (const char *) o;
		if (strncmp(n, "corner:", 7)) MOCK_FAIL("getRadius on %s, not a RoundedCorner", n);
		return corner_r[n[7] - '0'];
	}
	if (strstr((const char *) m, "getSafeInset")) {
		const char *n = (const char *) m;
		if (mock_sdk < 28) MOCK_FAIL("DisplayCutout needs API 28");
		if (strstr(n, "Left")) return cut_insets[0];
		if (strstr(n, "Top")) return cut_insets[1];
		if (strstr(n, "Right")) return cut_insets[2];
		return cut_insets[3];
	}
	MOCK_FAIL("unexpected int method %s", (const char *) m);
	return 0;
}
static jint jni_CallIntMethod(JNIEnv *e, jobject o, jmethodID m, ...)
{
	va_list ap;
	jint r;
	va_start(ap, m);
	r = jni_CallIntMethodV(e, o, m, ap);
	va_end(ap);
	return r;
}

static jlong jni_CallLongMethod(JNIEnv *e, jobject o, jmethodID m, ...)
{
	(void) e; (void) o;
	if (strstr((const char *) m, "method:getRss(")) return 612 * 1024;
	if (strstr((const char *) m, "method:getTimestamp(")) return (jlong) time(NULL) * 1000;
	MOCK_FAIL("unexpected long method %s", (const char *) m);
	return 0;
}

static const char *jni_GetStringUTFChars(JNIEnv *e, jstring s, jboolean *copy)
{
	(void) e;
	if (copy) *copy = JNI_FALSE;
	return jtext(s);
}
static void jni_ReleaseStringUTFChars(JNIEnv *e, jstring s, const char *c) { (void) e; (void) s; (void) c; }
static jsize jni_GetArrayLength(JNIEnv *e, jarray a)
{
	mobj *t = mo(a);
	(void) e;
	return t ? (t->kind == MO_BYTES ? t->len : t->nitems) : 0;
}
static jobjectArray jni_NewObjectArray(JNIEnv *e, jsize n, jclass c, jobject init)
{
	mobj *t = mo_new(MO_ARRAY);
	jsize i;
	(void) e; (void) c;
	for (i = 0; i < n && i < 16; i++) t->items[i] = (mobj *) init;
	t->nitems = n < 16 ? n : 16;
	return (jobjectArray) t;
}
static jobject jni_GetObjectArrayElement(JNIEnv *e, jobjectArray a, jsize i)
{
	mobj *t = mo(a);
	(void) e;
	return (t && i >= 0 && i < t->nitems) ? (jobject) t->items[i] : NULL;
}
static void jni_SetObjectArrayElement(JNIEnv *e, jobjectArray a, jsize i, jobject v)
{
	mobj *t = mo(a);
	(void) e;
	if (t && i >= 0 && i < 16) t->items[i] = (mobj *) v;
}
static jbyteArray jni_NewByteArray(JNIEnv *e, jsize n)
{
	mobj *t = mo_new(MO_BYTES);
	(void) e;
	t->bytes = (jbyte *) calloc(1, (size_t) n);
	t->len = n;
	return (jbyteArray) t;
}
static void jni_GetByteArrayRegion(JNIEnv *e, jbyteArray a, jsize start, jsize len, jbyte *buf)
{
	mobj *t = mo(a);
	(void) e;
	if (!t || start < 0 || start + len > t->len) { MOCK_FAIL("GetByteArrayRegion out of bounds"); return; }
	memcpy(buf, t->bytes + start, (size_t) len);
}
static void jni_SetByteArrayRegion(JNIEnv *e, jbyteArray a, jsize start, jsize len, const jbyte *buf)
{
	mobj *t = mo(a);
	(void) e;
	if (!t || start < 0 || start + len > t->len) { MOCK_FAIL("SetByteArrayRegion out of bounds"); return; }
	memcpy(t->bytes + start, buf, (size_t) len);
}
static jobject jni_NewDirectByteBuffer(JNIEnv *e, void *addr, jlong cap)
{
	mobj *t = mo_new(MO_BUFFER);
	(void) e;
	t->bytes = (jbyte *) addr;
	t->len = (int) cap;
	return (jobject) t;
}
static jint jni_RegisterNatives(JNIEnv *e, jclass c, const JNINativeMethod *m, jint n)
{
	mobj *k = mo(c);
	(void) e;
	if (k && k->kind == MO_CLASS && (!strcmp(k->name, "org.scorched3d.NativeTextView") ||
		!strcmp(k->name, "org.scorched3d.NativeInputConnection"))) {
		/* the keyboard's classes: every method as in tools/make_dex.py */
		static const struct { const char *cls, *name, *sig; int slot; } want[] = {
			{ "NativeTextView", "onCheckIsTextEditor", "()Z", 0 },
			{ "NativeTextView", "onCreateInputConnection",
				"(Landroid/view/inputmethod/EditorInfo;)Landroid/view/inputmethod/InputConnection;", 1 },
			{ "NativeInputConnection", "commitText", "(Ljava/lang/CharSequence;I)Z", 2 },
			{ "NativeInputConnection", "setComposingText", "(Ljava/lang/CharSequence;I)Z", 3 },
			{ "NativeInputConnection", "finishComposingText", "()Z", 4 },
			{ "NativeInputConnection", "deleteSurroundingText", "(II)Z", 5 },
			{ "NativeInputConnection", "deleteSurroundingTextInCodePoints", "(II)Z", 6 },
			{ "NativeInputConnection", "sendKeyEvent", "(Landroid/view/KeyEvent;)Z", 7 },
			{ "NativeInputConnection", "performEditorAction", "(I)Z", 8 } };
		void **slots[9] = { &ime.is_editor, &ime.create_connection, &ime.commit, &ime.compose, &ime.finish,
			&ime.del, &ime.del_cp, &ime.key, &ime.action };
		jint i;
		size_t j;
		for (i = 0; i < n; i++) {
			int found = 0;
			for (j = 0; j < sizeof(want) / sizeof(want[0]); j++) {
				if (strstr(k->name, want[j].cls) && !strcmp(strstr(k->name, want[j].cls), want[j].cls) &&
					!strcmp(m[i].name, want[j].name) && !strcmp(m[i].signature, want[j].sig) && m[i].fnPtr) {
					*slots[want[j].slot] = m[i].fnPtr;
					found = 1;
				}
			}
			if (!found) { MOCK_FAIL("RegisterNatives: %s.%s%s is not in the helper DEX", k->name, m[i].name, m[i].signature); return -1; }
		}
		MOCK_LOG("%d natives of %s registered", n, k->name);
		return 0;
	}
	if (!k || k->kind != MO_CLASS || n != 1) { MOCK_FAIL("RegisterNatives on %p (%d methods)", (void *) c, n); return -1; }
	if (!strcmp(k->name, "org.scorched3d.NativeHandler") && !strcmp(m[0].name, "invoke") &&
		!strcmp(m[0].signature, "(Ljava/lang/Object;Ljava/lang/reflect/Method;[Ljava/lang/Object;)Ljava/lang/Object;") &&
		m[0].fnPtr) { helper_natives++; handler_invoke_fn = m[0].fnPtr; }
	else if (!strcmp(k->name, "org.scorched3d.NativeReceiver") && !strcmp(m[0].name, "onReceive") &&
		!strcmp(m[0].signature, "(Landroid/content/Context;Landroid/content/Intent;)V") && m[0].fnPtr) helper_natives++;
	else { MOCK_FAIL("RegisterNatives: %s.%s%s is not in the helper DEX", k->name, m[0].name, m[0].signature); return -1; }
	MOCK_LOG("native %s.%s registered", k->name, m[0].name);
	return 0;
}
static void jni_SetLongField(JNIEnv *e, jobject o, jfieldID f, jlong v)
{
	mobj *t = mo(o);
	(void) e; (void) f;
	if (t) t->tag = v;
}
static jlong jni_GetLongField(JNIEnv *e, jobject o, jfieldID f)
{
	mobj *t = mo(o);
	(void) e; (void) f;
	return t ? t->tag : 0;
}
static jobject jni_NewLocalRef(JNIEnv *e, jobject o) { (void) e; return o; }
static jboolean jni_IsSameObject(JNIEnv *e, jobject a, jobject b) { (void) e; return a == b ? JNI_TRUE : JNI_FALSE; }
static jint jni_CallStaticIntMethod(JNIEnv *e, jclass c, jmethodID m, ...) { (void) e; (void) c; (void) m; return 7; }

static jint vm_GetEnv(JavaVM *vm, void **env, jint version)
{
	(void) vm; (void) version;
	if (!on_ui_thread() && !jni_attached) { *env = NULL; return JNI_EDETACHED; }
	*env = &jni_env;
	return JNI_OK;
}
static jint vm_AttachCurrentThread(JavaVM *vm, JNIEnv **env, void *args)
{
	(void) vm; (void) args;
	jni_attached = 1;
	*env = &jni_env;
	return JNI_OK;
}
static jint vm_DetachCurrentThread(JavaVM *vm) { (void) vm; jni_attached = 0; return JNI_OK; }

static void jni_unmocked(void)
{
	MOCK_FAIL("an unmocked JNI function was called");
}

static void jni_init(void)
{
	void **t = (void **) &jni_fns;
	size_t i;
	for (i = 0; i < sizeof(jni_fns) / sizeof(void *); i++) t[i] = (void *) jni_unmocked;
	jni_fns.reserved0 = jni_fns.reserved1 = jni_fns.reserved2 = jni_fns.reserved3 = NULL;
	jni_fns.GetVersion = jni_GetVersion;
	jni_fns.FindClass = jni_FindClass;
	jni_fns.GetObjectClass = jni_GetObjectClass;
	jni_fns.ExceptionCheck = jni_ExceptionCheck;
	jni_fns.ExceptionClear = jni_ExceptionClear;
	jni_fns.GetMethodID = jni_GetMethodID;
	jni_fns.GetFieldID = jni_GetFieldID;
	jni_fns.CallObjectMethod = jni_CallObjectMethod;
	jni_fns.CallVoidMethod = jni_CallVoidMethod;
	jni_fns.CallStaticObjectMethod = jni_CallStaticObjectMethod;
	jni_fns.GetStaticMethodID = jni_GetStaticMethodID;
	jni_fns.SetIntField = jni_SetIntField;
	jni_fns.GetBooleanField = jni_GetBooleanField;
	jni_fns.GetObjectField = jni_GetObjectField;
	jni_fns.GetIntField = jni_GetIntField;
	jni_fns.SetObjectField = jni_SetObjectField;
	jni_fns.NewStringUTF = jni_NewStringUTF;
	jni_fns.NewObject = jni_NewObject;
	jni_fns.PushLocalFrame = jni_PushLocalFrame;
	jni_fns.PopLocalFrame = jni_PopLocalFrame;
	jni_fns.DeleteLocalRef = jni_DeleteLocalRef;
	jni_fns.NewGlobalRef = jni_NewGlobalRef;
	jni_fns.DeleteGlobalRef = jni_DeleteGlobalRef;
	jni_fns.CallFloatMethod = jni_CallFloatMethod;
	jni_fns.CallBooleanMethod = jni_CallBooleanMethod;
	jni_fns.CallIntMethod = jni_CallIntMethod;
	jni_fns.CallLongMethod = jni_CallLongMethod;
	jni_fns.CallObjectMethodV = jni_CallObjectMethodV;
	jni_fns.CallVoidMethodV = jni_CallVoidMethodV;
	jni_fns.CallIntMethodV = jni_CallIntMethodV;
	jni_fns.CallBooleanMethodV = jni_CallBooleanMethodV;
	jni_fns.CallStaticObjectMethodV = jni_CallStaticObjectMethodV;
	jni_fns.CallStaticIntMethod = jni_CallStaticIntMethod;
	jni_fns.NewObjectV = jni_NewObjectV;
	jni_fns.GetStringUTFChars = jni_GetStringUTFChars;
	jni_fns.ReleaseStringUTFChars = jni_ReleaseStringUTFChars;
	jni_fns.GetArrayLength = jni_GetArrayLength;
	jni_fns.NewObjectArray = jni_NewObjectArray;
	jni_fns.GetObjectArrayElement = jni_GetObjectArrayElement;
	jni_fns.SetObjectArrayElement = jni_SetObjectArrayElement;
	jni_fns.NewByteArray = jni_NewByteArray;
	jni_fns.GetByteArrayRegion = jni_GetByteArrayRegion;
	jni_fns.SetByteArrayRegion = jni_SetByteArrayRegion;
	jni_fns.NewDirectByteBuffer = jni_NewDirectByteBuffer;
	jni_fns.RegisterNatives = jni_RegisterNatives;
	jni_fns.SetLongField = jni_SetLongField;
	jni_fns.GetLongField = jni_GetLongField;
	jni_fns.NewLocalRef = jni_NewLocalRef;
	jni_fns.IsSameObject = jni_IsSameObject;
	jni_fns.GetStringLength = jni_GetStringLength;
	jni_fns.GetStringRegion = jni_GetStringRegion;
	jvm_fns.GetEnv = vm_GetEnv;
	jvm_fns.AttachCurrentThread = vm_AttachCurrentThread;
	jvm_fns.DetachCurrentThread = vm_DetachCurrentThread;
}

/* ------------------------------------------------------------------ */
/* the activity                                                         */

static ANativeActivityCallbacks callbacks;
static ANativeActivity activity;
static AAssetManager asset_manager;
static int activity_destroyed, finish_requested;
static unsigned int window_flags;

static void check_alive(const char *what)
{
	if (activity_destroyed) MOCK_FAIL("%s after onDestroy: the ANativeActivity no longer exists", what);
}

void ANativeActivity_finish(ANativeActivity *a)
{
	(void) a;
	check_alive("ANativeActivity_finish");
	__atomic_store_n(&finish_requested, 1, __ATOMIC_SEQ_CST);
}

void ANativeActivity_setWindowFlags(ANativeActivity *a, uint32_t add, uint32_t remove)
{
	(void) a;
	check_alive("ANativeActivity_setWindowFlags");
	window_flags = (window_flags | add) & ~remove;
}

void ANativeActivity_showSoftInput(ANativeActivity *a, uint32_t flags)
{
	(void) a; (void) flags;
	check_alive("ANativeActivity_showSoftInput");
	soft_input_shown = 1;
}

void ANativeActivity_hideSoftInput(ANativeActivity *a, uint32_t flags)
{
	(void) a; (void) flags;
	check_alive("ANativeActivity_hideSoftInput");
	soft_input_shown = 0;
}

/* ------------------------------------------------------------------ */
/* EGL: window surfaces become pbuffers; checks window lifetime         */

static int win_w = 2400, win_h = 1080;
static const char *out_dir = ".";
static pthread_mutex_t frame_mutex = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t frame_cond = PTHREAD_COND_INITIALIZER;
static unsigned long frame;
static char pending_shot[64];
/* "option <name> <value>": one of the game's test options (TestWeak 1, TestAim
 * 1, TestKillAll 1 ...), set by the game's own thread at its next frame */
/* A fault three calls down (this file and the backend are compiled with
 * frame records, as the phone's library is: the report's stack should name
 * these, eglSwapBuffers and the backend's s3dp_gl_swap). */
__attribute__((noinline)) int mock_fault_c(int n)
{
	*(volatile int *) (uintptr_t) 16 = n;
	return n + 1;
}
__attribute__((noinline)) int mock_fault_b(int n) { return mock_fault_c(n + 1) * 2; }
__attribute__((noinline)) int mock_fault_a(int n) { return mock_fault_b(n + 1) * 3; }

static char pending_option[160];
static int pending_fault;    /* 1: a wild store, 2: abort(), on the game's thread */
static int pending_hang_ms;
extern int s3d_test_set_display_option(const char *name_and_value);

#define MAX_SURF 16
static struct { EGLSurface s; ANativeWindow *w; } surfaces[MAX_SURF];

static void *real(const char *name)
{
	void *p = dlsym(RTLD_NEXT, name);
	if (!p) { fprintf(stderr, "no real %s\n", name); abort(); }
	return p;
}

EGLBoolean eglChooseConfig(EGLDisplay dpy, const EGLint *attr, EGLConfig *configs, EGLint size, EGLint *n)
{
	static EGLBoolean (*f)(EGLDisplay, const EGLint *, EGLConfig *, EGLint, EGLint *);
	EGLint a[64];
	int i;
	if (!f) f = (EGLBoolean (*)(EGLDisplay, const EGLint *, EGLConfig *, EGLint, EGLint *)) real("eglChooseConfig");
	for (i = 0; attr && attr[i] != EGL_NONE && i < 60; i += 2) {
		a[i] = attr[i];
		a[i + 1] = attr[i] == EGL_SURFACE_TYPE ? ((attr[i + 1] & ~EGL_WINDOW_BIT) | EGL_PBUFFER_BIT) : attr[i + 1];
	}
	a[i] = EGL_NONE;
	return f(dpy, a, configs, size, n);
}

EGLSurface eglCreateWindowSurface(EGLDisplay dpy, EGLConfig cfg, EGLNativeWindowType nw, const EGLint *attr)
{
	static EGLSurface (*f)(EGLDisplay, EGLConfig, const EGLint *);
	ANativeWindow *w = (ANativeWindow *) nw;
	EGLint pb[] = { EGL_WIDTH, 0, EGL_HEIGHT, 0, EGL_NONE };
	EGLSurface s;
	int i;
	(void) attr;
	if (!f) f = (EGLSurface (*)(EGLDisplay, EGLConfig, const EGLint *)) real("eglCreatePbufferSurface");
	if (!w || !w->alive) { MOCK_FAIL("eglCreateWindowSurface on a destroyed window"); return EGL_NO_SURFACE; }
	pb[1] = ANativeWindow_getWidth(w);
	pb[3] = ANativeWindow_getHeight(w);
	s = f(dpy, cfg, pb);
	for (i = 0; i < MAX_SURF; i++) if (!surfaces[i].s) { surfaces[i].s = s; surfaces[i].w = w; break; }
	w->surfaces++;
	MOCK_LOG("window surface %dx%d on window %d (window %dx%d)", pb[1], pb[3], w->id, w->w, w->h);
	return s;
}

EGLBoolean eglDestroySurface(EGLDisplay dpy, EGLSurface s)
{
	static EGLBoolean (*f)(EGLDisplay, EGLSurface);
	int i;
	if (!f) f = (EGLBoolean (*)(EGLDisplay, EGLSurface)) real("eglDestroySurface");
	for (i = 0; i < MAX_SURF; i++) {
		if (surfaces[i].s == s) { surfaces[i].w->surfaces--; surfaces[i].s = 0; surfaces[i].w = NULL; }
	}
	return f(dpy, s);
}

static void write_png(const char *name, int w, int h)
{
	char path[1024];
	int y;
	FILE *fp;
	png_structp png;
	png_infop info;
	unsigned char *px = (unsigned char *) malloc((size_t) w * h * 4);
	glReadPixels(0, 0, w, h, GL_RGBA, GL_UNSIGNED_BYTE, px);
	snprintf(path, sizeof(path), "%s/%s.png", out_dir, name);
	fp = fopen(path, "wb");
	if (!fp) { free(px); return; }
	png = png_create_write_struct(PNG_LIBPNG_VER_STRING, NULL, NULL, NULL);
	info = png_create_info_struct(png);
	png_init_io(png, fp);
	png_set_IHDR(png, info, w, h, 8, PNG_COLOR_TYPE_RGBA, PNG_INTERLACE_NONE,
		PNG_COMPRESSION_TYPE_DEFAULT, PNG_FILTER_TYPE_DEFAULT);
	png_write_info(png, info);
	for (y = h - 1; y >= 0; y--) {
		unsigned char *row = px + (size_t) y * w * 4;
		int x;
		for (x = 0; x < w; x++) row[x * 4 + 3] = 255;
		png_write_row(png, row);
	}
	png_write_end(png, NULL);
	png_destroy_write_struct(&png, &info);
	fclose(fp);
	free(px);
	MOCK_LOG("frame %lu: screenshot %s (%dx%d)", frame, path, w, h);
}

/* vsync: swap interval, presentation times and a triple-buffered queue */
static int swap_interval = 1;
static int64_t desired_present = INT64_MIN;
static int64_t shown_prev, shown_last;   /* when the last two frames reach the screen */
#define NSHOWN 4096
static int64_t shown[NSHOWN];            /* ring of display times, for expect_fps */
static unsigned long nshown;

EGLBoolean eglSwapInterval(EGLDisplay dpy, EGLint interval)
{
	static EGLBoolean (*f)(EGLDisplay, EGLint);
	if (!f) f = (EGLBoolean (*)(EGLDisplay, EGLint)) real("eglSwapInterval");
	if (interval != swap_interval) MOCK_LOG("swap interval %d", interval);
	/* Android's window surfaces clamp the interval to 0..1 */
	swap_interval = interval < 0 ? 0 : interval > 1 ? 1 : interval;
	f(dpy, 0); /* the emulation below does the waiting */
	return EGL_TRUE;
}

const char *eglQueryString(EGLDisplay dpy, EGLint name)
{
	static const char *(*f)(EGLDisplay, EGLint);
	static char ext[4096];
	const char *r;
	if (!f) f = (const char *(*)(EGLDisplay, EGLint)) real("eglQueryString");
	r = f(dpy, name);
	if (name != EGL_EXTENSIONS || !r || dpy == EGL_NO_DISPLAY) return r;
	/* Android's EGL loader implements this one for every driver */
	snprintf(ext, sizeof(ext), "%s EGL_ANDROID_presentation_time", r);
	return ext;
}

static EGLBoolean mock_presentation_time(EGLDisplay dpy, EGLSurface s, int64_t t)
{
	int64_t now = mono_ns();
	(void) dpy; (void) s;
	if (t != INT64_MIN && (t < now - 1000000000LL || t > now + 1000000000LL))
		MOCK_FAIL("presentation time %.1f ms from now", (t - now) / 1e6);
	desired_present = t;
	return EGL_TRUE;
}

__eglMustCastToProperFunctionPointerType eglGetProcAddress(const char *name)
{
	static __eglMustCastToProperFunctionPointerType (*f)(const char *);
	if (!strcmp(name, "eglPresentationTimeANDROID"))
		return (__eglMustCastToProperFunctionPointerType) mock_presentation_time;
	if (!f) f = (__eglMustCastToProperFunctionPointerType (*)(const char *)) real("eglGetProcAddress");
	return f(name);
}

/* after a frame is queued: when it reaches the screen, and the wait for a
 * free buffer (one on screen, at most two queued) */
static int64_t present_frame(void)
{
	int64_t now = mono_ns(), vs = (int64_t) (1e9 / display_hz), earliest = now, t, wait;
	if (swap_interval == 0) return 0;
	if (desired_present != INT64_MIN && desired_present > earliest) earliest = desired_present;
	if (shown_last + vs > earliest) earliest = shown_last + vs;
	t = (earliest + vs - 1) / vs * vs;
	shown[nshown++ % NSHOWN] = t;
	wait = shown_prev > now ? shown_prev : 0;
	shown_prev = shown_last;
	shown_last = t;
	return wait;
}

/* frames that reached (or will reach) the screen in the last `ms` */
static void display_stats(int ms, double *fps, double *min_ms, double *max_ms)
{
	int64_t now = mono_ns(), from = now - (int64_t) ms * 1000000LL, prev = 0;
	unsigned long i, n = 0, first = nshown > NSHOWN ? nshown - NSHOWN : 0;
	*min_ms = 1e9; *max_ms = 0;
	pthread_mutex_lock(&frame_mutex);
	for (i = first; i < nshown; i++) {
		int64_t t = shown[i % NSHOWN];
		if (t > from && t <= now) {
			if (prev) {
				double d = (t - prev) / 1e6;
				if (d < *min_ms) *min_ms = d;
				if (d > *max_ms) *max_ms = d;
			}
			prev = t;
			n++;
		}
	}
	pthread_mutex_unlock(&frame_mutex);
	*fps = n * 1000.0 / ms;
	if (n < 2) *min_ms = *max_ms = 0;
}

static int last_fw, last_fh; /* the surface of the last frame */

static void last_frame_size(int *w, int *h)
{
	pthread_mutex_lock(&frame_mutex);
	*w = last_fw;
	*h = last_fh;
	pthread_mutex_unlock(&frame_mutex);
}

extern void s3d_test_anchors_frame(void);
EGLBoolean eglSwapBuffers(EGLDisplay dpy, EGLSurface s)
{
	static EGLBoolean (*f)(EGLDisplay, EGLSurface);
	static EGLBoolean (*q)(EGLDisplay, EGLSurface, EGLint, EGLint *);
	int i;
	ANativeWindow *w = NULL;
	if (!f) f = (EGLBoolean (*)(EGLDisplay, EGLSurface)) real("eglSwapBuffers");
	if (!q) q = (EGLBoolean (*)(EGLDisplay, EGLSurface, EGLint, EGLint *)) real("eglQuerySurface");
	for (i = 0; i < MAX_SURF; i++) if (surfaces[i].s == s) w = surfaces[i].w;
	if (!w) { MOCK_FAIL("eglSwapBuffers on an unknown surface"); return EGL_FALSE; }
	if (!w->alive) MOCK_FAIL("frame %lu rendered into window %d after onNativeWindowDestroyed", frame, w->id);
	pthread_mutex_lock(&frame_mutex);
	if (pending_shot[0]) {
		write_png(pending_shot, ANativeWindow_getWidth(w), ANativeWindow_getHeight(w));
		pending_shot[0] = 0;
	}
	if (pending_option[0]) {
		MOCK_LOG("option %s: %s", pending_option, s3d_test_set_display_option(pending_option) ? "set" : "NOT set");
		pending_option[0] = 0;
	}
	if (pending_fault == 1) {
		MOCK_LOG("a wild store on the game's thread, as a crash would be");
		mock_fault_a(3);
	}
	if (pending_fault == 2) {
		MOCK_LOG("abort() on the game's thread");
		abort();
	}
	if (pending_hang_ms > 0) {
		int ms = pending_hang_ms;
		pending_hang_ms = 0;
		pthread_mutex_unlock(&frame_mutex);
		MOCK_LOG("the game's thread hangs for %d ms", ms);
		usleep((useconds_t) ms * 1000);
		pthread_mutex_lock(&frame_mutex);
	}
	frame++;
	s3d_test_anchors_frame();
	q(dpy, s, EGL_WIDTH, &last_fw);
	q(dpy, s, EGL_HEIGHT, &last_fh);
	{
		static struct timespec last;
		struct timespec now;
		long ms;
		clock_gettime(CLOCK_MONOTONIC, &now);
		ms = (now.tv_sec - last.tv_sec) * 1000 + (now.tv_nsec - last.tv_nsec) / 1000000;
		if (last.tv_sec && ms > 1500) MOCK_LOG("slow frame %lu: %ld ms", frame, ms);
		last = now;
	}
	pthread_cond_broadcast(&frame_cond);
	pthread_mutex_unlock(&frame_mutex);
	if (frame % 500 == 0) MOCK_LOG("frame %lu", frame);
	if (!f(dpy, s)) {
		MOCK_FAIL("eglSwapBuffers failed: 0x%x", eglGetError());
		return EGL_FALSE;
	}
	{
		int64_t until;
		pthread_mutex_lock(&frame_mutex);
		until = present_frame();
		pthread_mutex_unlock(&frame_mutex);
		if (until) {
			struct timespec ts;
			ts.tv_sec = (time_t) (until / 1000000000LL);
			ts.tv_nsec = (long) (until % 1000000000LL);
			clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, &ts, NULL);
		}
	}
	return EGL_TRUE;
}

/* ------------------------------------------------------------------ */
/* the "system": lifecycle and input driven by a script                 */

static ANativeWindow *window;
static AInputQueue *queue;
static int window_ids;
struct ptr { int id; float x, y; };
static struct ptr ptrs[MAXP];
static int nptrs;

static unsigned long current_frame(void)
{
	unsigned long f;
	pthread_mutex_lock(&frame_mutex);
	f = frame;
	pthread_mutex_unlock(&frame_mutex);
	return f;
}

/* wait until the game has rendered frame `target`; a stall is 60 s
 * without any new frame (software rendering can be slow, but it moves) */
static int wait_frame(unsigned long target)
{
	struct timespec ts;
	int ok = 1;
	unsigned long seen;
	pthread_mutex_lock(&frame_mutex);
	seen = frame;
	clock_gettime(CLOCK_REALTIME, &ts);
	ts.tv_sec += 60;
	while (frame < target) {
		if (pthread_cond_timedwait(&frame_cond, &frame_mutex, &ts) == ETIMEDOUT) {
			if (frame == seen) { ok = 0; break; }
			seen = frame;
			clock_gettime(CLOCK_REALTIME, &ts);
			ts.tv_sec += 60;
		}
		if (__atomic_load_n(&finish_requested, __ATOMIC_SEQ_CST)) break;
	}
	pthread_mutex_unlock(&frame_mutex);
	if (!ok) {
		char cmd[1200];
		MOCK_FAIL("stalled: frame %lu not reached (at %lu)", target, frame);
		int k;
		for (k = 0; k < 3; k++) {
			snprintf(cmd, sizeof(cmd), "gdb -p %d -batch -ex 'set pagination off' -ex 'thread apply all bt 40' "
				">> '%s/stall_backtrace.txt' 2>&1; echo ======== >> '%s/stall_backtrace.txt'",
				(int) getpid(), out_dir, out_dir);
			if (system(cmd) != 0) break;
			MOCK_LOG("frame now %lu", current_frame());
			sleep(5);
		}
		MOCK_LOG("thread backtraces written to %s/stall_backtrace.txt", out_dir);
	}
	return ok;
}

/* A named place on the screen (the game's TestAnchors), in window pixels.
 * Waits for it to appear (or, with `gone`, to go away) for up to 90 s as
 * long as frames keep coming. */
extern void s3d_test_anchors_enable(void);
extern void s3d_test_anchors_frame(void);
extern int s3d_test_anchor(const char *name, float *nx, float *ny);
static int find_anchor(const char *name, float *x, float *y, int wait, int gone)
{
	int waited = 0;
	for (;;) {
		float nx = 0, ny = 0;
		int found = s3d_test_anchor(name, &nx, &ny);
		if (gone) found = !found;
		if (found) {
			*x = nx * (float) win_w;
			*y = ny * (float) win_h;
			return 1;
		}
		if (!wait || waited > 90000 || __atomic_load_n(&finish_requested, __ATOMIC_SEQ_CST)) return 0;
		usleep(20000);
		waited += 20;
	}
}

/* sleep, but wake up when the game asks the activity to finish */
static void sleep_ms(int ms)
{
	while (ms > 0 && !__atomic_load_n(&finish_requested, __ATOMIC_SEQ_CST)) {
		usleep(10000);
		ms -= 10;
	}
}

static void send_motion(int action, int index)
{
	AInputEvent *e;
	int i;
	if (!queue) return;
	e = (AInputEvent *) calloc(1, sizeof(AInputEvent));
	e->type = AINPUT_EVENT_TYPE_MOTION;
	e->source = AINPUT_SOURCE_TOUCHSCREEN;
	e->tool = AMOTION_EVENT_TOOL_TYPE_FINGER;
	e->action = action | (index << AMOTION_EVENT_ACTION_POINTER_INDEX_SHIFT);
	e->n = nptrs;
	for (i = 0; i < nptrs; i++) { e->ids[i] = ptrs[i].id; e->xs[i] = ptrs[i].x; e->ys[i] = ptrs[i].y; }
	queue_post(queue, e);
}

static void touch_down(int id, float x, float y)
{
	ptrs[nptrs].id = id; ptrs[nptrs].x = x; ptrs[nptrs].y = y;
	nptrs++;
	send_motion(nptrs == 1 ? AMOTION_EVENT_ACTION_DOWN : AMOTION_EVENT_ACTION_POINTER_DOWN, nptrs - 1);
}

static void touch_move(int id, float x, float y)
{
	int i;
	for (i = 0; i < nptrs; i++) if (ptrs[i].id == id) { ptrs[i].x = x; ptrs[i].y = y; }
	send_motion(AMOTION_EVENT_ACTION_MOVE, 0);
}

static void touch_up(int id)
{
	int i;
	for (i = 0; i < nptrs; i++) {
		if (ptrs[i].id == id) {
			send_motion(nptrs == 1 ? AMOTION_EVENT_ACTION_UP : AMOTION_EVENT_ACTION_POINTER_UP, i);
			ptrs[i] = ptrs[--nptrs];
			return;
		}
	}
}

static void send_key(int code, int action)
{
	AInputEvent *e;
	if (!queue) return;
	e = (AInputEvent *) calloc(1, sizeof(AInputEvent));
	e->type = AINPUT_EVENT_TYPE_KEY;
	e->source = AINPUT_SOURCE_KEYBOARD;
	e->keycode = code;
	e->action = action;
	queue_post(queue, e);
}

static int last_window_w, last_window_h; /* what NativeActivity saw at creation */

static void content_rect_changed(void)
{
	ARect r = { 0, 0, win_w, win_h };
	if (!callbacks.onContentRectChanged) return;
	MOCK_LOG("-> onContentRectChanged (%dx%d)", win_w, win_h);
	callbacks.onContentRectChanged(&activity, &r);
}

static void window_create(void)
{
	window = (ANativeWindow *) calloc(1, sizeof(ANativeWindow));
	window->w = win_w; window->h = win_h; window->alive = 1; window->id = ++window_ids;
	MOCK_LOG("-> onNativeWindowCreated (window %d, %dx%d)", window->id, win_w, win_h);
	callbacks.onNativeWindowCreated(&activity, window);
	last_window_w = ANativeWindow_getWidth(window);
	last_window_h = ANativeWindow_getHeight(window);
	content_rect_changed();
}

/* The phone turned a quarter: onConfigurationChanged, then the window's
 * new size, then a layout.  Like NativeActivity, onNativeWindowResized is
 * only called when ANativeWindow_getWidth/Height() change - which they do
 * not while the app has a buffer size set (the case that needs the other
 * signals). */
static void rotate(void)
{
	int t = win_w, l = cut_insets[0], tp = cut_insets[1], r = cut_insets[2], b = cut_insets[3];
	int c0 = corner_r[0], c1 = corner_r[1], c2 = corner_r[2], c3 = corner_r[3];
	win_w = win_h;
	win_h = t;
	mock_rotation = (mock_rotation + 1) & 3;
	if (win_w > win_h) {
		cut_insets[0] = tp; cut_insets[1] = r; cut_insets[2] = b; cut_insets[3] = l;
		corner_r[0] = c1; corner_r[1] = c2; corner_r[2] = c3; corner_r[3] = c0;
	} else {
		cut_insets[0] = b; cut_insets[1] = l; cut_insets[2] = tp; cut_insets[3] = r;
		corner_r[0] = c3; corner_r[1] = c0; corner_r[2] = c1; corner_r[3] = c2;
	}
	MOCK_LOG("-> onConfigurationChanged (turning to %dx%d)", win_w, win_h);
	if (callbacks.onConfigurationChanged) callbacks.onConfigurationChanged(&activity);
	sleep_ms(40);
	if (!window) return;
	window->w = win_w;
	window->h = win_h;
	if (getenv("S3D_TEST_NO_WINDOW_RESIZED"))
		MOCK_LOG("   (no onNativeWindowResized: S3D_TEST_NO_WINDOW_RESIZED)");
	else if (ANativeWindow_getWidth(window) != last_window_w || ANativeWindow_getHeight(window) != last_window_h) {
		last_window_w = ANativeWindow_getWidth(window);
		last_window_h = ANativeWindow_getHeight(window);
		MOCK_LOG("-> onNativeWindowResized (%dx%d)", win_w, win_h);
		if (callbacks.onNativeWindowResized) callbacks.onNativeWindowResized(&activity, window);
	} else MOCK_LOG("   (no onNativeWindowResized: the window still reports %dx%d)", last_window_w, last_window_h);
	sleep_ms(10);
	content_rect_changed();
}

static void window_destroy(void)
{
	struct timespec t0, t1;
	if (!window) return;
	MOCK_LOG("-> onNativeWindowDestroyed (window %d)", window->id);
	clock_gettime(CLOCK_MONOTONIC, &t0);
	callbacks.onNativeWindowDestroyed(&activity, window);
	clock_gettime(CLOCK_MONOTONIC, &t1);
	if (window->surfaces) MOCK_FAIL("onNativeWindowDestroyed returned while an EGL surface still uses the window");
	MOCK_LOG("   returned after %ld ms", (long) ((t1.tv_sec - t0.tv_sec) * 1000 + (t1.tv_nsec - t0.tv_nsec) / 1000000));
	window->alive = 0;  /* kept allocated so that misuse is reported, not a crash */
	window = NULL;
}

static int foreground = 1;

static void go_background(void)
{
	if (!foreground) return;
	foreground = 0;
	MOCK_LOG("-> onPause"); callbacks.onPause(&activity);
	MOCK_LOG("-> onWindowFocusChanged(0)"); callbacks.onWindowFocusChanged(&activity, 0);
	window_destroy();
	MOCK_LOG("-> onStop"); callbacks.onStop(&activity);
}

static void go_foreground(void)
{
	if (foreground) return;
	foreground = 1;
	MOCK_LOG("-> onStart"); callbacks.onStart(&activity);
	MOCK_LOG("-> onResume"); callbacks.onResume(&activity);
	window_create();
	MOCK_LOG("-> onWindowFocusChanged(1)"); callbacks.onWindowFocusChanged(&activity, 1);
}

static void report(void)
{
	MOCK_LOG("frames rendered: %lu, input events finished: %d (%d handled)", current_frame(),
		queue ? queue->finished : 0, queue ? queue->handled : 0);
	MOCK_LOG("window flags 0x%x, systemUiVisibility 0x%x, cutout mode %d, soft keyboard %s",
		window_flags, immersive_flags, cutout_mode, soft_input_shown ? "shown" : "hidden");
	if (!(window_flags & AWINDOW_FLAG_KEEP_SCREEN_ON)) MOCK_FAIL("screen may turn off while playing");
	if (immersive_flags < 0 || !(immersive_flags & 0x1000)) MOCK_FAIL("immersive mode not requested");
	if (activity.sdkVersion >= 28 && cutout_mode != 1) MOCK_FAIL("display cutout area not used");
	dprintf(log_fd, "[mock] RESULT: %s (%d error(s))\n", failures ? "FAIL" : "OK", failures);
}

/* the system destroys the activity (finish() or the user swiping it away) */
static void destroy_activity(const char *why)
{
	MOCK_LOG("destroying the activity: %s", why);
	go_background();
	if (queue) {
		MOCK_LOG("-> onInputQueueDestroyed");
		callbacks.onInputQueueDestroyed(&activity, queue);
		if (queue->attached) MOCK_FAIL("input queue still attached after onInputQueueDestroyed");
	}
	report();
	MOCK_LOG("-> onDestroy (the backend should end the process)");
	callbacks.onDestroy(&activity);
	activity_destroyed = 1;
	MOCK_FAIL("onDestroy returned: the game thread may still be running");
	sleep(2);
	report();
	exit(1);
}

/* ------------------------------------------------------------------ */
/* the UI thread's tasks and the keyboard                               */

static void ui_post_call(mobj *proxy, const char *method, mobj *arg)
{
	int full;
	pthread_mutex_lock(&ui_task_lock);
	full = ui_task_count >= UI_TASKS;
	if (!full) {
		ui_tasks[ui_task_count] = proxy;
		snprintf(ui_task_method[ui_task_count], sizeof(ui_task_method[0]), "%s", method);
		ui_task_arg[ui_task_count] = arg;
		ui_task_count++;
	}
	pthread_mutex_unlock(&ui_task_lock);
	/* (answers to questions that are asked every second may be dropped
	 * while the UI thread is busy; a Runnable may not) */
	if (full && !strcmp(method, "run")) MOCK_FAIL("too many Runnables waiting for the UI thread");
}

static void ui_post(mobj *runnable)
{
	if (!runnable || runnable->kind != MO_PROXY) { MOCK_FAIL("a Runnable that is no Proxy of a NativeHandler"); return; }
	ui_post_call(runnable, "run", NULL);
}

/* runs what was posted to the UI thread (the script thread) */
static void ui_run_tasks(void)
{
	typedef jobject (*invoke_fn)(JNIEnv *, jobject, jobject, jobject, jobjectArray);
	for (;;) {
		mobj *r, *m, *arg, *args = NULL;
		char method[40];
		pthread_mutex_lock(&ui_task_lock);
		if (!ui_task_count) { pthread_mutex_unlock(&ui_task_lock); return; }
		r = ui_tasks[0];
		arg = ui_task_arg[0];
		memcpy(method, ui_task_method[0], sizeof(method));
		--ui_task_count;
		memmove(ui_tasks, ui_tasks + 1, (size_t) ui_task_count * sizeof(ui_tasks[0]));
		memmove(ui_task_arg, ui_task_arg + 1, (size_t) ui_task_count * sizeof(ui_task_arg[0]));
		memmove(ui_task_method, ui_task_method + 1, (size_t) ui_task_count * sizeof(ui_task_method[0]));
		pthread_mutex_unlock(&ui_task_lock);
		if (!handler_invoke_fn) { MOCK_FAIL("a Runnable but no NativeHandler.invoke"); continue; }
		m = mo_new(MO_METHOD);
		snprintf(m->name, sizeof(m->name), "%s", method);
		if (strcmp(method, "run")) {
			/* (a listener's method: its one argument, which may be null) */
			args = mo_new(MO_ARRAY);
			args->items[0] = arg;
			args->nitems = 1;
		}
		((invoke_fn) handler_invoke_fn)(&jni_env, (jobject) r->items[0], (jobject) r, (jobject) m, (jobjectArray) args);
	}
}

/* the keyboard came up for the text view: it asks for its connection */
static void ime_connect(JNIEnv *e)
{
	typedef jboolean (*bool_fn)(JNIEnv *, jobject);
	typedef jobject (*conn_fn)(JNIEnv *, jobject, jobject);
	mobj *info;
	if (!ime.is_editor || !ime.create_connection) { MOCK_FAIL("the text view has no native methods"); return; }
	if (!((bool_fn) ime.is_editor)(e, (jobject) ime.view)) MOCK_FAIL("the text view says it is no text editor");
	info = mo_new(MO_FILTER); /* (any object: EditorInfo's fields are set through SetIntField) */
	ime.conn = mo(((conn_fn) ime.create_connection)(e, (jobject) ime.view, (jobject) info));
	if (!ime.conn || ime.conn->kind != MO_TEXTCONN) MOCK_FAIL("onCreateInputConnection gave no NativeInputConnection");
	MOCK_LOG("input connection made (inputType 0x%x, imeOptions 0x%x)", ime.input_type, ime.ime_options);
	if ((ime.input_type & 0xF) != 1) MOCK_FAIL("the text view is no text field");
}

/* what the keyboard does: ime_commit / ime_compose <text>, ime_delete <n>,
 * ime_key <keycode>, ime_done */
static void ime_command(const char *cmd, const char *arg)
{
	typedef jboolean (*text_fn)(JNIEnv *, jobject, jobject, jint);
	typedef jboolean (*void_fn)(JNIEnv *, jobject);
	typedef jboolean (*int2_fn)(JNIEnv *, jobject, jint, jint);
	typedef jboolean (*obj_fn)(JNIEnv *, jobject, jobject);
	typedef jboolean (*int_fn)(JNIEnv *, jobject, jint);
	JNIEnv *e = &jni_env;
	jboolean ok = JNI_FALSE;
	ui_run_tasks();
	if (!soft_input_shown || !ime.conn) { MOCK_FAIL("%s: the keyboard is not up", cmd); return; }
	if (!strcmp(cmd, "ime_commit")) ok = ((text_fn) ime.commit)(e, (jobject) ime.conn, (jobject) jni_NewStringUTF(e, arg), 1);
	else if (!strcmp(cmd, "ime_compose")) ok = ((text_fn) ime.compose)(e, (jobject) ime.conn, (jobject) jni_NewStringUTF(e, arg), 1);
	else if (!strcmp(cmd, "ime_finish")) ok = ((void_fn) ime.finish)(e, (jobject) ime.conn);
	else if (!strcmp(cmd, "ime_delete")) ok = ((int2_fn) ime.del)(e, (jobject) ime.conn, atoi(arg), 0);
	else if (!strcmp(cmd, "ime_key")) {
		int pass;
		ok = JNI_TRUE;
		for (pass = 0; pass < 2; pass++) {
			mobj *k = mo_new(MO_KEYEVENT);
			k->fd = atoi(arg);
			k->len = pass; /* ACTION_DOWN, ACTION_UP */
			ok = ((obj_fn) ime.key)(e, (jobject) ime.conn, (jobject) k) && ok;
		}
	} else if (!strcmp(cmd, "ime_done")) ok = ((int_fn) ime.action)(e, (jobject) ime.conn, 6);
	if (!ok) MOCK_FAIL("%s %s: the connection said no", cmd, arg);
	else MOCK_LOG("keyboard: %s %s", cmd, arg);
	ui_run_tasks();
}

/*
 * Script lines:  <when> <command> [args]
 *   <when> = a frame number (wait until the game rendered it) or +<ms>
 *            (wait that long after the previous line; frames stop while
 *            the activity is in the background)
 * commands (coordinates in window pixels):
 *   tap x y | down id x y | move id x y | up id | drag id x0 y0 x1 y1 frames
 *   key <android keycode> | shot <name> | background | foreground
 *   resize w h | destroy | expect_still (no frames since the last line)
 *   rotate (the phone turned a quarter) | flip (turned a half: nothing
 *   reports it but the display's rotation) | follow_orientation (turn if the
 *   game asked for the other shape) | expect_orientation <value>
 *   expect_size w h (the size of the game's last frame)
 *   expect_fps lo hi [ms] | expect_steady [ms] | expect_display hz
 *   power_save 0|1 | thermal <PowerManager status> | game_mode <mode>
 *   the on-screen keyboard: ime_commit <text> | ime_compose <text> |
 *   ime_finish | ime_delete <n> | ime_key <keycode> | ime_done |
 *   expect_keyboard 0|1
 */
static void run_script(const char *path)
{
	FILE *f = fopen(path, "r");
	char line[512];
	unsigned long mark = 0;
	if (!f) { perror(path); return; }
	while (fgets(line, sizeof(line), f)) {
		char when[32], cmd[32];
		float a[6] = { 0 };
		int n;
		if (line[0] == '#' || sscanf(line, "%31s %31s", when, cmd) != 2) continue;
		if (__atomic_load_n(&finish_requested, __ATOMIC_SEQ_CST)) break;
		if (when[0] == '+') sleep_ms(atoi(when + 1));
		else if (!wait_frame(strtoul(when, NULL, 10))) break;
		if (__atomic_load_n(&finish_requested, __ATOMIC_SEQ_CST)) break;
		n = sscanf(line, "%*s %*s %f %f %f %f %f %f", &a[0], &a[1], &a[2], &a[3], &a[4], &a[5]);
		ui_run_tasks();
		if (!strncmp(cmd, "ime_", 4)) {
			char arg[256] = "";
			const char *p = strstr(line, cmd) + strlen(cmd);
			while (*p == ' ' || *p == '\t') p++;
			snprintf(arg, sizeof(arg), "%s", p);
			arg[strcspn(arg, "\r\n")] = 0;
			ime_command(cmd, arg);
		} else if (!strcmp(cmd, "expect_keyboard")) {
			if (soft_input_shown != (int) a[0]) MOCK_FAIL("keyboard %s, expected %s",
				soft_input_shown ? "shown" : "hidden", a[0] ? "shown" : "hidden");
			else MOCK_LOG("keyboard %s (good)", soft_input_shown ? "shown" : "hidden");
		} else if (!strcmp(cmd, "tapa") || !strcmp(cmd, "waita") || !strcmp(cmd, "trya") ||
			!strcmp(cmd, "gonea") || !strcmp(cmd, "draga")) {
			/* a named place on the screen (the game's TestAnchors):
			 * tapa <name> waits for it and taps it, waita <name> waits,
			 * trya <name> taps it if it is there, gonea <name> waits until it
			 * is gone, draga <dx> <dy> <frames> <name> drags from it */
			char name[96] = "";
			const char *p = strstr(line, cmd) + strlen(cmd);
			float x = 0, y = 0, dx = 0, dy = 0;
			int steps = 1, found;
			if (!strcmp(cmd, "draga")) {
				int used = 0;
				sscanf(p, "%f %f %d %n", &dx, &dy, &steps, &used);
				p += used;
				if (steps < 1) steps = 1;
			}
			while (*p == ' ' || *p == '\t') p++;
			snprintf(name, sizeof(name), "%s", p);
			name[strcspn(name, "\r\n")] = 0;
			while (name[0] && name[strlen(name) - 1] == ' ') name[strlen(name) - 1] = 0;
			found = find_anchor(name, &x, &y, !strcmp(cmd, "trya") ? 0 : 1, !strcmp(cmd, "gonea"));
			if (!found) {
				if (!strcmp(cmd, "trya")) MOCK_LOG("no '%s' (fine)", name);
				else MOCK_FAIL("'%s' %s", name, !strcmp(cmd, "gonea") ? "did not go away" : "did not appear");
			} else if (!strcmp(cmd, "gonea")) {
				MOCK_LOG("'%s' gone", name);
			} else {
				MOCK_LOG("'%s' at %.0f,%.0f", name, x, y);
				if (!strcmp(cmd, "tapa") || !strcmp(cmd, "trya")) {
					unsigned long f0 = current_frame();
					touch_down(0, x, y);
					wait_frame(f0 + 2);
					touch_up(0);
				} else if (!strcmp(cmd, "draga")) {
					int i;
					unsigned long f0 = current_frame();
					touch_down(0, x, y);
					for (i = 1; i <= steps; i++) {
						wait_frame(f0 + (unsigned long) i);
						touch_move(0, x + dx * (float) i / (float) steps, y + dy * (float) i / (float) steps);
					}
					wait_frame(f0 + (unsigned long) steps + 1);
					touch_up(0);
				}
			}
		} else if (!strcmp(cmd, "tap")) {
			unsigned long f0 = current_frame();
			touch_down(0, a[0], a[1]);
			wait_frame(f0 + 2);
			touch_up(0);
		} else if (!strcmp(cmd, "down")) touch_down((int) a[0], a[1], a[2]);
		else if (!strcmp(cmd, "move")) touch_move((int) a[0], a[1], a[2]);
		else if (!strcmp(cmd, "up")) touch_up((int) a[0]);
		else if (!strcmp(cmd, "drag") && n == 6) {
			int i, steps = (int) a[5], id = (int) a[0];
			unsigned long f0 = current_frame();
			touch_down(id, a[1], a[2]);
			for (i = 1; i <= steps; i++) {
				wait_frame(f0 + (unsigned long) i);
				touch_move(id, a[1] + (a[3] - a[1]) * i / steps, a[2] + (a[4] - a[2]) * i / steps);
			}
			wait_frame(f0 + (unsigned long) steps + 1);
			touch_up(id);
		} else if (!strcmp(cmd, "key")) {
			unsigned long f0 = current_frame();
			send_key((int) a[0], AKEY_EVENT_ACTION_DOWN);
			wait_frame(f0 + 2);
			send_key((int) a[0], AKEY_EVENT_ACTION_UP);
		} else if (!strcmp(cmd, "shot")) {
			char name[64];
			sscanf(line, "%*s %*s %63s", name);
			pthread_mutex_lock(&frame_mutex);
			snprintf(pending_shot, sizeof(pending_shot), "%s", name);
			pthread_mutex_unlock(&frame_mutex);
		} else if (!strcmp(cmd, "option")) {
			/* option <name> <value>: as in the headless backend's scripts -
			 * the rest of the line goes to the game, which says whether it
			 * took (the log has "option ...: set" or "NOT set") */
			const char *rest = line;
			unsigned long f0 = current_frame();
			int words = 0;
			while (*rest && words < 2) {
				while (*rest == ' ' || *rest == '\t') rest++;
				while (*rest && *rest != ' ' && *rest != '\t') rest++;
				words++;
			}
			while (*rest == ' ' || *rest == '\t') rest++;
			pthread_mutex_lock(&frame_mutex);
			snprintf(pending_option, sizeof(pending_option), "%s", rest);
			{
				size_t len = strlen(pending_option);
				while (len > 0 && (pending_option[len - 1] == '\n' || pending_option[len - 1] == '\r' ||
					pending_option[len - 1] == ' ')) pending_option[--len] = 0;
			}
			pthread_mutex_unlock(&frame_mutex);
			wait_frame(f0 + 2);
		} else if (!strcmp(cmd, "crash") || !strcmp(cmd, "abort")) {
			/* the game dies of a fault on its own thread; the script ends here */
			pthread_mutex_lock(&frame_mutex);
			pending_fault = !strcmp(cmd, "crash") ? 1 : 2;
			pthread_mutex_unlock(&frame_mutex);
			sleep(20);
			MOCK_FAIL("the process outlived its crash");
		} else if (!strcmp(cmd, "die")) {
			/* killed without a word, as the system does for memory */
			MOCK_LOG("killed");
			kill(getpid(), SIGKILL);
		} else if (!strcmp(cmd, "hang")) {
			pthread_mutex_lock(&frame_mutex);
			pending_hang_ms = (int) a[0];
			pthread_mutex_unlock(&frame_mutex);
		} else if (!strcmp(cmd, "expect_started")) {
			/* expect_started <n>: startActivity() was called n times (links, the share sheet) */
			if (url_opened != (int) a[0]) MOCK_FAIL("startActivity was called %d times, not %d", url_opened, (int) a[0]);
			else MOCK_LOG("startActivity was called %d times", url_opened);
		} else if (!strcmp(cmd, "background")) {
			go_background();
		} else if (!strcmp(cmd, "foreground")) {
			go_foreground();
		} else if (!strcmp(cmd, "resize")) {
			win_w = (int) a[0]; win_h = (int) a[1];
			if (window) {
				window->w = win_w; window->h = win_h;
				MOCK_LOG("-> onNativeWindowResized (%dx%d)", win_w, win_h);
				if (callbacks.onNativeWindowResized) callbacks.onNativeWindowResized(&activity, window);
				else MOCK_FAIL("onNativeWindowResized not handled");
			}
		} else if (!strcmp(cmd, "rotate")) {
			rotate();
		} else if (!strcmp(cmd, "flip")) {
			/* turned a half: same size, no callbacks at all, the cutout on
			 * the other side */
			int t;
			t = cut_insets[0]; cut_insets[0] = cut_insets[2]; cut_insets[2] = t;
			t = cut_insets[1]; cut_insets[1] = cut_insets[3]; cut_insets[3] = t;
			t = corner_r[0]; corner_r[0] = corner_r[2]; corner_r[2] = t;
			t = corner_r[1]; corner_r[1] = corner_r[3]; corner_r[3] = t;
			mock_rotation = (mock_rotation + 2) & 3;
			MOCK_LOG("turned upside down (rotation %d, cutout %d %d %d %d)", mock_rotation,
				cut_insets[0], cut_insets[1], cut_insets[2], cut_insets[3]);
		} else if (!strcmp(cmd, "follow_orientation")) {
			/* SENSOR_LANDSCAPE / SENSOR_PORTRAIT: the system turns the screen */
			if ((requested_orientation == 6 && win_h > win_w) || (requested_orientation == 7 && win_w > win_h)) rotate();
			else MOCK_LOG("orientation %d needs no turn at %dx%d", requested_orientation, win_w, win_h);
		} else if (!strcmp(cmd, "expect_orientation")) {
			if (requested_orientation != (int) a[0])
				MOCK_FAIL("requested orientation %d, expected %d", requested_orientation, (int) a[0]);
			else MOCK_LOG("requested orientation %d (good)", requested_orientation);
		} else if (!strcmp(cmd, "expect_size")) {
			int fw, fh;
			last_frame_size(&fw, &fh);
			if (fw != (int) a[0] || fh != (int) a[1])
				MOCK_FAIL("the game draws %dx%d, expected %dx%d", fw, fh, (int) a[0], (int) a[1]);
			else MOCK_LOG("the game draws %dx%d (good)", fw, fh);
		} else if (!strcmp(cmd, "expect_fps")) {
			/* expect_fps lo hi [ms]: frames that reached the screen lately */
			double fps, mn, mx;
			int ms = n >= 3 && a[2] > 0 ? (int) a[2] : 2000;
			display_stats(ms, &fps, &mn, &mx);
			if (fps < a[0] || fps > a[1])
				MOCK_FAIL("display showed %.1f fps over %d ms, expected %.0f..%.0f (frame gaps %.1f..%.1f ms)",
					fps, ms, a[0], a[1], mn, mx);
			else MOCK_LOG("display showed %.1f fps over %d ms (frame gaps %.1f..%.1f ms, display %.0f Hz)",
				fps, ms, mn, mx, display_hz);
		} else if (!strcmp(cmd, "expect_steady")) {
			/* expect_steady [ms]: every frame stayed on screen equally long */
			double fps, mn, mx;
			int ms = n >= 1 && a[0] > 0 ? (int) a[0] : 2000;
			display_stats(ms, &fps, &mn, &mx);
			if (mx - mn > 1.0) MOCK_FAIL("judder: frame gaps %.1f..%.1f ms over %d ms (%.1f fps)", mn, mx, ms, fps);
			else MOCK_LOG("steady: frame gaps %.1f..%.1f ms over %d ms (%.1f fps)", mn, mx, ms, fps);
		} else if (!strcmp(cmd, "expect_display")) {
			if (fabsf(display_hz - a[0]) > 0.5f) MOCK_FAIL("display at %.0f Hz, expected %.0f", display_hz, a[0]);
			else MOCK_LOG("display at %.0f Hz (good)", display_hz);
		} else if (!strcmp(cmd, "power_save")) {
			power_save = (int) a[0];
			MOCK_LOG("Battery Saver %s", power_save ? "on" : "off");
		} else if (!strcmp(cmd, "thermal")) {
			thermal_status = (int) a[0];
			MOCK_LOG("thermal status %d", thermal_status);
		} else if (!strcmp(cmd, "game_mode")) {
			game_mode = (int) a[0];
			MOCK_LOG("game mode %d", game_mode);
		} else if (!strcmp(cmd, "expect_still")) {
			if (current_frame() != mark) MOCK_FAIL("%lu frames rendered while in the background", current_frame() - mark);
			else MOCK_LOG("no frames rendered in the background (good)");
		} else if (!strcmp(cmd, "destroy")) {
			destroy_activity("by the script");
		} else {
			MOCK_LOG("unknown command %s", cmd);
		}
		mark = current_frame();
	}
	fclose(f);
}

int main(void)
{
	const char *s;
	static char internal[4096]; /* (realpath() wants PATH_MAX) */
	ui_thread = pthread_self();
	setvbuf(stderr, NULL, _IONBF, 0);
	log_fd = dup(2);
	setenv("EGL_PLATFORM", "surfaceless", 0);
	setenv("LIBGL_NOBANNER", "0", 0);
	if ((s = getenv("S3D_TEST_SIZE")) != NULL) sscanf(s, "%dx%d", &win_w, &win_h);
	if ((s = getenv("S3D_TEST_INSETS")) != NULL)
		sscanf(s, "%d,%d,%d,%d", &cut_insets[0], &cut_insets[1], &cut_insets[2], &cut_insets[3]);
	if ((s = getenv("S3D_TEST_CORNERS")) != NULL)
		sscanf(s, "%d,%d,%d,%d", &corner_r[0], &corner_r[1], &corner_r[2], &corner_r[3]);
	if ((s = getenv("S3D_TEST_DPI")) != NULL) mock_density = atoi(s);
	if ((s = getenv("S3D_TEST_OUT")) != NULL) out_dir = s;
	s3d_test_anchors_enable();
	s = getenv("S3D_TEST_APK");
	if (!s) { fprintf(stderr, "S3D_TEST_APK not set\n"); return 2; }
	apk_open(s);
	s = getenv("S3D_TEST_HOME");
	if (!s || !realpath(s, internal)) { fprintf(stderr, "S3D_TEST_HOME must exist\n"); return 2; }
	jni_init();
	{
		/* (the "system" remembers the process before this one) */
		char path[4200], text[4096];
		FILE *f;
		snprintf(path, sizeof(path), "%s/lastrun.txt", internal);
		f = fopen(path, "r");
		if (f) {
			size_t n = fread(text, 1, sizeof(text) - 1, f);
			char *q;
			text[n] = 0;
			fclose(f);
			q = strstr(text, "\npid: ");
			if (q) last_pid = atoi(q + 6);
		}
	}

	activity.callbacks = &callbacks;
	activity.vm = &jvm;
	activity.env = &jni_env;
	activity.clazz = (jobject) intern("object", "NativeActivity", NULL);
	activity.internalDataPath = internal;
	activity.externalDataPath = internal;
	s = getenv("S3D_TEST_SDK");
	activity.sdkVersion = s ? atoi(s) : 34;
	mock_sdk = activity.sdkVersion;
	if ((s = getenv("S3D_TEST_REFRESH")) != NULL) {
		char *end;
		nmodes = 0;
		while (*s && nmodes < 8) {
			float hz = strtof(s, &end);
			if (end == s) break;
			if (hz >= 20.0f) modes[nmodes++] = hz;
			s = *end == ',' ? end + 1 : end;
		}
		if (nmodes == 0) { modes[0] = 60.0f; nmodes = 1; }
	}
	choose_mode(0.0f);
	activity.assetManager = &asset_manager;

	MOCK_LOG("-> ANativeActivity_onCreate (API %d, %dx%d, %d dpi)", activity.sdkVersion, win_w, win_h, mock_density);
	ANativeActivity_onCreate(&activity, NULL, 0);
	MOCK_LOG("-> onStart"); callbacks.onStart(&activity);
	MOCK_LOG("-> onResume"); callbacks.onResume(&activity);
	queue = queue_new();
	MOCK_LOG("-> onInputQueueCreated"); callbacks.onInputQueueCreated(&activity, queue);
	if (!queue->attached) MOCK_FAIL("input queue not attached after onInputQueueCreated");
	window_create();
	MOCK_LOG("-> onWindowFocusChanged(1)"); callbacks.onWindowFocusChanged(&activity, 1);

	if ((s = getenv("S3D_TEST_SCRIPT")) != NULL) run_script(s);

	/* the game asked to finish, or the script ended: let the system destroy
	 * the activity like Android would */
	for (;;) {
		if (__atomic_load_n(&finish_requested, __ATOMIC_SEQ_CST)) destroy_activity("the game called ANativeActivity_finish");
		if (!getenv("S3D_TEST_KEEP_RUNNING")) destroy_activity("end of script");
		usleep(10000);
	}
	return 0;
}
