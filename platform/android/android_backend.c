/*
 * Android backend for the Scorched3D mobile port (NativeActivity, no Java).
 *
 *  - The activity callbacks run on the UI thread and post commands to the
 *    game thread through a pipe (the same design as the NDK's
 *    android_native_app_glue, written from scratch so the APK needs no
 *    Java code at all).
 *  - The game thread owns EGL (GLES2 context for gl4es), reads the input
 *    queue and turns touches/keys/mice into s3dp_events for the SDL driver.
 *  - On first launch the game data is extracted from the APK assets into
 *    internal storage, with a progress bar.
 *  - stdout/stderr are forwarded to logcat (tag "Scorched3D").
 *
 * Released under the GPL v2 or later, like Scorched3D.
 */
#include "android_net.h"
#include "s3d_platform.h"

#include <android/asset_manager.h>
#include <android/configuration.h>
#include <android/input.h>
#include <android/keycodes.h>
#include <android/log.h>
#include <android/looper.h>
#include <android/native_activity.h>
#include <android/native_window.h>
#include <android/window.h>
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GL/gl.h>
#define AL_ALEXT_PROTOTYPES
#include <AL/alc.h>
#include <AL/alext.h>
#include <gl4esinit.h>
#include <jni.h>

#include <dlfcn.h>
#include <errno.h>
#include <stdint.h>
#include <fcntl.h>
#include <math.h>
#include <pthread.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/ucontext.h>
#include <time.h>
#include <unistd.h>

#define TAG "Scorched3D"
#define LOGI(...) __android_log_print(ANDROID_LOG_INFO, TAG, __VA_ARGS__)
#define LOGW(...) __android_log_print(ANDROID_LOG_WARN, TAG, __VA_ARGS__)
#define LOGE(...) __android_log_print(ANDROID_LOG_ERROR, TAG, __VA_ARGS__)

extern int s3d_game_main(int argc, char *argv[]);
static int mkdirs(const char *path);
static void diag_init(const char *dir);
static void diag_thread(void);
static void diag_phase(const char *phase);
static void diag_frame(void);
static void diag_end(const char *how);
static int jni_check(JNIEnv *env);
static JNIEnv *game_thread_env(void);

enum {
	CMD_INPUT_CHANGED, CMD_INIT_WINDOW, CMD_TERM_WINDOW, CMD_WINDOW_RESIZED,
	CMD_GAINED_FOCUS, CMD_LOST_FOCUS, CMD_CONFIG_CHANGED, CMD_LOW_MEMORY,
	CMD_START, CMD_RESUME, CMD_PAUSE, CMD_STOP, CMD_DESTROY
};
enum { LOOPER_ID_MAIN = 1, LOOPER_ID_INPUT = 2 };

#define EVQ_SIZE 512

static struct {
	ANativeActivity *activity;
	pthread_mutex_t mutex;
	pthread_cond_t cond;
	int msgread, msgwrite;
	pthread_t thread;
	int thread_started;

	/* shared with the UI thread (guarded by mutex) */
	ANativeWindow *window, *pending_window;
	AInputQueue *input_queue, *pending_input_queue;
	int destroy_requested;
	int game_finished;       /* s3d_game_main() has returned */
	int activity_destroyed;  /* onDestroy ran: app.activity must not be used */

	/* game thread only */
	ALooper *looper;
	int resumed, focused, has_window;
	EGLDisplay dpy;
	EGLConfig config;
	EGLContext ctx;
	EGLSurface surface;
	int gl_ready;
	int phys_w, phys_h;   /* the window in pixels (the screen, as it is turned now) */
	int win_w, win_h;     /* current window size, the space touches arrive in */
	int buf_w, buf_h;     /* render buffer size */
	unsigned int resize_watch_until, resize_watch_last; /* see watch_window_size() */
	int audio_paused;
	float to_buf_x, to_buf_y;
	float dpi;
	int mouse_buttons;
	s3dp_event evq[EVQ_SIZE];
	int evq_head, evq_tail;
	struct timespec t0;
	char internal_path[512];
	char game_dir[600];
} app;

/* frame pacing and power state (game thread; see "frame pacing" below) */
typedef int32_t (*pfn_set_frame_rate)(ANativeWindow *, float, int8_t);
typedef int32_t (*pfn_set_frame_rate_strategy)(ANativeWindow *, float, int8_t, int8_t);
typedef EGLBoolean (*pfn_presentation_time)(EGLDisplay, EGLSurface, EGLnsecsANDROID);

static struct {
	int requested;            /* what the game asks for; 0 = the display's rate */
	int cap;                  /* the system's limit; 0 = none */
	int effective;            /* what is aimed for */
	float refresh;            /* display refresh rate, Hz */
	int64_t vsync_ns;
	int interval;             /* display refreshes per frame */
	int64_t period_ns;        /* > 0: wait between frames */
	int64_t frame_start_ns;   /* cadence point of the frame being drawn */
	int64_t render_ns;        /* drawing time estimate: quick up, slow down */
	int late_slot;            /* frames take too long for the usual slot */
	int64_t display_check_ns, power_check_ns, stats_ns;
	int dirty;
	float voted;              /* last ANativeWindow_setFrameRate() value */
	ANativeWindow *voted_window;
	int stamped;              /* the last frame carried a presentation time */
	int screen_on;
	unsigned int last_input_ms;
	pfn_set_frame_rate set_frame_rate;
	pfn_set_frame_rate_strategy set_frame_rate_strategy;
	pfn_presentation_time presentation_time;
	int jni_done;
	jobject display, power, game;          /* global references */
	jmethodID refresh_rate, power_save, game_mode;
	jmethodID rotation_m;                  /* Display.getRotation() (Android 9+: cutouts) */
	int rotation, cutout_checks;
	unsigned int frames;                   /* statistics for the log */
	int64_t waited_ns;
} pace = {
	.requested = 60, .effective = -1, .refresh = 60.0f, .vsync_ns = 16666667, .interval = 1,
	.dirty = 1, .voted = -1.0f, .screen_on = 1, .rotation = -1
};

static int64_t mono_ns(void)
{
	struct timespec t;
	clock_gettime(CLOCK_MONOTONIC, &t);
	return (int64_t) t.tv_sec * 1000000000LL + t.tv_nsec;
}

/* ------------------------------------------------------------------ */
/* logging: forward stdout/stderr to logcat                            */

static void *log_thread(void *arg)
{
	int fd = (int) (intptr_t) arg;
	char buf[1024];
	size_t len = 0;
	ssize_t n;
	while ((n = read(fd, buf + len, sizeof(buf) - 1 - len)) > 0) {
		char *start = buf, *nl;
		len += (size_t) n;
		buf[len] = 0;
		while ((nl = strchr(start, '\n')) != NULL) {
			*nl = 0;
			__android_log_write(ANDROID_LOG_INFO, TAG, start);
			start = nl + 1;
		}
		len = strlen(start);
		memmove(buf, start, len);
		if (len >= sizeof(buf) - 1) { __android_log_write(ANDROID_LOG_INFO, TAG, buf); len = 0; }
	}
	return NULL;
}

static void redirect_stdio(void)
{
	int p[2];
	pthread_t t;
	setvbuf(stdout, NULL, _IOLBF, 0);
	setvbuf(stderr, NULL, _IONBF, 0);
	if (pipe(p) != 0) return;
	dup2(p[1], 1);
	dup2(p[1], 2);
	pthread_create(&t, NULL, log_thread, (void *) (intptr_t) p[0]);
	pthread_detach(t);
}

ANativeActivity *s3dp_android_activity(void)
{
	return app.activity;
}

/* ------------------------------------------------------------------ */
/* what happened last time: a journal of the run and a crash report     */
/*
 * A phone does not tell its owner why an app went away, and the owner can
 * tell the author no more than "it crashed".  So the game keeps notes:
 *
 *  - a journal (lastrun.txt), rewritten every few seconds and whenever
 *    something happens to the activity: where the game is, how much memory
 *    it uses, whether it is on screen and - when it ends on purpose - why.
 *    A process that is killed (by the system for its memory, say) leaves a
 *    journal without an end;
 *  - when a signal ends the process, the handler below first writes
 *    crash.txt: the signal, the registers, the call stack as offsets into
 *    this library (the unstripped library of every release is kept with
 *    its sources, so an offset names a line), the state and the last lines
 *    of the log.  It uses nothing but open/read/write/close and a pipe (to
 *    read memory that may not be there), and then hands the signal on to
 *    whoever had it before - the system's own reporter;
 *  - a watchdog thread writes the journal and notices a game that has not
 *    drawn a frame for seconds while it is on screen; it then asks the
 *    game's thread (with a signal) where it is, and notes that too.
 *
 * The next start makes a report of what it finds, and asks the system what
 * it knows about the end of the last process (Android 11+), for the game
 * to show: s3dp_crash_last_report().
 */
#include <link.h>
#include <sys/prctl.h>
#include <sys/syscall.h>
#ifdef __ANDROID__
#include <sys/system_properties.h>
#endif

#define DIAG_NOTES 40
#define DIAG_NOTE_LEN 150
#define DIAG_FRAMES 32
#define DIAG_STALL_NS 8000000000LL

static struct {
	int ready;
	pthread_mutex_t lock;            /* the notes, the state and the journal's file */
	char crash_path[600], journal_path[600], journal_tmp[600], report_path[600];
	char build[44];                  /* this library's build id */
	char device[200];
	uintptr_t base, end;             /* this library in memory */
	long page_kb;
	char state[240];
	char notes[DIAG_NOTES][DIAG_NOTE_LEN];
	volatile unsigned int note_count;
	char phase[40];
	char ended[160];
	int low_memory;
	volatile unsigned long frames;
	volatile int64_t frame_ns;       /* the last frame */
	int64_t start_ns, journal_ns, phase_ns;
	unsigned long journal_frames;
	volatile int dirty;
	long long started;               /* wall clock, seconds */
	long rss_peak_kb;
	int fault_pipe[2], sample_pipe[2];
	char *report;                    /* what the last run left, for the game to show */
	int ask_system, ask_pid;         /* the last run went away without a word: the system may know why */
	int sample_signal;
	volatile int sample_n;
	uintptr_t sample[DIAG_FRAMES];
	int stalled;
	int game_thread_known;
	pthread_t game_thread;
} diag = { .fault_pipe = { -1, -1 }, .sample_pipe = { -1, -1 } };

static const int diag_signals[] = { SIGSEGV, SIGBUS, SIGFPE, SIGILL, SIGABRT, SIGTRAP, SIGSYS };
#define DIAG_NSIG ((int) (sizeof(diag_signals) / sizeof(diag_signals[0])))
static struct sigaction diag_old[DIAG_NSIG];

/* ---- for the signal handlers: no stdio, no malloc, no locks ---- */

static char *sp_str(char *p, char *e, const char *s)
{
	while (*s && p < e) *p++ = *s++;
	return p;
}

static char *sp_hex(char *p, char *e, uint64_t v)
{
	char t[16];
	int n = 0;
	do { t[n++] = "0123456789abcdef"[v & 15]; v >>= 4; } while (v);
	p = sp_str(p, e, "0x");
	while (n > 0 && p < e) *p++ = t[--n];
	return p;
}

static char *sp_dec(char *p, char *e, long long v)
{
	char t[24];
	int n = 0;
	unsigned long long u = v < 0 ? 0ULL - (unsigned long long) v : (unsigned long long) v;
	if (v < 0 && p < e) *p++ = '-';
	do { t[n++] = (char) ('0' + u % 10); u /= 10; } while (u);
	while (n > 0 && p < e) *p++ = t[--n];
	return p;
}

static const char *sp_parse_hex(const char *s, uintptr_t *v)
{
	uintptr_t r = 0;
	for (;; s++) {
		int c = (unsigned char) *s, d;
		if (c >= '0' && c <= '9') d = c - '0';
		else if (c >= 'a' && c <= 'f') d = c - 'a' + 10;
		else break;
		r = (r << 4) | (uintptr_t) d;
	}
	*v = r;
	return s;
}

static void sp_write(int fd, const char *b, size_t n)
{
	while (n > 0) {
		ssize_t w = write(fd, b, n);
		if (w <= 0) { if (w < 0 && errno == EINTR) continue; return; }
		b += w;
		n -= (size_t) w;
	}
}

/* Memory that may not be there is read through a pipe: the kernel answers
 * a bad address with an error where a load would be another fault. */
static int diag_peek(const int *pfd, uintptr_t addr, void *out, size_t n)
{
	ssize_t w;
	if (pfd[1] < 0) return 0;
	w = write(pfd[1], (const void *) addr, n);
	if (w <= 0) return 0;
	if (read(pfd[0], out, (size_t) w) != w) return 0;
	return w == (ssize_t) n;
}

/* A return address as it was saved may carry a signature in its upper bits
 * (pointer authentication, in the system's libraries on newer phones);
 * "xpaclri" takes it off x30 and is a no-op on processors without. */
static uintptr_t diag_plain_address(uintptr_t a)
{
#if defined(__aarch64__)
	register uintptr_t x30 __asm__("x30") = a;
	__asm__("hint #7" : "+r"(x30));
	return x30;
#else
	return a;
#endif
}

/* The call stack by frame records (this library and the system's keep
 * them): the place itself, the link register, then one return address per
 * caller.  regs: pc, lr, sp, fp. */
static int diag_stack(void *vctx, const int *pfd, uintptr_t *out, int max, uintptr_t *regs)
{
	ucontext_t *uc = (ucontext_t *) vctx;
	uintptr_t pc = 0, lr = 0, sp = 0, fp = 0, prev = 0;
	int n = 0, i;
	if (uc) {
#if defined(__aarch64__)
		pc = (uintptr_t) uc->uc_mcontext.pc;
		lr = (uintptr_t) uc->uc_mcontext.regs[30];
		sp = (uintptr_t) uc->uc_mcontext.sp;
		fp = (uintptr_t) uc->uc_mcontext.regs[29];
#elif defined(__x86_64__)
		pc = (uintptr_t) uc->uc_mcontext.gregs[REG_RIP];
		sp = (uintptr_t) uc->uc_mcontext.gregs[REG_RSP];
		fp = (uintptr_t) uc->uc_mcontext.gregs[REG_RBP];
#endif
	}
	if (regs) { regs[0] = pc; regs[1] = lr; regs[2] = sp; regs[3] = fp; }
	if (pc && n < max) out[n++] = pc;
	if (lr && n < max) out[n++] = diag_plain_address(lr);
	for (i = 0; i < 64 && n < max; i++) {
		uintptr_t rec[2];
		if (!fp || (fp & 7) || fp <= prev || fp < sp) break; /* frames go up the stack */
		if (!diag_peek(pfd, fp, rec, sizeof(rec))) break;
		if (rec[1]) {
			uintptr_t a = diag_plain_address(rec[1]);
			if (!(lr && n == 2 && a == out[1])) out[n++] = a;
		}
		prev = fp;
		fp = rec[0];
	}
	return n;
}

/* Says for each address which file's code it is: "+0x1234" for this
 * library, "libc.so+0x1234" for another (one pass over /proc/self/maps). */
struct diag_where { uintptr_t addr, start, offset; char name[40]; int found; };

static void diag_resolve(struct diag_where *w, int n)
{
	static char b[4096];
	size_t len = 0;
	ssize_t got;
	int fd, i, left = 0;
	for (i = 0; i < n; i++) {
		w[i].found = 0;
		w[i].name[0] = 0;
		if (diag.base && w[i].addr >= diag.base && w[i].addr < diag.end) {
			w[i].found = 1;
			w[i].start = diag.base;
			w[i].offset = 0;
		}
		else left++;
	}
	if (!left) return;
	fd = open("/proc/self/maps", O_RDONLY | O_CLOEXEC);
	if (fd < 0) return;
	while (left > 0 && (got = read(fd, b + len, sizeof(b) - 1 - len)) > 0) {
		char *line = b, *nl;
		len += (size_t) got;
		b[len] = 0;
		while (left > 0 && (nl = memchr(line, '\n', len - (size_t) (line - b))) != NULL) {
			uintptr_t start, end, off;
			const char *q;
			*nl = 0;
			q = sp_parse_hex(line, &start);
			if (*q == '-') {
				q = sp_parse_hex(q + 1, &end);
				for (i = 0; i < n; i++) {
					const char *name, *slash, *t;
					size_t k = 0;
					if (w[i].found || w[i].addr < start || w[i].addr >= end) continue;
					t = q;
					while (*t == ' ') t++;
					while (*t && *t != ' ') t++;          /* rwxp */
					while (*t == ' ') t++;
					t = sp_parse_hex(t, &off);            /* offset in the file */
					while (*t == ' ') t++;
					while (*t && *t != ' ') t++;          /* device */
					while (*t == ' ') t++;
					while (*t && *t != ' ') t++;          /* inode */
					while (*t == ' ') t++;
					name = t;
					for (slash = t; *t; t++) if (*t == '/') slash = t + 1;
					if (*slash) name = slash;
					while (name[k] && k < sizeof(w[i].name) - 1) { w[i].name[k] = name[k]; k++; }
					w[i].name[k] = 0;
					w[i].start = start;
					w[i].offset = off;
					w[i].found = 1;
					left--;
				}
			}
			line = nl + 1;
		}
		len -= (size_t) (line - b);
		memmove(b, line, len);
		if (len >= sizeof(b) - 1) len = 0; /* a line without an end: not ours */
	}
	close(fd);
}

static char *diag_put_stack(char *p, char *e, const uintptr_t *frames, int n)
{
	static struct diag_where where[DIAG_FRAMES];
	int i;
	if (n > DIAG_FRAMES) n = DIAG_FRAMES;
	for (i = 0; i < n; i++) where[i].addr = frames[i];
	diag_resolve(where, n);
	for (i = 0; i < n; i++) {
		if (i) p = sp_str(p, e, " ");
		if (where[i].found) {
			p = sp_str(p, e, where[i].name);
			p = sp_str(p, e, "+");
			p = sp_hex(p, e, where[i].addr - where[i].start + where[i].offset);
		}
		else p = sp_hex(p, e, where[i].addr);
	}
	return p;
}

/* What memory there is round an address (the one a fault was at): the
 * mapping it is in, or the nearest below and above it, as the system lists
 * them ("start-end rw-p name").  A fault just past the end of a mapping is
 * something read or written beyond what it was given; this line says past
 * the end of what. */
static char *diag_put_near(char *p, char *e, uintptr_t addr)
{
	static char b[4096];
	static char below[112], in[112], above[112];
	size_t len = 0;
	ssize_t got;
	int fd, done = 0;
	below[0] = in[0] = above[0] = 0;
	fd = open("/proc/self/maps", O_RDONLY | O_CLOEXEC);
	if (fd < 0) return p;
	while (!done && (got = read(fd, b + len, sizeof(b) - 1 - len)) > 0) {
		char *line = b, *nl;
		len += (size_t) got;
		b[len] = 0;
		while (!done && (nl = memchr(line, '\n', len - (size_t) (line - b))) != NULL) {
			uintptr_t start = 0, end = 0;
			const char *q;
			*nl = 0;
			q = sp_parse_hex(line, &start);
			if (*q == '-') {
				char *to = NULL;
				sp_parse_hex(q + 1, &end);
				if (end <= addr) to = below;                 /* (the last such stays) */
				else if (start <= addr) to = in;
				else { to = above; done = 1; }
				if (to) {
					/* start-end perms, then the name (the columns between left out) */
					const char *t = line;
					size_t k = 0;
					int col = 0;
					while (*t && k < 60) {
						if (*t == ' ' && ++col == 2) break;
						to[k++] = *t++;
					}
					/* (offset, device, inode: not told) */
					while (*t == ' ') t++;
					for (col = 0; col < 3; col++) {
						while (*t && *t != ' ') t++;
						while (*t == ' ') t++;
					}
					if (*t) {
						to[k++] = ' ';
						while (*t && k < 110) to[k++] = *t++;
					}
					to[k] = 0;
				}
			}
			line = nl + 1;
		}
		len -= (size_t) (line - b);
		memmove(b, line, len);
		if (len >= sizeof(b) - 1) len = 0;
	}
	close(fd);
	p = sp_str(p, e, "\nmemory there: ");
	if (in[0]) { p = sp_str(p, e, "in "); p = sp_str(p, e, in); }
	else p = sp_str(p, e, "nothing at the address");
	if (below[0]) { p = sp_str(p, e, "; below it "); p = sp_str(p, e, below); }
	if (above[0]) { p = sp_str(p, e, "; above it "); p = sp_str(p, e, above); }
	return p;
}

static long diag_rss_kb(void)
{
	char b[128];
	long pages = 0;
	int fd = open("/proc/self/statm", O_RDONLY | O_CLOEXEC), n, i;
	if (fd < 0) return 0;
	n = (int) read(fd, b, sizeof(b) - 1);
	close(fd);
	if (n <= 0) return 0;
	b[n] = 0;
	for (i = 0; i < n && b[i] != ' '; i++) {}
	for (i++; i < n && b[i] >= '0' && b[i] <= '9'; i++) pages = pages * 10 + (b[i] - '0');
	return pages * (diag.page_kb > 0 ? diag.page_kb : 4);
}

static const char *diag_signal_name(int sig)
{
	switch (sig) {
	case SIGSEGV: return "SIGSEGV, memory that is not there";
	case SIGBUS: return "SIGBUS, a bad address";
	case SIGFPE: return "SIGFPE, arithmetic";
	case SIGILL: return "SIGILL, not an instruction";
	case SIGABRT: return "SIGABRT, the program gave up";
	case SIGTRAP: return "SIGTRAP";
	case SIGSYS: return "SIGSYS, a call the system does not allow";
	}
	return "?";
}

static char *diag_put_notes(char *p, char *e)
{
	unsigned int count = diag.note_count, i, first = count > DIAG_NOTES ? count - DIAG_NOTES : 0;
	for (i = first; i < count; i++) {
		const char *note = diag.notes[i % DIAG_NOTES];
		size_t k;
		p = sp_str(p, e, " ");
		for (k = 0; k < DIAG_NOTE_LEN - 1 && note[k] && p < e; k++) *p++ = note[k];
		p = sp_str(p, e, "\n");
	}
	return p;
}

/* A signal that ends the process: write down what there is, then let the
 * one who had the signal before have it (the system's reporter). */
static void diag_fault(int sig, siginfo_t *info, void *vctx)
{
	static char buf[12288];
	static uintptr_t frames[DIAG_FRAMES];
	static int busy;
	int saved_errno = errno, i;
	if (diag.ready && __atomic_exchange_n(&busy, 1, __ATOMIC_SEQ_CST) == 0) {
		int fd = open(diag.crash_path, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0600);
		if (fd >= 0) {
			char *p = buf, *e = buf + sizeof(buf) - 1;
			char name[20];
			uintptr_t regs[4] = { 0, 0, 0, 0 };
			struct timespec wall;
			int n;
			wall.tv_sec = 0;
			clock_gettime(CLOCK_REALTIME, &wall);
			p = sp_str(p, e, "signal: ");
			p = sp_dec(p, e, sig);
			p = sp_str(p, e, " (");
			p = sp_str(p, e, diag_signal_name(sig));
			p = sp_str(p, e, "), code ");
			p = sp_dec(p, e, info ? info->si_code : 0);
			if (info && (sig == SIGSEGV || sig == SIGBUS || sig == SIGFPE || sig == SIGILL)) {
				p = sp_str(p, e, ", at address ");
				p = sp_hex(p, e, (uintptr_t) info->si_addr);
			}
			p = sp_str(p, e, "\nthread: ");
			memset(name, 0, sizeof(name));
			prctl(PR_GET_NAME, (unsigned long) name, 0, 0, 0);
			p = sp_str(p, e, diag.game_thread_known && pthread_equal(pthread_self(), diag.game_thread) ?
				"the game's" : "another");
			p = sp_str(p, e, " (");
			p = sp_str(p, e, name);
			p = sp_str(p, e, ", ");
			p = sp_dec(p, e, (long long) syscall(SYS_gettid));
			p = sp_str(p, e, ")\nstate: ");
			p = sp_str(p, e, diag.state);
			p = sp_str(p, e, "\n");
			sp_write(fd, buf, (size_t) (p - buf));
			/* (so much is safe now; the stack is read with more care) */
			p = buf;
			n = diag_stack(vctx, diag.fault_pipe, frames, DIAG_FRAMES, regs);
			p = sp_str(p, e, "stack: ");
			p = diag_put_stack(p, e, frames, n);
			p = sp_str(p, e, "\nregisters: pc ");
			p = sp_hex(p, e, regs[0]);
			p = sp_str(p, e, " lr ");
			p = sp_hex(p, e, regs[1]);
			p = sp_str(p, e, " sp ");
			p = sp_hex(p, e, regs[2]);
			p = sp_str(p, e, " fp ");
			p = sp_hex(p, e, regs[3]);
			/* (the other registers: what the code at the top of the stack was
			 * given - for a copy, from where, to where and how much) */
			if (vctx) {
				ucontext_t *uc = (ucontext_t *) vctx;
				int r;
#if defined(__aarch64__)
				p = sp_str(p, e, "\nx0 to x28:");
				for (r = 0; r <= 28; r++) {
					p = sp_str(p, e, " ");
					p = sp_hex(p, e, (uintptr_t) uc->uc_mcontext.regs[r]);
				}
#elif defined(__x86_64__)
				static const int which[] = { REG_RDI, REG_RSI, REG_RDX, REG_RCX, REG_R8, REG_R9, REG_RAX, REG_RBX,
					REG_R10, REG_R11, REG_R12, REG_R13, REG_R14, REG_R15 };
				p = sp_str(p, e, "\nrdi rsi rdx rcx r8 r9 rax rbx r10 to r15:");
				for (r = 0; r < (int) (sizeof(which) / sizeof(which[0])); r++) {
					p = sp_str(p, e, " ");
					p = sp_hex(p, e, (uintptr_t) uc->uc_mcontext.gregs[which[r]]);
				}
#else
				(void) uc; (void) r;
#endif
			}
			if (info && (sig == SIGSEGV || sig == SIGBUS)) p = diag_put_near(p, e, (uintptr_t) info->si_addr);
			p = sp_str(p, e, "\nlibrary: ");
			p = sp_hex(p, e, diag.base);
			p = sp_str(p, e, " to ");
			p = sp_hex(p, e, diag.end);
			p = sp_str(p, e, ", build ");
			p = sp_str(p, e, diag.build);
			p = sp_str(p, e, "\nat the time: ");
			p = sp_dec(p, e, (mono_ns() - diag.start_ns) / 1000000000LL);
			p = sp_str(p, e, " s after the start, ");
			p = sp_dec(p, e, (long long) diag.frames);
			p = sp_str(p, e, " frames, the last ");
			p = sp_dec(p, e, diag.frame_ns ? (mono_ns() - diag.frame_ns) / 1000000LL : -1);
			p = sp_str(p, e, " ms before; ");
			p = sp_str(p, e, diag.phase);
			p = sp_str(p, e, "; ");
			p = sp_dec(p, e, diag_rss_kb() / 1024);
			p = sp_str(p, e, " MB; clock ");
			p = sp_dec(p, e, (long long) wall.tv_sec);
			p = sp_str(p, e, "\nlog:\n");
			sp_write(fd, buf, (size_t) (p - buf));
			p = diag_put_notes(buf, e);
			sp_write(fd, buf, (size_t) (p - buf));
			close(fd);
		}
	}
	for (i = 0; i < DIAG_NSIG; i++) sigaction(diag_signals[i], &diag_old[i], NULL);
	/* A fault happens again when the handler returns; a signal that was
	 * sent (abort() does that) has to be sent again. */
	if (!info || info->si_code <= 0 || sig == SIGABRT)
		syscall(SYS_tgkill, (long) getpid(), (long) syscall(SYS_gettid), (long) sig);
	errno = saved_errno;
}

/* The watchdog asks the game's thread where it is. */
static void diag_sample(int sig, siginfo_t *info, void *vctx)
{
	int saved_errno = errno;
	(void) sig; (void) info;
	if (diag.game_thread_known && pthread_equal(pthread_self(), diag.game_thread) && diag.sample_n == 0) {
		int n = diag_stack(vctx, diag.sample_pipe, diag.sample, DIAG_FRAMES, NULL);
		__atomic_store_n(&diag.sample_n, n, __ATOMIC_SEQ_CST);
	}
	errno = saved_errno;
}

/* ---- the journal ---- */

static long diag_meminfo_mb(const char *key)
{
	char b[2048], *q;
	long kb = -1;
	int fd = open("/proc/meminfo", O_RDONLY | O_CLOEXEC), n;
	if (fd < 0) return -1;
	n = (int) read(fd, b, sizeof(b) - 1);
	close(fd);
	if (n <= 0) return -1;
	b[n] = 0;
	q = strstr(b, key);
	if (q) kb = strtol(q + strlen(key), NULL, 10);
	return kb < 0 ? -1 : kb / 1024;
}

/* (with the lock held) */
static void diag_write_journal(void)
{
	static char text[DIAG_NOTES * DIAG_NOTE_LEN + 2048];
	char *p = text, *e = text + sizeof(text) - 1;
	long rss = diag_rss_kb();
	int64_t now = mono_ns();
	int fd;
	if (!diag.ready) return;
	if (rss > diag.rss_peak_kb) diag.rss_peak_kb = rss;
	p += snprintf(p, (size_t) (e - p),
		"state: %s\n"
		"phase: %s (for %lld s)\n"
		"uptime: %lld s, %lu frames, the last %lld ms ago\n"
		"memory: %ld MB, most %ld MB; the phone has %ld of %ld MB free%s\n"
		"screen: %dx%d drawn, %dx%d shown, %d dpi\n"
		"device: %s\nbuild: %s\npid: %d\nstarted: %lld\nupdated: %lld\n",
		diag.state, diag.phase, (long long) ((now - diag.phase_ns) / 1000000000LL),
		(long long) ((now - diag.start_ns) / 1000000000LL), diag.frames,
		(long long) (diag.frame_ns ? (now - diag.frame_ns) / 1000000LL : -1),
		rss / 1024, diag.rss_peak_kb / 1024, diag_meminfo_mb("MemAvailable:"), diag_meminfo_mb("MemTotal:"),
		diag.low_memory ? "; the system has said that memory is low" : "",
		app.buf_w, app.buf_h, app.phys_w, app.phys_h, (int) app.dpi,
		diag.device, diag.build, (int) getpid(), diag.started, (long long) time(NULL));
	if (p > e) p = e;
	if (diag.ended[0]) p += snprintf(p, (size_t) (e - p), "ended: %s\n", diag.ended);
	if (p > e) p = e;
	p = sp_str(p, e, "log:\n");
	p = diag_put_notes(p, e);
	fd = open(diag.journal_tmp, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0600);
	if (fd < 0) return;
	sp_write(fd, text, (size_t) (p - text));
	close(fd);
	rename(diag.journal_tmp, diag.journal_path);
	diag.journal_ns = now;
	diag.journal_frames = diag.frames;
	diag.dirty = 0;
}

void s3dp_crash_note(const char *line)
{
	char *note;
	size_t k;
	int n;
	if (!line || !diag.ready) return;
	pthread_mutex_lock(&diag.lock);
	note = diag.notes[diag.note_count % DIAG_NOTES];
	n = snprintf(note, DIAG_NOTE_LEN, "%5lld ", (long long) ((mono_ns() - diag.start_ns) / 1000000000LL));
	for (k = (size_t) n; k < DIAG_NOTE_LEN - 1 && *line; line++)
		note[k++] = (*line == '\n' || *line == '\r') ? ' ' : *line;
	note[k] = 0;
	__atomic_store_n(&diag.note_count, diag.note_count + 1, __ATOMIC_SEQ_CST);
	diag.dirty = 1;
	pthread_mutex_unlock(&diag.lock);
}

void s3dp_crash_state(const char *state)
{
	if (!state || !diag.ready) return;
	pthread_mutex_lock(&diag.lock);
	if (strncmp(diag.state, state, sizeof(diag.state) - 1) != 0) {
		/* (the handler may read this while it changes: it stays a text) */
		snprintf(diag.state, sizeof(diag.state), "%s", state);
		diag.dirty = 1;
	}
	pthread_mutex_unlock(&diag.lock);
}

static void diag_phase(const char *phase)
{
	if (!diag.ready) return;
	pthread_mutex_lock(&diag.lock);
	if (phase) {
		snprintf(diag.phase, sizeof(diag.phase), "%s", phase);
		diag.phase_ns = mono_ns();
	}
	else diag.low_memory = 1;
	diag_write_journal();
	pthread_mutex_unlock(&diag.lock);
}

static void diag_frame(void)
{
	diag.frames++;
	diag.frame_ns = mono_ns();
}

/* The process ends on purpose: say so, for the next start not to wonder. */
static void diag_end(const char *how)
{
	if (!diag.ready) return;
	pthread_mutex_lock(&diag.lock);
	if (!diag.ended[0]) {
		snprintf(diag.ended, sizeof(diag.ended), "%s", how);
		diag_write_journal();
	}
	pthread_mutex_unlock(&diag.lock);
}

static void *diag_watchdog(void *arg)
{
	(void) arg;
	prctl(PR_SET_NAME, (unsigned long) "s3d-journal", 0, 0, 0);
	for (;;) {
		int64_t now, quiet;
		int on_screen;
		usleep(1000000);
		now = mono_ns();
		pthread_mutex_lock(&diag.lock);
		on_screen = strcmp(diag.phase, "on screen") == 0 && now - diag.phase_ns > DIAG_STALL_NS;
		quiet = diag.frame_ns ? now - diag.frame_ns : 0;
		pthread_mutex_unlock(&diag.lock);
		if (on_screen && quiet > DIAG_STALL_NS && !diag.stalled && diag.game_thread_known) {
			/* no frame for a long time: where is the game? */
			static char line[DIAG_NOTE_LEN * 3];
			char *p = line, *e = line + sizeof(line) - 1;
			int i, n = 0;
			diag.stalled = 1;
			if (diag.sample_signal) {
				__atomic_store_n(&diag.sample_n, 0, __ATOMIC_SEQ_CST);
				if (pthread_kill(diag.game_thread, diag.sample_signal) == 0)
					for (i = 0; i < 50 && (n = __atomic_load_n(&diag.sample_n, __ATOMIC_SEQ_CST)) == 0; i++) usleep(10000);
			}
			p = sp_str(p, e, "no frame for ");
			p = sp_dec(p, e, quiet / 1000000000LL);
			p = sp_str(p, e, " s; the game is at: ");
			if (n > 0) p = diag_put_stack(p, e, diag.sample, n > 12 ? 12 : n);
			else p = sp_str(p, e, "(it does not say)");
			*p = 0;
			LOGW("%s", line);
			/* (a note holds less than this line: in pieces) */
			for (i = 0; line[i]; ) {
				char piece[DIAG_NOTE_LEN - 8];
				size_t k = strlen(line + i);
				if (k > sizeof(piece) - 1) {
					k = sizeof(piece) - 1;
					while (k > 40 && line[i + k] != ' ') k--;
				}
				memcpy(piece, line + i, k);
				piece[k] = 0;
				s3dp_crash_note(piece);
				i += (int) k;
				while (line[i] == ' ') i++;
			}
			__atomic_store_n(&diag.sample_n, 0, __ATOMIC_SEQ_CST);
		}
		else if (diag.stalled && quiet < 1000000000LL) {
			diag.stalled = 0;
			s3dp_crash_note("frames again");
		}
		pthread_mutex_lock(&diag.lock);
		if (!diag.ended[0] && (diag.dirty || (diag.frames != diag.journal_frames && now - diag.journal_ns > 5000000000LL)))
			diag_write_journal();
		pthread_mutex_unlock(&diag.lock);
	}
	return NULL;
}

/* ---- the next start ---- */

static char *diag_read_file(const char *path, size_t max)
{
	char *text;
	ssize_t n;
	size_t len = 0;
	int fd = open(path, O_RDONLY | O_CLOEXEC);
	if (fd < 0) return NULL;
	text = (char *) malloc(max + 1);
	if (!text) { close(fd); return NULL; }
	while (len < max && (n = read(fd, text + len, max - len)) > 0) len += (size_t) n;
	close(fd);
	text[len] = 0;
	return text;
}

/* the value of a "key: value" line (to the line's end) */
static int diag_field(const char *text, const char *key, char *out, size_t size)
{
	size_t klen = strlen(key), k = 0;
	const char *q = text;
	out[0] = 0;
	while (q && *q) {
		if (strncmp(q, key, klen) == 0 && q[klen] == ':') {
			q += klen + 1;
			while (*q == ' ') q++;
			while (*q && *q != '\n' && k < size - 1) out[k++] = *q++;
			out[k] = 0;
			return 1;
		}
		q = strchr(q, '\n');
		if (q) q++;
	}
	return 0;
}

static void diag_date(long long secs, char *out, size_t size)
{
	time_t t = (time_t) secs;
	struct tm tm;
	out[0] = 0;
	if (secs > 0 && localtime_r(&t, &tm)) strftime(out, size, "%Y-%m-%d %H:%M:%S", &tm);
	if (!out[0]) snprintf(out, size, "?");
}

static int diag_phdr(struct dl_phdr_info *info, size_t size, void *data)
{
	uintptr_t here = (uintptr_t) (void *) &diag_phdr, lo = 0, hi = 0;
	int i, mine = 0;
	(void) size; (void) data;
	for (i = 0; i < info->dlpi_phnum; i++) {
		const ElfW(Phdr) *ph = &info->dlpi_phdr[i];
		uintptr_t a = (uintptr_t) info->dlpi_addr + ph->p_vaddr;
		if (ph->p_type != PT_LOAD) continue;
		if (here >= a && here < a + ph->p_memsz) mine = 1;
		if (!lo || a < lo) lo = a;
		if (a + ph->p_memsz > hi) hi = a + ph->p_memsz;
	}
	if (!mine) return 0;
	diag.base = (uintptr_t) info->dlpi_addr;
	diag.end = hi;
	for (i = 0; i < info->dlpi_phnum; i++) {
		const ElfW(Phdr) *ph = &info->dlpi_phdr[i];
		const unsigned char *p, *end;
		if (ph->p_type != PT_NOTE) continue;
		p = (const unsigned char *) ((uintptr_t) info->dlpi_addr + ph->p_vaddr);
		end = p + ph->p_memsz;
		while (p + sizeof(ElfW(Nhdr)) <= end) {
			const ElfW(Nhdr) *nh = (const ElfW(Nhdr) *) p;
			const unsigned char *name = p + sizeof(*nh);
			const unsigned char *desc = name + ((nh->n_namesz + 3u) & ~3u);
			if (desc + nh->n_descsz > end) break;
			if (nh->n_type == 3 /* NT_GNU_BUILD_ID */ && nh->n_namesz == 4 && memcmp(name, "GNU", 4) == 0) {
				unsigned int k;
				for (k = 0; k < nh->n_descsz && k < 8; k++)
					snprintf(diag.build + 2 * k, 3, "%02x", desc[k]);
				return 1;
			}
			p = desc + ((nh->n_descsz + 3u) & ~3u);
		}
	}
	return 1;
}

/* What the system knows about the end of the last process (Android 11+:
 * ActivityManager.getHistoricalProcessExitReasons).  UI thread. */
static void diag_system_says(JNIEnv *env, jobject activity_obj, int sdk, int pid, char *out, size_t size)
{
	static const char *const reasons[] = {
		"unknown", "the game ended itself", "ended by a signal (the status says which; 9 is what a phone short of memory uses)",
		"ended for its memory (the phone ran low)",
		"a crash in the Java part", "a crash in the game's own code", "the game did not answer (ANR)",
		"it could not start", "a permission changed", "it used too much of something",
		"ended on the user's request", "the user stopped it", "something it needs ended", "another reason",
		"frozen and ended", "the package changed", "the package was updated", "it went over the system's memory limit",
		"it broke one of the system's rules on resources" };
	jclass act_cls, am_cls, list_cls, info_cls;
	jmethodID get_service, get_reasons, list_size, list_get, m;
	jobject am, list, info, text;
	jint n, reason, status, that_pid, importance;
	jlong rss, when;
	char description[200], date[40];
	out[0] = 0;
	if (!env || sdk < 30) return;
	if ((*env)->PushLocalFrame(env, 24) != 0) { jni_check(env); return; }
	act_cls = (*env)->GetObjectClass(env, activity_obj);
	get_service = (*env)->GetMethodID(env, act_cls, "getSystemService", "(Ljava/lang/String;)Ljava/lang/Object;");
	if (!jni_check(env) || !get_service) goto out;
	am = (*env)->CallObjectMethod(env, activity_obj, get_service, (*env)->NewStringUTF(env, "activity"));
	if (!jni_check(env) || !am) goto out;
	am_cls = (*env)->FindClass(env, "android/app/ActivityManager");
	if (!jni_check(env) || !am_cls) goto out;
	get_reasons = (*env)->GetMethodID(env, am_cls, "getHistoricalProcessExitReasons", "(Ljava/lang/String;II)Ljava/util/List;");
	if (!jni_check(env) || !get_reasons) goto out;
	list = (*env)->CallObjectMethod(env, am, get_reasons, (jstring) NULL, (jint) 0, (jint) 4);
	if (!jni_check(env) || !list) goto out;
	list_cls = (*env)->FindClass(env, "java/util/List");
	info_cls = (*env)->FindClass(env, "android/app/ApplicationExitInfo");
	if (!jni_check(env) || !list_cls || !info_cls) goto out;
	list_size = (*env)->GetMethodID(env, list_cls, "size", "()I");
	list_get = (*env)->GetMethodID(env, list_cls, "get", "(I)Ljava/lang/Object;");
	if (!jni_check(env) || !list_size || !list_get) goto out;
	n = (*env)->CallIntMethod(env, list, list_size);
	if (!jni_check(env) || n <= 0) goto out;
	/* the newest is first; the one of the process the journal names */
	{
		jint i;
		jmethodID get_pid = (*env)->GetMethodID(env, info_cls, "getPid", "()I");
		if (!jni_check(env) || !get_pid) goto out;
		info = NULL;
		that_pid = 0;
		for (i = 0; i < n && i < 4; i++) {
			jobject one = (*env)->CallObjectMethod(env, list, list_get, i);
			if (!jni_check(env) || !one) goto out;
			that_pid = (*env)->CallIntMethod(env, one, get_pid);
			if (!jni_check(env)) goto out;
			if (pid <= 0 || that_pid == pid) { info = one; break; }
		}
		if (!info) goto out;
	}
	m = (*env)->GetMethodID(env, info_cls, "getReason", "()I");
	if (!jni_check(env) || !m) goto out;
	reason = (*env)->CallIntMethod(env, info, m);
	if (!jni_check(env)) goto out;
	m = (*env)->GetMethodID(env, info_cls, "getStatus", "()I");
	if (!jni_check(env) || !m) goto out;
	status = (*env)->CallIntMethod(env, info, m);
	if (!jni_check(env)) goto out;
	m = (*env)->GetMethodID(env, info_cls, "getImportance", "()I");
	if (!jni_check(env) || !m) goto out;
	importance = (*env)->CallIntMethod(env, info, m);
	if (!jni_check(env)) goto out;
	m = (*env)->GetMethodID(env, info_cls, "getRss", "()J");
	if (!jni_check(env) || !m) goto out;
	rss = (*env)->CallLongMethod(env, info, m);
	if (!jni_check(env)) goto out;
	m = (*env)->GetMethodID(env, info_cls, "getTimestamp", "()J");
	if (!jni_check(env) || !m) goto out;
	when = (*env)->CallLongMethod(env, info, m);
	if (!jni_check(env)) goto out;
	m = (*env)->GetMethodID(env, info_cls, "getDescription", "()Ljava/lang/String;");
	if (!jni_check(env) || !m) goto out;
	text = (*env)->CallObjectMethod(env, info, m);
	description[0] = 0;
	if (jni_check(env) && text) {
		const char *utf = (*env)->GetStringUTFChars(env, (jstring) text, NULL);
		if (utf) {
			snprintf(description, sizeof(description), "%s", utf);
			(*env)->ReleaseStringUTFChars(env, (jstring) text, utf);
		}
	}
	jni_check(env);
	diag_date((long long) (when / 1000), date, sizeof(date));
	snprintf(out, size, "%s (reason %d, status %d, importance %d, %ld MB, %s)%s%s",
		reason >= 0 && reason < (jint) (sizeof(reasons) / sizeof(reasons[0])) ? reasons[reason] : "?",
		(int) reason, (int) status, (int) importance, (long) (rss / 1024), date,
		description[0] ? ": " : "", description);
out:
	jni_check(env);
	(*env)->PopLocalFrame(env, NULL);
}

/* What the last run left behind, made into the note that the menu shows.
 * Files only - nothing here can go wrong in a way that the next start
 * would meet again: the note is written first, then the last run's files
 * are put away, and only after that (diag_ask_system, with the handlers
 * for faults in place) is the system asked what it knows. */
static void diag_make_report(void)
{
	char *crash = diag_read_file(diag.crash_path, 16000);
	char *journal = diag_read_file(diag.journal_path, 16000);
	char *report = NULL;
	char ended[160], phase[80], pid[24], when[40], date[40];
	const char *what = NULL;
	ended[0] = phase[0] = pid[0] = when[0] = 0;
	if (journal) {
		diag_field(journal, "ended", ended, sizeof(ended));
		diag_field(journal, "phase", phase, sizeof(phase));
		diag_field(journal, "pid", pid, sizeof(pid));
		diag_field(journal, "updated", when, sizeof(when));
	}
	if (crash && crash[0]) what = "The game was stopped by a fault in its own code.";
	else if (journal && !ended[0] && strncmp(phase, "on screen", 9) == 0)
		what = "The game went away while it was on screen, and could not say why.";
	else if (journal && ended[0] && strcmp(ended, "normally") != 0 && strncmp(phase, "on screen", 9) == 0)
		what = "The game closed itself while it was on screen.";
	if (what) {
		size_t size = 1024 + (crash ? strlen(crash) : 0) + (journal ? strlen(journal) : 0);
		int crashed = crash && crash[0];
		char *crash_log = crashed ? strstr(crash, "\nlog:\n") : NULL;
		char *journal_log = journal ? strstr(journal, "\nlog:\n") : NULL;
		/* (the heads of both first, then the log's last lines once: the
		 * crash's are the newer) */
		if (crash_log) { crash_log[1] = 0; crash_log += 6; }
		if (journal_log) { journal_log[1] = 0; journal_log += 6; }
		/* (the system is only asked when there is something to explain) */
		if (!crashed) {
			diag.ask_system = 1;
			diag.ask_pid = atoi(pid);
		}
		diag_date(atoll(when), date, sizeof(date));
		report = (char *) malloc(size);
		if (report) {
			char *p = report, *e = report + size - 1;
			p += snprintf(p, (size_t) (e - p), "%s\n", what);
			if (crashed) p += snprintf(p, (size_t) (e - p), "%s", crash);
			if (journal) p += snprintf(p, (size_t) (e - p), "%s%slast seen: %s\n", crashed ? "before that:\n" : "", journal, date);
			if (crash_log || journal_log) p += snprintf(p, (size_t) (e - p), "log:\n%s", crash_log ? crash_log : journal_log);
			*p = 0;
		}
	}
	if (report) {
		int fd = open(diag.report_path, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0600);
		if (fd >= 0) { sp_write(fd, report, strlen(report)); close(fd); }
		LOGW("the last run: %s", what);
	}
	else report = diag_read_file(diag.report_path, 40000); /* one that was not looked at yet */
	if (report && !report[0]) { free(report); report = NULL; }
	diag.report = report;
	free(crash);
	free(journal);
	unlink(diag.crash_path);
	unlink(diag.journal_path);
}

/* The last run went away without a word: what the system says of it goes
 * into the note as its second line.  (Java is called here.  Should that
 * ever end the process, the note is in its file already and the last
 * run's own files are gone, so the next start shows the note and does not
 * come this way again.) */
static void diag_ask_system(JNIEnv *env, jobject activity_obj, int sdk)
{
	char system_says[400];
	char *line, *with;
	size_t size;
	int fd;
	if (!diag.ask_system || !diag.report) return;
	diag.ask_system = 0;
	system_says[0] = 0;
	diag_system_says(env, activity_obj, sdk, diag.ask_pid, system_says, sizeof(system_says));
	if (!system_says[0]) return;
	line = strchr(diag.report, '\n');
	if (!line) return;
	size = strlen(diag.report) + strlen(system_says) + 40;
	with = (char *) malloc(size);
	if (!with) return;
	snprintf(with, size, "%.*s\nthe system says: %s\n%s", (int) (line - diag.report), diag.report, system_says, line + 1);
	fd = open(diag.report_path, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0600);
	if (fd >= 0) { sp_write(fd, with, strlen(with)); close(fd); }
	free(diag.report);
	diag.report = with;
}

const char *s3dp_crash_last_report(void) { return diag.report; }

void s3dp_crash_dismiss(void)
{
	if (!diag.ready) return;
	unlink(diag.report_path);
	/* (the text stays where it is: the game may still hold it) */
	diag.report = NULL;
}

/* UI thread, once, before anything else of the game */
static void diag_init(const char *dir)
{
	struct sigaction sa;
	pthread_t t;
	int i;
	if (diag.ready) return;
	pthread_mutex_init(&diag.lock, NULL);
	snprintf(diag.crash_path, sizeof(diag.crash_path), "%s/crash.txt", dir);
	snprintf(diag.journal_path, sizeof(diag.journal_path), "%s/lastrun.txt", dir);
	snprintf(diag.journal_tmp, sizeof(diag.journal_tmp), "%s/lastrun.tmp", dir);
	snprintf(diag.report_path, sizeof(diag.report_path), "%s/report.txt", dir);
	diag.page_kb = sysconf(_SC_PAGESIZE) / 1024;
	diag.start_ns = diag.phase_ns = mono_ns();
	diag.started = (long long) time(NULL);
	snprintf(diag.phase, sizeof(diag.phase), "starting");
	snprintf(diag.state, sizeof(diag.state), "starting (the game has not said where it is yet)");
	snprintf(diag.build, sizeof(diag.build), "?");
	dl_iterate_phdr(diag_phdr, NULL);
	{
		char model[100] = "?", release[100] = "?", maker[100] = "";
#ifdef __ANDROID__
		__system_property_get("ro.product.manufacturer", maker);
		__system_property_get("ro.product.model", model);
		__system_property_get("ro.build.version.release", release);
#endif
		snprintf(diag.device, sizeof(diag.device), "%s %s, Android %s (API %d)", maker, model, release,
			app.activity ? app.activity->sdkVersion : 0);
	}
	diag_make_report();
	if (pipe(diag.fault_pipe) == 0) {
		fcntl(diag.fault_pipe[0], F_SETFD, FD_CLOEXEC);
		fcntl(diag.fault_pipe[1], F_SETFD, FD_CLOEXEC);
		fcntl(diag.fault_pipe[1], F_SETFL, O_NONBLOCK);
	}
	if (pipe(diag.sample_pipe) == 0) {
		fcntl(diag.sample_pipe[0], F_SETFD, FD_CLOEXEC);
		fcntl(diag.sample_pipe[1], F_SETFD, FD_CLOEXEC);
		fcntl(diag.sample_pipe[1], F_SETFL, O_NONBLOCK);
	}
	diag.ready = 1;
	memset(&sa, 0, sizeof(sa));
	sigemptyset(&sa.sa_mask);
	sa.sa_sigaction = diag_fault;
	sa.sa_flags = SA_SIGINFO | SA_ONSTACK;
	for (i = 0; i < DIAG_NSIG; i++) sigaction(diag_signals[i], &sa, &diag_old[i]);
	/* a signal of our own for "where are you": one that nobody else has */
	if (SIGRTMIN + 8 < SIGRTMAX) {
		struct sigaction was;
		int sig = SIGRTMIN + 8;
		if (sigaction(sig, NULL, &was) == 0 && !(was.sa_flags & SA_SIGINFO) && was.sa_handler == SIG_DFL) {
			memset(&sa, 0, sizeof(sa));
			sigemptyset(&sa.sa_mask);
			sa.sa_sigaction = diag_sample;
			sa.sa_flags = SA_SIGINFO | SA_ONSTACK | SA_RESTART;
			if (sigaction(sig, &sa, NULL) == 0) diag.sample_signal = sig;
		}
	}
	pthread_mutex_lock(&diag.lock);
	diag_write_journal();
	pthread_mutex_unlock(&diag.lock);
	/* (this run's journal is begun and a fault would be written down: now
	 * the system can be asked about the last one) */
	if (app.activity) diag_ask_system(app.activity->env, app.activity->clazz, app.activity->sdkVersion);
	if (pthread_create(&t, NULL, diag_watchdog, NULL) == 0) pthread_detach(t);
	LOGI("journal: build %s on %s%s", diag.build, diag.device, diag.report ? "; the last run left a report" : "");
}

/* the game's thread, as it starts */
static void diag_thread(void)
{
	stack_t was;
	prctl(PR_SET_NAME, (unsigned long) "s3d-game", 0, 0, 0);
	/* a stack for the handlers (a fault may be the stack running out);
	 * Android gives every thread one, elsewhere it has to be made */
	if (sigaltstack(NULL, &was) == 0 && (was.ss_flags & SS_DISABLE)) {
		stack_t st;
		st.ss_size = 65536;
		st.ss_sp = malloc(st.ss_size);
		st.ss_flags = 0;
		if (st.ss_sp) sigaltstack(&st, NULL);
	}
	diag.game_thread = pthread_self();
	diag.game_thread_known = 1;
}

/* Hands a text to the system's "share" sheet: the player chooses the app
 * (mail, a messenger, the clipboard) that takes it. */
int s3dp_share_text(const char *title, const char *text)
{
	JNIEnv *env = app.activity ? game_thread_env() : NULL;
	jclass intent_cls, act_cls;
	jmethodID ctor, set_type, put_extra, chooser, start;
	jobject intent, chosen, jtitle;
	char *plain;
	size_t i, len;
	int ok = 0;
	if (!env || !text) return 0;
	/* (Java wants its own kind of UTF-8: plain ASCII is that in any case) */
	len = strlen(text);
	plain = (char *) malloc(len + 1);
	if (!plain) return 0;
	for (i = 0; i < len; i++) {
		unsigned char c = (unsigned char) text[i];
		plain[i] = (char) ((c >= 0x80 || (c < 0x20 && c != '\n')) ? '?' : c);
	}
	plain[len] = 0;
	if ((*env)->PushLocalFrame(env, 24) != 0) { jni_check(env); free(plain); return 0; }
	intent_cls = (*env)->FindClass(env, "android/content/Intent");
	if (!jni_check(env) || !intent_cls) goto out;
	ctor = (*env)->GetMethodID(env, intent_cls, "<init>", "(Ljava/lang/String;)V");
	set_type = (*env)->GetMethodID(env, intent_cls, "setType", "(Ljava/lang/String;)Landroid/content/Intent;");
	put_extra = (*env)->GetMethodID(env, intent_cls, "putExtra", "(Ljava/lang/String;Ljava/lang/String;)Landroid/content/Intent;");
	chooser = (*env)->GetStaticMethodID(env, intent_cls, "createChooser",
		"(Landroid/content/Intent;Ljava/lang/CharSequence;)Landroid/content/Intent;");
	if (!jni_check(env) || !ctor || !set_type || !put_extra || !chooser) goto out;
	intent = (*env)->NewObject(env, intent_cls, ctor, (*env)->NewStringUTF(env, "android.intent.action.SEND"));
	if (!jni_check(env) || !intent) goto out;
	(*env)->CallObjectMethod(env, intent, set_type, (*env)->NewStringUTF(env, "text/plain"));
	if (!jni_check(env)) goto out;
	jtitle = (*env)->NewStringUTF(env, title ? title : "Scorched3D");
	(*env)->CallObjectMethod(env, intent, put_extra, (*env)->NewStringUTF(env, "android.intent.extra.SUBJECT"), jtitle);
	if (!jni_check(env)) goto out;
	(*env)->CallObjectMethod(env, intent, put_extra, (*env)->NewStringUTF(env, "android.intent.extra.TEXT"),
		(*env)->NewStringUTF(env, plain));
	if (!jni_check(env)) goto out;
	chosen = (*env)->CallStaticObjectMethod(env, intent_cls, chooser, intent, jtitle);
	if (!jni_check(env) || !chosen) goto out;
	act_cls = (*env)->GetObjectClass(env, app.activity->clazz);
	start = (*env)->GetMethodID(env, act_cls, "startActivity", "(Landroid/content/Intent;)V");
	if (!jni_check(env) || !start) goto out;
	(*env)->CallVoidMethod(env, app.activity->clazz, start, chosen);
	ok = jni_check(env);
out:
	jni_check(env);
	(*env)->PopLocalFrame(env, NULL);
	free(plain);
	return ok;
}

/* ------------------------------------------------------------------ */
/* JNI helpers                                                          */

static int jni_check(JNIEnv *env)
{
	if ((*env)->ExceptionCheck(env)) {
		(*env)->ExceptionClear(env);
		return 0;
	}
	return 1;
}

/* UI thread only: hide status/navigation bars and use the display cutout */
static void set_immersive(ANativeActivity *activity)
{
	JNIEnv *env = activity->env;
	jclass act_cls, win_cls, view_cls;
	jobject win, decor;
	jmethodID m;
	if (!env) return;
	act_cls = (*env)->GetObjectClass(env, activity->clazz);
	m = (*env)->GetMethodID(env, act_cls, "getWindow", "()Landroid/view/Window;");
	if (!jni_check(env) || !m) return;
	win = (*env)->CallObjectMethod(env, activity->clazz, m);
	if (!jni_check(env) || !win) return;
	win_cls = (*env)->FindClass(env, "android/view/Window");
	m = (*env)->GetMethodID(env, win_cls, "getDecorView", "()Landroid/view/View;");
	decor = (*env)->CallObjectMethod(env, win, m);
	if (jni_check(env) && decor) {
		view_cls = (*env)->FindClass(env, "android/view/View");
		m = (*env)->GetMethodID(env, view_cls, "setSystemUiVisibility", "(I)V");
		if (jni_check(env) && m) {
			/* LAYOUT_STABLE|LAYOUT_HIDE_NAVIGATION|LAYOUT_FULLSCREEN|
			 * HIDE_NAVIGATION|FULLSCREEN|IMMERSIVE_STICKY */
			(*env)->CallVoidMethod(env, decor, m, 0x100 | 0x200 | 0x400 | 0x2 | 0x4 | 0x1000);
			jni_check(env);
		}
	}
	if (activity->sdkVersion >= 28) {
		jclass lp_cls;
		jobject lp;
		jfieldID f;
		m = (*env)->GetMethodID(env, win_cls, "getAttributes", "()Landroid/view/WindowManager$LayoutParams;");
		lp = jni_check(env) && m ? (*env)->CallObjectMethod(env, win, m) : NULL;
		if (jni_check(env) && lp) {
			lp_cls = (*env)->FindClass(env, "android/view/WindowManager$LayoutParams");
			f = (*env)->GetFieldID(env, lp_cls, "layoutInDisplayCutoutMode", "I");
			if (jni_check(env) && f) {
				(*env)->SetIntField(env, lp, f, 1); /* SHORT_EDGES */
				m = (*env)->GetMethodID(env, win_cls, "setAttributes", "(Landroid/view/WindowManager$LayoutParams;)V");
				if (jni_check(env) && m) (*env)->CallVoidMethod(env, win, m, lp);
				jni_check(env);
			}
		}
	}
}

/* The display cutout's safe insets in window pixels (left, top, right,
 * bottom), written by the UI thread after every layout, read by the game */
static volatile int cut_insets[4];
/* the rounded screen corners (Android 12+): radii in window pixels, top-left,
 * top-right, bottom-right, bottom-left; -1 = not known */
static volatile int corner_radii[4] = { -1, -1, -1, -1 };

/* decorView.getRootWindowInsets().getDisplayCutout() (Android 9+).  Normally
 * on the UI thread after a layout; the game thread asks too after the screen
 * turned upside down (no layout or configuration change tells about that,
 * and these getters only read what the last layout left). */
static void update_cutout_env(JNIEnv *env, ANativeActivity *activity)
{
	static const char *names[4] = { "getSafeInsetLeft", "getSafeInsetTop", "getSafeInsetRight", "getSafeInsetBottom" };
	jclass cls;
	jmethodID m;
	jobject win, decor, insets, cutout;
	int v[4] = { 0, 0, 0, 0 }, rc[4] = { -1, -1, -1, -1 }, i;
	if (!env || activity->sdkVersion < 28) return;
	if ((*env)->PushLocalFrame(env, 24) != 0) { jni_check(env); return; }
	cls = (*env)->GetObjectClass(env, activity->clazz);
	m = (*env)->GetMethodID(env, cls, "getWindow", "()Landroid/view/Window;");
	win = jni_check(env) && m ? (*env)->CallObjectMethod(env, activity->clazz, m) : NULL;
	if (jni_check(env) && win) {
		cls = (*env)->FindClass(env, "android/view/Window");
		m = jni_check(env) ? (*env)->GetMethodID(env, cls, "getDecorView", "()Landroid/view/View;") : NULL;
		decor = jni_check(env) && m ? (*env)->CallObjectMethod(env, win, m) : NULL;
		if (jni_check(env) && decor) {
			cls = (*env)->FindClass(env, "android/view/View");
			m = jni_check(env) ? (*env)->GetMethodID(env, cls, "getRootWindowInsets", "()Landroid/view/WindowInsets;") : NULL;
			insets = jni_check(env) && m ? (*env)->CallObjectMethod(env, decor, m) : NULL;
			if (jni_check(env) && insets && activity->sdkVersion >= 31) {
				/* WindowInsets.getRoundedCorner(position).getRadius() */
				jclass wi = (*env)->FindClass(env, "android/view/WindowInsets");
				jmethodID get = jni_check(env) && wi ?
					(*env)->GetMethodID(env, wi, "getRoundedCorner", "(I)Landroid/view/RoundedCorner;") : NULL;
				jclass rcls = jni_check(env) && get ? (*env)->FindClass(env, "android/view/RoundedCorner") : NULL;
				jmethodID radius = jni_check(env) && rcls ? (*env)->GetMethodID(env, rcls, "getRadius", "()I") : NULL;
				for (i = 0; i < 4 && jni_check(env) && radius; i++) {
					jobject corner = (*env)->CallObjectMethod(env, insets, get, (jint) i);
					if (!jni_check(env)) break;
					rc[i] = 0; /* no rounded corner there */
					if (corner) {
						int r = (*env)->CallIntMethod(env, corner, radius);
						if (jni_check(env) && r > 0 && r < 4096) rc[i] = r;
						(*env)->DeleteLocalRef(env, corner);
					}
				}
			}
			if (jni_check(env) && insets) {
				cls = (*env)->FindClass(env, "android/view/WindowInsets");
				m = jni_check(env) ? (*env)->GetMethodID(env, cls, "getDisplayCutout", "()Landroid/view/DisplayCutout;") : NULL;
				cutout = jni_check(env) && m ? (*env)->CallObjectMethod(env, insets, m) : NULL;
				if (jni_check(env) && cutout) {
					cls = (*env)->FindClass(env, "android/view/DisplayCutout");
					for (i = 0; i < 4 && jni_check(env); i++) {
						m = (*env)->GetMethodID(env, cls, names[i], "()I");
						if (!jni_check(env) || !m) break;
						v[i] = (*env)->CallIntMethod(env, cutout, m);
						if (!jni_check(env) || v[i] < 0 || v[i] > 4096) v[i] = 0;
					}
				}
			}
		}
	}
	(*env)->PopLocalFrame(env, NULL);
	if (v[0] != cut_insets[0] || v[1] != cut_insets[1] || v[2] != cut_insets[2] || v[3] != cut_insets[3]) {
		for (i = 0; i < 4; i++) cut_insets[i] = v[i];
		LOGI("display cutout: safe insets left %d top %d right %d bottom %d", v[0], v[1], v[2], v[3]);
	}
	if (activity->sdkVersion >= 31 && (rc[0] != corner_radii[0] || rc[1] != corner_radii[1] ||
			rc[2] != corner_radii[2] || rc[3] != corner_radii[3])) {
		for (i = 0; i < 4; i++) corner_radii[i] = rc[i];
		LOGI("rounded corners: radii %d %d %d %d", rc[0], rc[1], rc[2], rc[3]);
	}
}

static void update_cutout(ANativeActivity *activity)
{
	update_cutout_env(activity->env, activity);
}

static JNIEnv *game_thread_env(void)
{
	JNIEnv *env = NULL;
	JavaVM *vm = app.activity->vm;
	if ((*vm)->GetEnv(vm, (void **) &env, JNI_VERSION_1_6) == JNI_OK) return env;
	if ((*vm)->AttachCurrentThread(vm, &env, NULL) != JNI_OK) return NULL;
	return env;
}

void s3dp_open_url(const char *url)
{
	JNIEnv *env = game_thread_env();
	jclass uri_cls, intent_cls, act_cls;
	jmethodID parse, ctor, add_flags, start;
	jobject uri, intent;
	if (!env || !url) return;
	if ((*env)->PushLocalFrame(env, 16) != 0) { jni_check(env); return; }
	uri_cls = (*env)->FindClass(env, "android/net/Uri");
	parse = (*env)->GetStaticMethodID(env, uri_cls, "parse", "(Ljava/lang/String;)Landroid/net/Uri;");
	uri = (*env)->CallStaticObjectMethod(env, uri_cls, parse, (*env)->NewStringUTF(env, url));
	if (!jni_check(env) || !uri) goto out;
	intent_cls = (*env)->FindClass(env, "android/content/Intent");
	ctor = (*env)->GetMethodID(env, intent_cls, "<init>", "(Ljava/lang/String;Landroid/net/Uri;)V");
	intent = (*env)->NewObject(env, intent_cls, ctor, (*env)->NewStringUTF(env, "android.intent.action.VIEW"), uri);
	if (!jni_check(env) || !intent) goto out;
	add_flags = (*env)->GetMethodID(env, intent_cls, "addFlags", "(I)Landroid/content/Intent;");
	(*env)->CallObjectMethod(env, intent, add_flags, 0x10000000); /* FLAG_ACTIVITY_NEW_TASK */
	jni_check(env);
	act_cls = (*env)->GetObjectClass(env, app.activity->clazz);
	start = (*env)->GetMethodID(env, act_cls, "startActivity", "(Landroid/content/Intent;)V");
	(*env)->CallVoidMethod(env, app.activity->clazz, start, intent);
	jni_check(env); /* no browser installed -> ActivityNotFoundException */
out:
	(*env)->PopLocalFrame(env, NULL);
}

void s3dp_show_keyboard(int show)
{
	/* a real text editor view for the keyboard (android_net.c), or - without
	 * the helper classes - NativeActivity's own (often ignored) request */
	if (s3dp_android_text_input(show)) return;
	if (show) ANativeActivity_showSoftInput(app.activity, ANATIVEACTIVITY_SHOW_SOFT_INPUT_FORCED);
	else ANativeActivity_hideSoftInput(app.activity, 0);
}


static jobject pace_service(JNIEnv *env, jclass act_cls, const char *name);

/* A short buzz: a tick under a button, a thump when the player's tank is
 * hit.  The system's Vibrator service, looked up once; the game says with
 * s3dp_set_vibration whether the player wants it.  (Needs the VIBRATE
 * permission, a normal one; without a vibrator - tablets - nothing happens.) */
static int vibration_wanted = 1;

void s3dp_set_vibration(int on) { vibration_wanted = on; }

void s3dp_vibrate(int ms)
{
	static jobject vibrator;
	static jmethodID vibrate;
	static int tried;
	JNIEnv *env;
	if (ms <= 0 || !vibration_wanted || !app.activity) return;
	env = game_thread_env();
	if (!env) return;
	if (!tried) {
		jclass act_cls, vib_cls;
		jobject o;
		tried = 1;
		if ((*env)->PushLocalFrame(env, 16) != 0) { jni_check(env); return; }
		act_cls = (*env)->GetObjectClass(env, app.activity->clazz);
		o = pace_service(env, act_cls, "vibrator");
		vib_cls = o ? (*env)->FindClass(env, "android/os/Vibrator") : NULL;
		if (o && jni_check(env) && vib_cls) {
			jmethodID has = (*env)->GetMethodID(env, vib_cls, "hasVibrator", "()Z");
			if (jni_check(env) && has && (*env)->CallBooleanMethod(env, o, has) && jni_check(env)) {
				vibrate = (*env)->GetMethodID(env, vib_cls, "vibrate", "(J)V");
				if (jni_check(env) && vibrate) vibrator = (*env)->NewGlobalRef(env, o);
			}
		}
		(*env)->PopLocalFrame(env, NULL);
		LOGI("vibration: %s", vibrator ? "available" : "not available");
	}
	if (!vibrator || !vibrate) return;
	(*env)->CallVoidMethod(env, vibrator, vibrate, (jlong) ms);
	jni_check(env);
}
static void (*pause_hook)(void);
void s3dp_set_pause_hook(void (*hook)(void)) { pause_hook = hook; }
const char *s3dp_platform_name(void) { return "android"; }

unsigned int s3dp_ticks(void)
{
	struct timespec t;
	clock_gettime(CLOCK_MONOTONIC, &t);
	return (unsigned int) ((t.tv_sec - app.t0.tv_sec) * 1000 + (t.tv_nsec - app.t0.tv_nsec) / 1000000);
}

/* ------------------------------------------------------------------ */
/* event queue (game thread)                                            */

static s3dp_event *evq_push(int type)
{
	s3dp_event *ev;
	int next = (app.evq_head + 1) % EVQ_SIZE;
	if (next == app.evq_tail) return NULL; /* full: drop */
	ev = &app.evq[app.evq_head];
	memset(ev, 0, sizeof(*ev));
	ev->type = type;
	ev->time_ms = s3dp_ticks();
	app.evq_head = next;
	return ev;
}

/* ------------------------------------------------------------------ */
/* keys                                                                 */

/* SDL 1.2 keysym values used below (from SDL_keysym.h) */
enum {
	K_BACKSPACE = 8, K_TAB = 9, K_RETURN = 13, K_ESCAPE = 27, K_SPACE = 32, K_DELETE = 127,
	K_KP0 = 256, K_KP_PERIOD = 266, K_KP_DIVIDE = 267, K_KP_MULTIPLY = 268, K_KP_MINUS = 269,
	K_KP_PLUS = 270, K_KP_ENTER = 271, K_UP = 273, K_DOWN = 274, K_RIGHT = 275, K_LEFT = 276,
	K_INSERT = 277, K_HOME = 278, K_END = 279, K_PAGEUP = 280, K_PAGEDOWN = 281, K_F1 = 282,
	K_RSHIFT = 303, K_LSHIFT = 304, K_RCTRL = 305, K_LCTRL = 306, K_RALT = 307, K_LALT = 308
};

static void map_key(int code, int shift, int *sym, int *uni)
{
	static const char digits_shift[] = ")!@#$%^&*(";
	*sym = 0; *uni = 0;
	if (code >= AKEYCODE_A && code <= AKEYCODE_Z) {
		*sym = 'a' + (code - AKEYCODE_A);
		*uni = shift ? 'A' + (code - AKEYCODE_A) : *sym;
		return;
	}
	if (code >= AKEYCODE_0 && code <= AKEYCODE_9) {
		*sym = '0' + (code - AKEYCODE_0);
		*uni = shift ? digits_shift[code - AKEYCODE_0] : *sym;
		return;
	}
	if (code >= AKEYCODE_F1 && code <= AKEYCODE_F12) { *sym = K_F1 + (code - AKEYCODE_F1); return; }
	if (code >= AKEYCODE_NUMPAD_0 && code <= AKEYCODE_NUMPAD_9) {
		*sym = K_KP0 + (code - AKEYCODE_NUMPAD_0); *uni = '0' + (code - AKEYCODE_NUMPAD_0); return;
	}
	switch (code) {
	case AKEYCODE_SPACE: *sym = K_SPACE; *uni = ' '; break;
	case AKEYCODE_ENTER: case AKEYCODE_DPAD_CENTER: *sym = K_RETURN; *uni = '\r'; break;
	case AKEYCODE_DEL: *sym = K_BACKSPACE; *uni = '\b'; break;
	case AKEYCODE_FORWARD_DEL: *sym = K_DELETE; break;
	case AKEYCODE_TAB: *sym = K_TAB; *uni = '\t'; break;
	case AKEYCODE_BACK: case AKEYCODE_ESCAPE: case AKEYCODE_MENU: case AKEYCODE_BUTTON_B:
	case AKEYCODE_BUTTON_START: *sym = K_ESCAPE; *uni = 27; break;
	case AKEYCODE_DPAD_UP: *sym = K_UP; break;
	case AKEYCODE_DPAD_DOWN: *sym = K_DOWN; break;
	case AKEYCODE_DPAD_LEFT: *sym = K_LEFT; break;
	case AKEYCODE_DPAD_RIGHT: *sym = K_RIGHT; break;
	case AKEYCODE_SHIFT_LEFT: *sym = K_LSHIFT; break;
	case AKEYCODE_SHIFT_RIGHT: *sym = K_RSHIFT; break;
	case AKEYCODE_CTRL_LEFT: *sym = K_LCTRL; break;
	case AKEYCODE_CTRL_RIGHT: *sym = K_RCTRL; break;
	case AKEYCODE_ALT_LEFT: *sym = K_LALT; break;
	case AKEYCODE_ALT_RIGHT: *sym = K_RALT; break;
	case AKEYCODE_PAGE_UP: case AKEYCODE_BUTTON_R1: *sym = K_PAGEUP; break;
	case AKEYCODE_PAGE_DOWN: case AKEYCODE_BUTTON_L1: *sym = K_PAGEDOWN; break;
	case AKEYCODE_MOVE_HOME: *sym = K_HOME; break;
	case AKEYCODE_MOVE_END: *sym = K_END; break;
	case AKEYCODE_INSERT: *sym = K_INSERT; break;
	case AKEYCODE_BUTTON_A: *sym = K_SPACE; break;     /* fire */
	case AKEYCODE_BUTTON_X: *sym = K_TAB; break;       /* next weapon */
	case AKEYCODE_COMMA: *sym = ','; *uni = shift ? '<' : ','; break;
	case AKEYCODE_PERIOD: *sym = '.'; *uni = shift ? '>' : '.'; break;
	case AKEYCODE_MINUS: *sym = '-'; *uni = shift ? '_' : '-'; break;
	case AKEYCODE_EQUALS: *sym = '='; *uni = shift ? '+' : '='; break;
	case AKEYCODE_LEFT_BRACKET: *sym = '['; *uni = shift ? '{' : '['; break;
	case AKEYCODE_RIGHT_BRACKET: *sym = ']'; *uni = shift ? '}' : ']'; break;
	case AKEYCODE_BACKSLASH: *sym = '\\'; *uni = shift ? '|' : '\\'; break;
	case AKEYCODE_SEMICOLON: *sym = ';'; *uni = shift ? ':' : ';'; break;
	case AKEYCODE_APOSTROPHE: *sym = '\''; *uni = shift ? '"' : '\''; break;
	case AKEYCODE_SLASH: *sym = '/'; *uni = shift ? '?' : '/'; break;
	case AKEYCODE_GRAVE: *sym = '`'; *uni = shift ? '~' : '`'; break;
	case AKEYCODE_AT: *sym = '2'; *uni = '@'; break;
	case AKEYCODE_PLUS: *sym = '='; *uni = '+'; break;
	case AKEYCODE_STAR: *sym = '8'; *uni = '*'; break;
	case AKEYCODE_POUND: *sym = '3'; *uni = '#'; break;
	case AKEYCODE_NUMPAD_DIVIDE: *sym = K_KP_DIVIDE; *uni = '/'; break;
	case AKEYCODE_NUMPAD_MULTIPLY: *sym = K_KP_MULTIPLY; *uni = '*'; break;
	case AKEYCODE_NUMPAD_SUBTRACT: *sym = K_KP_MINUS; *uni = '-'; break;
	case AKEYCODE_NUMPAD_ADD: *sym = K_KP_PLUS; *uni = '+'; break;
	case AKEYCODE_NUMPAD_DOT: *sym = K_KP_PERIOD; *uni = '.'; break;
	case AKEYCODE_NUMPAD_ENTER: *sym = K_KP_ENTER; *uni = '\r'; break;
	default: break;
	}
}

static int handle_key(AInputEvent *event)
{
	int code = AKeyEvent_getKeyCode(event);
	int action = AKeyEvent_getAction(event);
	int meta = AKeyEvent_getMetaState(event);
	int sym, uni;
	s3dp_event *ev;
	switch (code) { /* leave these to the system */
	case AKEYCODE_VOLUME_UP: case AKEYCODE_VOLUME_DOWN: case AKEYCODE_VOLUME_MUTE:
	case AKEYCODE_POWER: case AKEYCODE_HOME: case AKEYCODE_CAMERA: case AKEYCODE_APP_SWITCH:
		return 0;
	}
	if (action == AKEY_EVENT_ACTION_MULTIPLE) return 0;
	map_key(code, (meta & AMETA_SHIFT_ON) != 0, &sym, &uni);
	if (!sym) return 0;
	ev = evq_push(S3DP_EV_KEY);
	if (ev) {
		ev->action = action == AKEY_EVENT_ACTION_DOWN ? 1 : 0;
		ev->sym = sym;
		ev->unicode = ev->action ? uni : 0;
	}
	return 1;
}

/* ------------------------------------------------------------------ */
/* touch & mouse                                                        */

static void push_touch(int action, AInputEvent *e, size_t i)
{
	s3dp_event *ev = evq_push(S3DP_EV_TOUCH);
	if (!ev) return;
	ev->action = action;
	ev->id = AMotionEvent_getPointerId(e, i);
	ev->x = AMotionEvent_getX(e, i) * app.to_buf_x;
	ev->y = AMotionEvent_getY(e, i) * app.to_buf_y;
}

static int handle_mouse(AInputEvent *e, int action)
{
	float x = AMotionEvent_getX(e, 0) * app.to_buf_x;
	float y = AMotionEvent_getY(e, 0) * app.to_buf_y;
	int buttons = AMotionEvent_getButtonState(e);
	int b;
	s3dp_event *ev;
	if (action == AMOTION_EVENT_ACTION_SCROLL) {
		float v = AMotionEvent_getAxisValue(e, AMOTION_EVENT_AXIS_VSCROLL, 0);
		if (v != 0 && (ev = evq_push(S3DP_EV_WHEEL)) != NULL) ev->y = v;
		return 1;
	}
	/* touchpads/older devices report a plain DOWN/UP without button state */
	if (buttons == 0 && action == AMOTION_EVENT_ACTION_DOWN) buttons = AMOTION_EVENT_BUTTON_PRIMARY;
	if (action == AMOTION_EVENT_ACTION_UP) buttons = 0;
	if ((ev = evq_push(S3DP_EV_MOUSE)) != NULL) { ev->action = 2; ev->x = x; ev->y = y; }
	for (b = 0; b < 3; b++) {
		static const int amask[3] = { AMOTION_EVENT_BUTTON_PRIMARY, AMOTION_EVENT_BUTTON_TERTIARY,
			AMOTION_EVENT_BUTTON_SECONDARY };
		int was = (app.mouse_buttons & amask[b]) != 0, now = (buttons & amask[b]) != 0;
		if (was != now && (ev = evq_push(S3DP_EV_MOUSE)) != NULL) {
			ev->action = now;
			ev->button = b + 1; /* SDL: 1 left, 2 middle, 3 right */
			ev->x = x; ev->y = y;
		}
	}
	app.mouse_buttons = buttons;
	return 1;
}

static int handle_motion(AInputEvent *e)
{
	int32_t action = AMotionEvent_getAction(e);
	int32_t masked = action & AMOTION_EVENT_ACTION_MASK;
	size_t idx = (size_t) ((action & AMOTION_EVENT_ACTION_POINTER_INDEX_MASK) >> AMOTION_EVENT_ACTION_POINTER_INDEX_SHIFT);
	size_t i, n = AMotionEvent_getPointerCount(e);
	int source = AInputEvent_getSource(e);

	if (source == AINPUT_SOURCE_MOUSE || AMotionEvent_getToolType(e, 0) == AMOTION_EVENT_TOOL_TYPE_MOUSE)
		return handle_mouse(e, masked);

	switch (masked) {
	case AMOTION_EVENT_ACTION_DOWN:
	case AMOTION_EVENT_ACTION_POINTER_DOWN:
		push_touch(S3DP_TOUCH_DOWN, e, idx);
		break;
	case AMOTION_EVENT_ACTION_UP:
	case AMOTION_EVENT_ACTION_POINTER_UP:
		push_touch(S3DP_TOUCH_UP, e, idx);
		break;
	case AMOTION_EVENT_ACTION_MOVE:
		for (i = 0; i < n; i++) push_touch(S3DP_TOUCH_MOVE, e, i);
		break;
	case AMOTION_EVENT_ACTION_CANCEL:
		for (i = 0; i < n; i++) push_touch(S3DP_TOUCH_CANCEL, e, i);
		break;
	default:
		return 0;
	}
	return 1;
}

static void process_input(void)
{
	AInputEvent *event = NULL;
	if (!app.input_queue) return;
	while (AInputQueue_getEvent(app.input_queue, &event) >= 0) {
		int handled = 0;
		if (AInputQueue_preDispatchEvent(app.input_queue, event)) continue;
		if (AInputEvent_getType(event) == AINPUT_EVENT_TYPE_KEY) handled = handle_key(event);
		else if (AInputEvent_getType(event) == AINPUT_EVENT_TYPE_MOTION) handled = handle_motion(event);
		if (handled) pace.last_input_ms = s3dp_ticks();
		AInputQueue_finishEvent(app.input_queue, event, handled);
	}
}

/* ------------------------------------------------------------------ */
/* EGL                                                                  */

static char cfg_path[700];       /* s3d_android.cfg that is in use */
static int render_height_setting = 900;
static int samples_setting = 0;  /* multisampling for the window surface */
static int orientation_setting = S3DP_ORIENT_AUTO;
static int cfg_loaded;

static void write_cfg(void)
{
	FILE *f;
	if (!cfg_path[0]) return;
	if ((f = fopen(cfg_path, "w")) == NULL) { LOGW("cannot write %s", cfg_path); return; }
	fprintf(f, "# Scorched3D Android settings (read when the game starts)\n"
		"# Height of the 3D render buffer in pixels (0 = native resolution).\n"
		"# Lower is faster and saves battery; the picture is scaled to the screen.\n"
		"render_height=%d\n"
		"# Multisample anti-aliasing of the window: 0, 2 or 4.\n"
		"samples=%d\n"
		"# Screen orientation: 0 = as the phone is held, 1 = landscape, 2 = portrait.\n"
		"orientation=%d\n"
		"# All three are also set in the game: Settings > Display.\n",
		render_height_setting, samples_setting, orientation_setting);
	fclose(f);
}

/* s3d_android.cfg, looked for in the app's external files directory first
 * (reachable over USB: Android/data/<package>/files) and then in internal
 * storage; the game's settings screen writes it */
static void load_cfg(void)
{
	int i;
	char line[128];
	const char *dirs[2];
	FILE *f = NULL;
	if (cfg_loaded) return;
	cfg_loaded = 1;
	dirs[0] = app.activity->externalDataPath;
	dirs[1] = app.internal_path;
	for (i = 0; i < 2 && !f; i++) {
		if (!dirs[i] || !dirs[i][0]) continue;
		snprintf(cfg_path, sizeof(cfg_path), "%s/s3d_android.cfg", dirs[i]);
		f = fopen(cfg_path, "r");
	}
	if (f) {
		while (fgets(line, sizeof(line), f)) {
			sscanf(line, "render_height=%d", &render_height_setting);
			sscanf(line, "samples=%d", &samples_setting);
			sscanf(line, "orientation=%d", &orientation_setting);
		}
		fclose(f);
		if (orientation_setting < 0 || orientation_setting > 2) orientation_setting = S3DP_ORIENT_AUTO;
		LOGI("settings from %s: render_height=%d samples=%d orientation=%d", cfg_path,
			render_height_setting, samples_setting, orientation_setting);
		return;
	}
	cfg_path[0] = 0;
	for (i = 0; i < 2 && !cfg_path[0]; i++) {
		FILE *t;
		if (!dirs[i] || !dirs[i][0]) continue;
		mkdirs(dirs[i]);
		snprintf(cfg_path, sizeof(cfg_path), "%s/s3d_android.cfg", dirs[i]);
		if ((t = fopen(cfg_path, "a")) == NULL) { cfg_path[0] = 0; continue; }
		fclose(t);
		write_cfg();
	}
}

static int render_target_height(void)
{
	/* Render at a reduced resolution on very dense screens: the compositor
	 * scales the buffer up for free and the GPU (and gl4es) do less work. */
	load_cfg();
	return render_height_setting;
}

int s3dp_get_render_height(void) { return render_height_setting; }

void s3dp_set_render_height(int height)
{
	if (height < 0) height = 0;
	if (height == render_height_setting) return;
	render_height_setting = height;
	write_cfg();
	LOGI("render height %d from the next start", height);
}

void s3dp_set_samples(int samples)
{
	samples = samples <= 0 ? 0 : samples < 4 ? 2 : 4;
	if (samples == samples_setting) return;
	samples_setting = samples;
	write_cfg();
	LOGI("%dx multisampling from the next start", samples);
}

/* The window's real size.  Once a buffer size is set with
 * ANativeWindow_setBuffersGeometry() the getters report that instead, so the
 * fixed size is cleared for the query and put back (between two frames). */
static void query_window_size(ANativeWindow *win, int *w, int *h)
{
	EGLint format = 0;
	ANativeWindow_setBuffersGeometry(win, 0, 0, 0);
	*w = ANativeWindow_getWidth(win);
	*h = ANativeWindow_getHeight(win);
	if (app.buf_w > 0) {
		if (app.dpy != EGL_NO_DISPLAY) eglGetConfigAttrib(app.dpy, app.config, EGL_NATIVE_VISUAL_ID, &format);
		ANativeWindow_setBuffersGeometry(win, app.buf_w, app.buf_h, format);
	}
}

/* touches arrive in window coordinates, the game wants buffer pixels */
static void update_touch_mapping(int w, int h)
{
	if (w <= 0 || h <= 0 || app.buf_w <= 0) return;
	app.win_w = w;
	app.win_h = h;
	app.to_buf_x = (float) app.buf_w / (float) w;
	app.to_buf_y = (float) app.buf_h / (float) h;
}

/* The render buffer for a window of w x h: the "render resolution" setting
 * limits the short side (900 lines in landscape and 900 columns in
 * portrait), the compositor scales the buffer up to the window. */
static void buffer_size_for(int w, int h, int *bw, int *bh)
{
	int target = render_target_height(), shortside = w < h ? w : h;
	if (target <= 0 || target >= shortside) {
		*bw = w;
		*bh = h;
	} else {
		*bw = (int) ((long long) w * target / shortside);
		*bh = (int) ((long long) h * target / shortside);
	}
}

static void compute_buffer_size(ANativeWindow *win)
{
	int w, h;
	query_window_size(win, &w, &h);
	app.phys_w = w;
	app.phys_h = h;
	buffer_size_for(w, h, &app.buf_w, &app.buf_h);
	update_touch_mapping(w, h);
	LOGI("display %dx%d, render buffer %dx%d", app.phys_w, app.phys_h, app.buf_w, app.buf_h);
}

static int create_surface(void);
static void destroy_surface(void);

/* The window changed size: the phone was rotated, or split screen.  When the
 * shape changes the render buffer follows (a new surface; the GL context and
 * everything in it stay) and the game is told (S3DP_EV_RESIZE). */
static void window_resized(ANativeWindow *win)
{
	int w, h, bw, bh;
	query_window_size(win, &w, &h);
	if (w <= 0 || h <= 0 || (w == app.win_w && h == app.win_h)) return;
	buffer_size_for(w, h, &bw, &bh);
	app.phys_w = w;
	app.phys_h = h;
	if (bw != app.buf_w || bh != app.buf_h) {
		s3dp_event *ev;
		int had_surface = app.surface != EGL_NO_SURFACE;
		if (had_surface) destroy_surface();
		app.buf_w = bw;
		app.buf_h = bh;
		if (had_surface && app.gl_ready) create_surface(); /* sets the new geometry */
		else {
			EGLint format = 0;
			if (app.dpy != EGL_NO_DISPLAY) eglGetConfigAttrib(app.dpy, app.config, EGL_NATIVE_VISUAL_ID, &format);
			ANativeWindow_setBuffersGeometry(win, bw, bh, format);
		}
		if ((ev = evq_push(S3DP_EV_RESIZE)) != NULL) {
			ev->x = (float) bw;
			ev->y = (float) bh;
		}
		LOGI("window now %dx%d, render buffer %dx%d", w, h, bw, bh);
	} else LOGI("window now %dx%d (render buffer stays %dx%d)", w, h, app.buf_w, app.buf_h);
	update_touch_mapping(w, h);
}

/* Activity.setRequestedOrientation(): FULL_USER (13) follows the phone's
 * auto-rotate setting, SENSOR_LANDSCAPE (6) / SENSOR_PORTRAIT (7) keep one
 * orientation (either way up). */
static void apply_orientation(JNIEnv *env)
{
	static const int values[3] = { 13, 6, 7 };
	jclass cls;
	jmethodID m;
	if (!env || !app.activity) return;
	if ((*env)->PushLocalFrame(env, 8) != 0) { jni_check(env); return; }
	cls = (*env)->GetObjectClass(env, app.activity->clazz);
	m = (*env)->GetMethodID(env, cls, "setRequestedOrientation", "(I)V");
	if (jni_check(env) && m) {
		(*env)->CallVoidMethod(env, app.activity->clazz, m, values[orientation_setting]);
		jni_check(env);
	}
	(*env)->PopLocalFrame(env, NULL);
}

void s3dp_set_orientation(int orientation)
{
	if (orientation < 0 || orientation > 2) orientation = S3DP_ORIENT_AUTO;
	if (orientation == orientation_setting) return;
	orientation_setting = orientation;
	write_cfg();
	LOGI("orientation %d", orientation);
	apply_orientation(game_thread_env());
}

int s3dp_get_orientation(void) { return orientation_setting; }

void s3dp_get_corner_radii(int radii[4])
{
	float k = app.to_buf_y > 0.0f ? app.to_buf_y : 1.0f;
	int i;
	for (i = 0; i < 4; i++) radii[i] = corner_radii[i] < 0 ? -1 : (int) (corner_radii[i] * k + 0.5f);
}

void s3dp_get_safe_insets(int *left, int *top, int *right, int *bottom)
{
	float sx = app.to_buf_x > 0.0f ? app.to_buf_x : 1.0f, sy = app.to_buf_y > 0.0f ? app.to_buf_y : 1.0f;
	*left = (int) (cut_insets[0] * sx + 0.5f);
	*top = (int) (cut_insets[1] * sy + 0.5f);
	*right = (int) (cut_insets[2] * sx + 0.5f);
	*bottom = (int) (cut_insets[3] * sy + 0.5f);
}

/* After a configuration change (the phone turned) the window gets its new
 * size a little later, and NativeActivity only reports a resize when the
 * size it sees changes - which, with a fixed buffer size set, it may not.
 * So the window is looked at for a while after every configuration change
 * (and after every layout of the content view). */
static void watch_window_size(unsigned int ms)
{
	unsigned int until = s3dp_ticks() + ms;
	if ((int) (until - app.resize_watch_until) > 0) app.resize_watch_until = until;
	app.resize_watch_last = 0;
}

static void check_window_size(void)
{
	unsigned int now;
	if (!app.resize_watch_until || !app.window) return;
	now = s3dp_ticks();
	if ((int) (now - app.resize_watch_until) >= 0) {
		app.resize_watch_until = 0;
		window_resized(app.window);
		return;
	}
	if (app.resize_watch_last && now - app.resize_watch_last < 100) return;
	app.resize_watch_last = now;
	window_resized(app.window);
}

/* ------------------------------------------------------------------ */
/* audio: OpenAL keeps mixing while we are in the background unless told */

static void pause_audio(int pause)
{
	ALCcontext *ctx;
	ALCdevice *dev;
	if (pause == app.audio_paused) return;
	ctx = alcGetCurrentContext();
	dev = ctx ? alcGetContextsDevice(ctx) : NULL;
	if (!dev || !alcIsExtensionPresent(dev, "ALC_SOFT_pause_device")) return;
	if (pause) alcDevicePauseSOFT(dev);
	else alcDeviceResumeSOFT(dev);
	app.audio_paused = pause;
}

static int create_surface(void)
{
	EGLint format = 0;
	if (!app.window) return -1;
	eglGetConfigAttrib(app.dpy, app.config, EGL_NATIVE_VISUAL_ID, &format);
	ANativeWindow_setBuffersGeometry(app.window, app.buf_w, app.buf_h, format);
	app.surface = eglCreateWindowSurface(app.dpy, app.config, app.window, NULL);
	if (app.surface == EGL_NO_SURFACE) {
		LOGE("eglCreateWindowSurface failed 0x%x", eglGetError());
		return -1;
	}
	if (!eglMakeCurrent(app.dpy, app.surface, app.surface, app.ctx)) {
		EGLint err = eglGetError();
		LOGE("eglMakeCurrent failed 0x%x", err);
		if (err == EGL_CONTEXT_LOST) {
			LOGE("GL context lost, restarting is the only option");
			_exit(0);
		}
		return -1;
	}
	/* vsync on; lower frame rates come from waiting whole refreshes (window
	 * surfaces clamp swap intervals above 1 to 1) */
	eglSwapInterval(app.dpy, 1);
	/* a new surface: vote its frame rate again, start a new cadence */
	pace.voted_window = NULL;
	pace.frame_start_ns = mono_ns();
	pace.stamped = 0;
	pace.dirty = 1;
	return 0;
}

static void destroy_surface(void)
{
	if (app.dpy == EGL_NO_DISPLAY) return;
	eglMakeCurrent(app.dpy, EGL_NO_SURFACE, EGL_NO_SURFACE, EGL_NO_CONTEXT);
	if (app.surface != EGL_NO_SURFACE) eglDestroySurface(app.dpy, app.surface);
	app.surface = EGL_NO_SURFACE;
}

/* ------------------------------------------------------------------ */
/* commands from the UI thread                                          */

static int read_cmd(void)
{
	int8_t cmd;
	if (read(app.msgread, &cmd, sizeof(cmd)) == sizeof(cmd)) return cmd;
	return -1;
}

/* gl4es: write its archive of shader binaries if it grew (normally done at
 * exit, which an Android app never reaches in an orderly way) */
void fpe_writePSA(void);
static void save_shader_cache(void)
{
	if (app.gl_ready) fpe_writePSA();
}

static void process_cmd(int cmd)
{
	switch (cmd) {
	case CMD_INPUT_CHANGED:
		pthread_mutex_lock(&app.mutex);
		if (app.input_queue) AInputQueue_detachLooper(app.input_queue);
		app.input_queue = app.pending_input_queue;
		if (app.input_queue)
			AInputQueue_attachLooper(app.input_queue, app.looper, LOOPER_ID_INPUT, NULL, NULL);
		pthread_cond_broadcast(&app.cond);
		pthread_mutex_unlock(&app.mutex);
		break;
	case CMD_INIT_WINDOW:
		pthread_mutex_lock(&app.mutex);
		app.window = app.pending_window;
		pthread_cond_broadcast(&app.cond);
		pthread_mutex_unlock(&app.mutex);
		if (app.window) {
			if (!app.phys_w) compute_buffer_size(app.window);
			else window_resized(app.window);
		}
		if (app.window && app.gl_ready) create_surface();
		app.has_window = app.window != NULL;
		break;
	case CMD_WINDOW_RESIZED:
		if (app.window) window_resized(app.window);
		watch_window_size(600);
		break;
	case CMD_CONFIG_CHANGED:
		if (app.window) window_resized(app.window);
		watch_window_size(3000);
		break;
	case CMD_TERM_WINDOW:
		destroy_surface();
		pthread_mutex_lock(&app.mutex);
		app.window = NULL;
		app.has_window = 0;
		pthread_cond_broadcast(&app.cond);
		pthread_mutex_unlock(&app.mutex);
		break;
	case CMD_GAINED_FOCUS:
	case CMD_LOST_FOCUS: {
		s3dp_event *ev;
		app.focused = cmd == CMD_GAINED_FOCUS;
		if ((ev = evq_push(S3DP_EV_FOCUS)) != NULL) ev->action = app.focused;
		break;
	}
	case CMD_RESUME: app.resumed = 1; pause_audio(0); break;
	case CMD_PAUSE:
		app.resumed = 0;
		pause_audio(1);
		save_shader_cache();
		/* (the game saves what it can continue from) */
		if (pause_hook) pause_hook();
		break;
	case CMD_DESTROY:
		app.destroy_requested = 1;
		evq_push(S3DP_EV_QUIT);
		break;
	default:
		break;
	}
}

static void pump_commands_only(void)
{
	int ident, fd, events;
	void *data;
	while ((ident = ALooper_pollOnce(0, &fd, &events, &data)) >= 0) {
		if (ident == LOOPER_ID_MAIN) process_cmd(read_cmd());
		else if (ident == LOOPER_ID_INPUT) process_input();
	}
}

/* ------------------------------------------------------------------ */
/* frame pacing and power                                               */
/*
 * The game asks for a frame rate every frame (s3dp_set_target_fps): its full
 * rate while something moves, less while the picture is still.  The swap
 * interval stays 1 and lower rates come from waiting a whole number of
 * display refreshes between frames:
 *  - ANativeWindow_setFrameRate() (Android 11+) tells the compositor what is
 *    drawn, so a 90/120 Hz panel can switch down to 60 Hz (LTPO panels even
 *    lower) when that is all the game needs - only where the switch is
 *    seamless;
 *  - EGL_ANDROID_presentation_time gives every frame a fixed slot on the
 *    display, so waiting does not judder;
 *  - the wait is an ALooper poll, a touch ends it at once.
 * Battery Saver caps the rate - the phone's, or Android's "battery" mode for
 * this game, which is the same wish put another way - and nothing else does:
 * up to version 25 a phone that Android called warm or hot was held to 30 and
 * 20 frames a second as well; version 26 took that out ("Only keep battery
 * saver").
 */

#define ANW_FRAME_RATE_COMPAT_DEFAULT 0
#define ANW_CHANGE_FRAME_RATE_ONLY_IF_SEAMLESS 0
#define PRESENT_AS_SOON_AS_POSSIBLE INT64_MIN /* NATIVE_WINDOW_TIMESTAMP_AUTO */

static void *platform_symbol(const char *lib, const char *name)
{
	void *h = dlopen(lib, RTLD_NOW);
	void *p = h ? dlsym(h, name) : NULL;
	return p ? p : dlsym(RTLD_DEFAULT, name);
}

/* game thread, once EGL is initialised */
static void pace_init(void)
{
	const char *ext = eglQueryString(app.dpy, EGL_EXTENSIONS);
	int sdk = app.activity->sdkVersion;
	if (sdk >= 30)
		pace.set_frame_rate = (pfn_set_frame_rate) platform_symbol("libnativewindow.so",
			"ANativeWindow_setFrameRate");
	if (sdk >= 31)
		pace.set_frame_rate_strategy = (pfn_set_frame_rate_strategy) platform_symbol("libnativewindow.so",
			"ANativeWindow_setFrameRateWithChangeStrategy");
	if (ext && strstr(ext, "EGL_ANDROID_presentation_time"))
		pace.presentation_time = (pfn_presentation_time) eglGetProcAddress("eglPresentationTimeANDROID");
	LOGI("frame pacing: display rate votes %s, presentation times %s",
		pace.set_frame_rate ? "on" : "off (Android 10 or older)", pace.presentation_time ? "on" : "off");
	pace.stats_ns = mono_ns();
	pace.dirty = 1;
}

static jobject pace_service(JNIEnv *env, jclass act_cls, const char *name)
{
	jmethodID m = (*env)->GetMethodID(env, act_cls, "getSystemService", "(Ljava/lang/String;)Ljava/lang/Object;");
	jobject o;
	if (!jni_check(env) || !m) return NULL;
	o = (*env)->CallObjectMethod(env, app.activity->clazz, m, (*env)->NewStringUTF(env, name));
	return jni_check(env) ? o : NULL;
}

static jmethodID pace_method(JNIEnv *env, const char *cls_name, const char *name, const char *sig)
{
	jclass cls = (*env)->FindClass(env, cls_name);
	jmethodID m;
	if (!jni_check(env) || !cls) return NULL;
	m = (*env)->GetMethodID(env, cls, name, sig);
	return jni_check(env) ? m : NULL;
}

/* the Java objects asked every few seconds; game thread */
static void pace_jni_init(void)
{
	JNIEnv *env;
	jclass act_cls;
	jmethodID m;
	jobject o;
	int sdk = app.activity->sdkVersion;
	if (pace.jni_done) return;
	pace.jni_done = 1;
	if ((env = game_thread_env()) == NULL) return;
	if ((*env)->PushLocalFrame(env, 32) != 0) { jni_check(env); return; }
	act_cls = (*env)->GetObjectClass(env, app.activity->clazz);

	/* Display.getRefreshRate(): what the display runs at for this window */
	m = (*env)->GetMethodID(env, act_cls, "getWindowManager", "()Landroid/view/WindowManager;");
	o = jni_check(env) && m ? (*env)->CallObjectMethod(env, app.activity->clazz, m) : NULL;
	if (jni_check(env) && o) {
		m = pace_method(env, "android/view/WindowManager", "getDefaultDisplay", "()Landroid/view/Display;");
		o = m ? (*env)->CallObjectMethod(env, o, m) : NULL;
		if (jni_check(env) && o &&
				(m = pace_method(env, "android/view/Display", "getRefreshRate", "()F")) != NULL) {
			pace.display = (*env)->NewGlobalRef(env, o);
			pace.refresh_rate = m;
			if (sdk >= 28) pace.rotation_m = pace_method(env, "android/view/Display", "getRotation", "()I");
		}
	}

	/* PowerManager: Battery Saver (its thermal status is no longer asked
	 * for: version 26) */
	if ((o = pace_service(env, act_cls, "power")) != NULL) {
		pace.power_save = pace_method(env, "android/os/PowerManager", "isPowerSaveMode", "()Z");
		if (pace.power_save) pace.power = (*env)->NewGlobalRef(env, o);
	}

	/* GameManager (Android 12+): the Game Dashboard's battery saving mode */
	if (sdk >= 31 && (o = pace_service(env, act_cls, "game")) != NULL) {
		pace.game_mode = pace_method(env, "android/app/GameManager", "getGameMode", "()I");
		if (pace.game_mode) pace.game = (*env)->NewGlobalRef(env, o);
	}
	(*env)->PopLocalFrame(env, NULL);
}

static void pace_check_display(int64_t now)
{
	JNIEnv *env;
	float r;
	if (now < pace.display_check_ns) return;
	pace.display_check_ns = now + 2000000000LL;
	pace_jni_init();
	if (!pace.display || (env = game_thread_env()) == NULL) return;
	if (pace.rotation_m) {
		/* turned a half (landscape to the other landscape): the camera
		 * hole is on the other side now, but the window keeps its size and
		 * nothing else reports it - look at the cutout for a few seconds */
		int rot = (*env)->CallIntMethod(env, pace.display, pace.rotation_m);
		if (jni_check(env) && rot != pace.rotation) {
			if (pace.rotation >= 0) pace.cutout_checks = 3;
			pace.rotation = rot;
		}
		if (pace.cutout_checks > 0) {
			pace.cutout_checks--;
			update_cutout_env(env, app.activity);
		}
	}
	r = (*env)->CallFloatMethod(env, pace.display, pace.refresh_rate);
	if (!jni_check(env) || !(r >= 20.0f && r <= 500.0f)) return;
	if (fabsf(r - pace.refresh) >= 0.5f) {
		LOGI("display refresh rate %.1f Hz", r);
		pace.refresh = r;
		pace.dirty = 1;
	}
}

static void pace_check_power(int64_t now)
{
	JNIEnv *env;
	int saver = 0, mode = 0, cap = 0;
	const char *why = "";
	if (now < pace.power_check_ns) return;
	pace.power_check_ns = now + 5000000000LL;
	pace_jni_init();
	if ((env = game_thread_env()) == NULL) return;
	if (pace.power && pace.power_save) {
		saver = (*env)->CallBooleanMethod(env, pace.power, pace.power_save) ? 1 : 0;
		if (!jni_check(env)) saver = 0;
	}
	if (pace.game && pace.game_mode) {
		mode = (*env)->CallIntMethod(env, pace.game, pace.game_mode);
		if (!jni_check(env)) mode = 0;
	}
	/* GameManager.GAME_MODE_PERFORMANCE = 2, GAME_MODE_BATTERY = 3
	 * (The thermal status is no longer asked for.  Versions up to 25 held a
	 * phone at PowerManager.THERMAL_STATUS_MODERATE to 30 frames a second
	 * and one at _SEVERE or above to 20 - version 20 even one at _LIGHT,
	 * which version 21 took out again: "Please do not drop the games frame
	 * rate".  Version 26: "Only keep battery saver".) */
	if (mode == 3) { cap = 30; why = "battery game mode"; }
	else if (saver && mode != 2) { cap = 30; why = "Battery Saver"; }
	if (cap != pace.cap) {
		if (cap) LOGI("frame rate limited to %d: %s", cap, why);
		else LOGI("frame rate no longer limited");
		pace.cap = cap;
		pace.dirty = 1;
	}
}

static void pace_apply(void)
{
	int fps = pace.requested, interval = 1;
	float refresh = pace.refresh > 1.0f ? pace.refresh : 60.0f;
	float vote;
	pace.dirty = 0;
	if (pace.cap > 0 && (fps <= 0 || fps > pace.cap)) fps = pace.cap;
	pace.vsync_ns = (int64_t) (1e9 / refresh + 0.5);
	if (fps > 0 && (float) fps < refresh - 1.0f) {
		/* whole refreshes per frame, rounded towards the higher rate:
		 * 30 on 60 Hz -> 2, 60 on 90 Hz -> 1 (90 fps), 60 on 120 Hz -> 2 */
		interval = (int) floorf(refresh / (float) fps + 0.25f);
		if (interval < 1) interval = 1;
	}
	if (fps != pace.effective || interval != pace.interval) {
		if (fps > 0) LOGI("frame pacing: %d fps wanted, display %.0f Hz, %d refresh%s per frame",
			fps, refresh, interval, interval == 1 ? "" : "es");
		else LOGI("frame pacing: the display's rate (%.0f Hz)", refresh);
	}
	pace.effective = fps;
	pace.interval = interval;
	pace.period_ns = interval > 1 ? pace.vsync_ns * interval : 0;

	/* tell the compositor; 0 = no preference, the display's own choice */
	vote = fps > 0 ? (float) fps : 0.0f;
	if (pace.set_frame_rate && app.window && (vote != pace.voted || app.window != pace.voted_window)) {
		int32_t r = pace.set_frame_rate_strategy ?
			pace.set_frame_rate_strategy(app.window, vote, ANW_FRAME_RATE_COMPAT_DEFAULT,
				ANW_CHANGE_FRAME_RATE_ONLY_IF_SEAMLESS) :
			pace.set_frame_rate(app.window, vote, ANW_FRAME_RATE_COMPAT_DEFAULT);
		if (r != 0) LOGW("ANativeWindow_setFrameRate(%.0f) failed: %d", vote, r);
		pace.voted = vote;
		pace.voted_window = app.window;
		/* the display may switch its rate now: look again soon */
		pace.display_check_ns = mono_ns() + 250000000LL;
	}
}

/* before eglSwapBuffers */
static void pace_stamp(void)
{
	int64_t r = mono_ns() - pace.frame_start_ns;
	if (r > pace.render_ns) pace.render_ns = r;
	else pace.render_ns += (r - pace.render_ns) / 32;
	if (!pace.presentation_time) return;
	if (pace.period_ns > 0) {
		/* Frames start a whole number of refreshes apart and each one goes
		 * on screen a fixed time after its start - half a refresh before
		 * the next frame starts, or half a refresh after it when drawing
		 * takes longer than that - so every frame lands in the same refresh
		 * slot and none stays on screen longer than the others.  The slot
		 * only moves when the drawing time changes a lot (hysteresis). */
		int64_t slot = pace.period_ns - pace.vsync_ns / 2;
		int64_t need = pace.render_ns + 3000000; /* + the GPU finishing */
		if (need > slot) pace.late_slot = 1;
		else if (need < slot - pace.vsync_ns / 2) pace.late_slot = 0;
		if (pace.late_slot) slot += pace.vsync_ns;
		/* (a frame that took seconds - loading, connecting to a game - is
		 * shown at once, not "in the past") */
		if (pace.frame_start_ns + slot < mono_ns())
			pace.presentation_time(app.dpy, app.surface, PRESENT_AS_SOON_AS_POSSIBLE);
		else
			pace.presentation_time(app.dpy, app.surface, pace.frame_start_ns + slot);
		pace.stamped = 1;
	} else if (pace.stamped) {
		pace.presentation_time(app.dpy, app.surface, PRESENT_AS_SOON_AS_POSSIBLE);
		pace.stamped = 0;
	}
}

/* after eglSwapBuffers: wait until the next frame is due, or input arrives */
static void pace_wait(void)
{
	int64_t now = mono_ns(), target, start = now;
	pace.frames++;
	if (now - pace.stats_ns >= 30000000000LL) {
		LOGI("frame pacing: %.1f fps over %.0f s, %.0f%% of the time waiting; aiming for %d fps",
			pace.frames * 1e9 / (double) (now - pace.stats_ns), (now - pace.stats_ns) / 1e9,
			100.0 * pace.waited_ns / (double) (now - pace.stats_ns), pace.effective);
		pace.stats_ns = now;
		pace.frames = 0;
		pace.waited_ns = 0;
	}
	if (pace.period_ns <= 0) {
		pace.frame_start_ns = now;
		return;
	}
	target = pace.frame_start_ns + pace.period_ns;
	/* late by more than half a frame, or events to handle: no waiting */
	if (now > target + pace.period_ns / 2 || app.evq_tail != app.evq_head) target = now;
	while (now < target) {
		int64_t left = target - now;
		if (left > 2000000) {
			int ident, fd, events;
			void *data;
			ident = ALooper_pollOnce((int) (left / 1000000) - 1, &fd, &events, &data);
			if (ident == LOOPER_ID_MAIN) process_cmd(read_cmd());
			else if (ident == LOOPER_ID_INPUT) process_input();
			now = mono_ns();
			if (ident == ALOOPER_POLL_ERROR || app.evq_tail != app.evq_head ||
					app.surface == EGL_NO_SURFACE || app.destroy_requested) {
				target = now; /* input (or a lifecycle change): the next frame now */
				break;
			}
		} else {
			struct timespec ts;
			ts.tv_sec = (time_t) (target / 1000000000LL);
			ts.tv_nsec = (long) (target % 1000000000LL);
			clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, &ts, NULL);
			now = mono_ns();
		}
	}
	pace.waited_ns += now - start;
	pace.frame_start_ns = target;
}

void s3dp_set_target_fps(int fps)
{
	if (fps < 0) fps = 0;
	if (fps != pace.requested) {
		pace.requested = fps;
		pace.dirty = 1;
	}
}

float s3dp_get_display_refresh(void) { return pace.refresh; }
unsigned int s3dp_last_input_ms(void) { return pace.last_input_ms; }
int s3dp_power_fps_cap(void) { return pace.cap; }

void s3dp_keep_screen_on(int on)
{
	on = on ? 1 : 0;
	if (on == pace.screen_on || app.activity_destroyed) return;
	pace.screen_on = on;
	if (on) ANativeActivity_setWindowFlags(app.activity, AWINDOW_FLAG_KEEP_SCREEN_ON, 0);
	else ANativeActivity_setWindowFlags(app.activity, 0, AWINDOW_FLAG_KEEP_SCREEN_ON);
	LOGI("screen %s", on ? "kept on" : "allowed to turn off (nobody is playing)");
}

/* ------------------------------------------------------------------ */
/* backend API (game thread)                                            */

/* what the keyboard typed (UI thread, android_net.c) as key presses */
static int keyboard_dismissed;

int s3dp_keyboard_dismissed(void)
{
	int was = keyboard_dismissed;
	keyboard_dismissed = 0;
	return was;
}

static void text_to_keys(void)
{
	int unit;
	while (s3dp_android_text_pop(&unit)) {
		int sym, uni, pass;
		if (unit == -3) { keyboard_dismissed = 1; continue; }
		if (unit == -1) { sym = K_BACKSPACE; uni = '\b'; }
		else if (unit == -2) { sym = K_RETURN; uni = '\r'; }
		else {
			uni = unit;
			sym = unit < 128 ? unit : 0;
			if (sym >= 'A' && sym <= 'Z') sym += 'a' - 'A';
		}
		for (pass = 1; pass >= 0; pass--) {
			s3dp_event *ev = evq_push(S3DP_EV_KEY);
			if (!ev) return;
			ev->action = pass;
			ev->sym = sym;
			ev->unicode = pass ? uni : 0;
		}
	}
}

int s3dp_poll_event(s3dp_event *ev)
{
	text_to_keys();
	for (;;) {
		int ident, fd, events, timeout;
		void *data;
		if (app.evq_tail != app.evq_head) {
			*ev = app.evq[app.evq_tail];
			app.evq_tail = (app.evq_tail + 1) % EVQ_SIZE;
			return 1;
		}
		/* in the background: sleep until something happens */
		timeout = (app.destroy_requested || (app.has_window && app.surface != EGL_NO_SURFACE)) ? 0 : -1;
		ident = ALooper_pollOnce(timeout, &fd, &events, &data);
		if (ident == LOOPER_ID_MAIN) process_cmd(read_cmd());
		else if (ident == LOOPER_ID_INPUT) process_input();
		else if (ident == ALOOPER_POLL_TIMEOUT || ident == ALOOPER_POLL_ERROR) return 0;
	}
}

static void wait_for_window(void)
{
	while (!app.has_window && !app.destroy_requested) {
		int ident, fd, events;
		void *data;
		ident = ALooper_pollOnce(-1, &fd, &events, &data);
		if (ident == LOOPER_ID_MAIN) process_cmd(read_cmd());
		else if (ident == LOOPER_ID_INPUT) process_input();
	}
}

void s3dp_get_window_size(int *w, int *h)
{
	wait_for_window();
	*w = app.buf_w;
	*h = app.buf_h;
}

void s3dp_get_display_info(int *pw, int *ph, float *dpi)
{
	wait_for_window();
	*pw = app.phys_w;
	*ph = app.phys_h;
	*dpi = app.dpi;
}

static int gl_samples;

int s3dp_gl_samples(void) { return gl_samples; }

int s3dp_gl_create(int depth_bits, int samples)
{
	static const EGLint depths[] = { 24, 16 };
	EGLint ctx_attr[] = { EGL_CONTEXT_CLIENT_VERSION, 2, EGL_NONE };
	EGLint n = 0;
	size_t i;
	int want;
	if (app.gl_ready) return 0;
	wait_for_window();

	setenv("LIBGL_ES", "2", 1);
	setenv("LIBGL_GL", "21", 1);
	/* gl4es keeps the binaries of the shaders it generates for the fixed
	 * function pipeline here (where the driver allows): later starts and
	 * scenes skip compiling them (saved by save_shader_cache()) */
	setenv("LIBGL_PSA_FOLDER", app.internal_path, 1);
	initialize_gl4es();

	app.dpy = eglGetDisplay(EGL_DEFAULT_DISPLAY);
	if (app.dpy == EGL_NO_DISPLAY || !eglInitialize(app.dpy, NULL, NULL)) {
		LOGE("eglInitialize failed");
		return -1;
	}
	pace_init();
	/* Multisampling (the "Anti-aliasing" option): resolved inside the tile
	 * memory of mobile GPUs, so cheap there.  4x, else 2x, else none.  The
	 * context is made before the game reads its options (for the progress
	 * bar), so the choice comes from s3d_android.cfg (s3dp_set_samples). */
	if (samples < 0) { load_cfg(); samples = samples_setting; }
	if (samples > 4) samples = 4;
	if (samples == 3) samples = 2;
	want = samples < 0 ? 0 : samples;
	for (;;) {
		for (i = 0; i < sizeof(depths) / sizeof(depths[0]) && n == 0; i++) {
			EGLint attr[] = {
				EGL_SURFACE_TYPE, EGL_WINDOW_BIT, EGL_RENDERABLE_TYPE, EGL_OPENGL_ES2_BIT,
				EGL_RED_SIZE, 8, EGL_GREEN_SIZE, 8, EGL_BLUE_SIZE, 8,
				EGL_DEPTH_SIZE, depths[i], EGL_STENCIL_SIZE, 0,
				EGL_SAMPLE_BUFFERS, want > 0 ? 1 : 0, EGL_SAMPLES, want, EGL_NONE };
			EGLConfig configs[64];
			EGLint k, alpha, best;
			if (!eglChooseConfig(app.dpy, attr, configs, 64, &n)) n = 0;
			if (n == 0) continue;
			/* Prefer plain RGBX8888: with an alpha channel the window buffer is
			 * not opaque and anything the game draws with alpha < 1 would be
			 * blended with what lies below the window; 10-bit configs (which
			 * EGL lists first) cost bandwidth for nothing. */
			app.config = configs[0];
			best = -1;
			for (k = 0; k < n; k++) {
				EGLint r = 0, g = 0, b = 0, ms = 0, score;
				eglGetConfigAttrib(app.dpy, configs[k], EGL_RED_SIZE, &r);
				eglGetConfigAttrib(app.dpy, configs[k], EGL_GREEN_SIZE, &g);
				eglGetConfigAttrib(app.dpy, configs[k], EGL_BLUE_SIZE, &b);
				alpha = 0;
				eglGetConfigAttrib(app.dpy, configs[k], EGL_ALPHA_SIZE, &alpha);
				eglGetConfigAttrib(app.dpy, configs[k], EGL_SAMPLES, &ms);
				score = ((r == 8 && g == 8 && b == 8) ? (alpha == 0 ? 2 : 1) : 0) * 2 + (ms == want ? 1 : 0);
				if (score > best) { best = score; app.config = configs[k]; }
			}
		}
		if (n > 0 || want == 0) break;
		LOGW("no EGL config with %dx multisampling", want);
		want = want > 2 ? 2 : 0;
	}
	if (n == 0) {
		LOGE("no usable EGL config");
		return -1;
	}
	{
		EGLint r = 0, g = 0, b = 0, a = 0, d = 0, vis = 0;
		eglGetConfigAttrib(app.dpy, app.config, EGL_RED_SIZE, &r);
		eglGetConfigAttrib(app.dpy, app.config, EGL_GREEN_SIZE, &g);
		eglGetConfigAttrib(app.dpy, app.config, EGL_BLUE_SIZE, &b);
		eglGetConfigAttrib(app.dpy, app.config, EGL_ALPHA_SIZE, &a);
		eglGetConfigAttrib(app.dpy, app.config, EGL_DEPTH_SIZE, &d);
		eglGetConfigAttrib(app.dpy, app.config, EGL_NATIVE_VISUAL_ID, &vis);
		gl_samples = 0;
		eglGetConfigAttrib(app.dpy, app.config, EGL_SAMPLES, &gl_samples);
		LOGI("EGL config R%dG%dB%dA%d depth %d, %dx multisampling, window format %d",
			r, g, b, a, d, gl_samples, vis);
	}
	app.ctx = eglCreateContext(app.dpy, app.config, EGL_NO_CONTEXT, ctx_attr);
	if (app.ctx == EGL_NO_CONTEXT) {
		LOGE("eglCreateContext failed 0x%x", eglGetError());
		return -1;
	}
	app.gl_ready = 1;
	if (create_surface() != 0) return -1;
	LOGI("GL ready: %s / %s", (const char *) glGetString(GL_VENDOR), (const char *) glGetString(GL_RENDERER));
	(void) depth_bits;
	return 0;
}

void s3dp_gl_swap(void)
{
	int64_t now;
	pump_commands_only(); /* lets onNativeWindowDestroyed finish quickly */
	if (app.surface == EGL_NO_SURFACE) return;
	if (pace.dirty) pace_apply();
	pace_stamp();
	if (!eglSwapBuffers(app.dpy, app.surface)) {
		EGLint err = eglGetError();
		LOGE("eglSwapBuffers failed 0x%x", err);
		if (err == EGL_CONTEXT_LOST) { LOGE("GL context lost"); diag_end("the graphics context was lost"); _exit(0); }
		if (err == EGL_BAD_SURFACE || err == EGL_BAD_NATIVE_WINDOW) { destroy_surface(); return; }
	}
	now = mono_ns();
	diag_frame();
	pace_check_display(now);
	pace_check_power(now);
	check_window_size();
	if (pace.dirty) pace_apply();
	pace_wait();
}

void s3dp_gl_destroy(void)
{
	destroy_surface();
	if (app.ctx != EGL_NO_CONTEXT) eglDestroyContext(app.dpy, app.ctx);
	app.ctx = EGL_NO_CONTEXT;
	app.gl_ready = 0;
}

/* ------------------------------------------------------------------ */
/* first-run asset extraction                                           */

static void draw_progress(float frac)
{
	int w = app.buf_w, h = app.buf_h;
	int bw = w * 6 / 10, bh = h / 30 + 4, bx = (w - bw) / 2, by = h / 2 - bh / 2;
	if (app.surface == EGL_NO_SURFACE) return;
	if (frac < 0.0f) frac = 0.0f;
	if (frac > 1.0f) frac = 1.0f;
	glViewport(0, 0, w, h);
	glDisable(GL_SCISSOR_TEST);
	glClearColor(0.05f, 0.06f, 0.10f, 1.0f);
	glClear(GL_COLOR_BUFFER_BIT);
	glEnable(GL_SCISSOR_TEST);
	glScissor(bx - 3, by - 3, bw + 6, bh + 6);
	glClearColor(0.35f, 0.35f, 0.40f, 1.0f);
	glClear(GL_COLOR_BUFFER_BIT);
	glScissor(bx, by, bw, bh);
	glClearColor(0.08f, 0.08f, 0.10f, 1.0f);
	glClear(GL_COLOR_BUFFER_BIT);
	glScissor(bx, by, (int) (bw * frac), bh);
	glClearColor(0.95f, 0.45f, 0.08f, 1.0f);
	glClear(GL_COLOR_BUFFER_BIT);
	glDisable(GL_SCISSOR_TEST);
	s3dp_gl_swap();
}

static int mkdirs(const char *path)
{
	char tmp[1024];
	char *p;
	snprintf(tmp, sizeof(tmp), "%s", path);
	for (p = tmp + 1; *p; p++) {
		if (*p == '/') {
			*p = 0;
			if (mkdir(tmp, 0755) != 0 && errno != EEXIST) return -1;
			*p = '/';
		}
	}
	return (mkdir(tmp, 0755) != 0 && errno != EEXIST) ? -1 : 0;
}

static char *read_asset_text(const char *name)
{
	AAsset *a = AAssetManager_open(app.activity->assetManager, name, AASSET_MODE_BUFFER);
	char *s;
	off_t len;
	if (!a) return NULL;
	len = AAsset_getLength(a);
	s = (char *) malloc((size_t) len + 1);
	if (s) {
		memcpy(s, AAsset_getBuffer(a), (size_t) len);
		s[len] = 0;
	}
	AAsset_close(a);
	return s;
}

static int extract_assets(void)
{
	char stamp_path[700], *version, *list, *line, *save = NULL;
	char buf[65536];
	long long total = 0, done = 0;
	unsigned int last_draw = 0;
	FILE *f;
	int files = 0;

	version = read_asset_text("s3d_version.txt");
	list = read_asset_text("s3d_files.txt");
	if (!version || !list) { LOGE("asset manifest missing"); free(version); free(list); return -1; }

	snprintf(stamp_path, sizeof(stamp_path), "%s/.installed", app.game_dir);
	f = fopen(stamp_path, "r");
	if (f) {
		char have[256] = {0};
		if (fgets(have, sizeof(have), f) && !strcmp(have, version)) {
			fclose(f);
			free(version); free(list);
			LOGI("game data up to date");
			return 0;
		}
		fclose(f);
	}
	LOGI("extracting game data to %s", app.game_dir);
	mkdirs(app.game_dir);

	for (line = list; *line; line++) if (*line == '\n') files++;
	{ /* first pass: total size for the progress bar ("<path> <size>" lines) */
		char *p = list;
		while (*p) {
			char *nl = strchr(p, '\n');
			char *sp = nl ? nl : p + strlen(p);
			while (sp > p && *sp != ' ') sp--;
			if (*sp == ' ') total += atoll(sp + 1);
			if (!nl) break;
			p = nl + 1;
		}
	}
	draw_progress(0.0f);
	for (line = strtok_r(list, "\n", &save); line; line = strtok_r(NULL, "\n", &save)) {
		char out_path[1200], *sp = strrchr(line, ' ');
		AAsset *a;
		FILE *o;
		int n;
		if (!sp) continue;
		*sp = 0;
		snprintf(out_path, sizeof(out_path), "%s/%s", app.game_dir, line);
		{
			char *slash = strrchr(out_path, '/');
			*slash = 0;
			mkdirs(out_path);
			*slash = '/';
		}
		a = AAssetManager_open(app.activity->assetManager, line, AASSET_MODE_STREAMING);
		if (!a) { LOGW("missing asset %s", line); continue; }
		o = fopen(out_path, "wb");
		if (!o) { LOGE("cannot write %s: %s", out_path, strerror(errno)); AAsset_close(a); free(version); free(list); return -1; }
		while ((n = AAsset_read(a, buf, sizeof(buf))) > 0) {
			if (fwrite(buf, 1, (size_t) n, o) != (size_t) n) {
				LOGE("write failed (storage full?)");
				fclose(o); AAsset_close(a); free(version); free(list);
				return -1;
			}
			done += n;
		}
		fclose(o);
		AAsset_close(a);
		if (s3dp_ticks() - last_draw > 50) {
			draw_progress(total > 0 ? (float) ((double) done / (double) total) : 0.0f);
			last_draw = s3dp_ticks();
		}
	}
	draw_progress(1.0f);
	{
		/* What an earlier version unpacked here and this one no longer has
		 * (the APK's own list, assets/s3d_removed.txt): deleted, so that a
		 * phone that was updated has the same files as one that was not.
		 * Only paths inside the data folder; a folder left empty goes too. */
		char *removed = read_asset_text("s3d_removed.txt"), *rsave = NULL, *rline;
		int gone = 0;
		if (removed) {
			for (rline = strtok_r(removed, "\n", &rsave); rline; rline = strtok_r(NULL, "\n", &rsave)) {
				char old_path[1200], *slash;
				size_t n = strlen(rline);
				while (n > 0 && (rline[n - 1] == '\r' || rline[n - 1] == ' ')) rline[--n] = 0;
				if (!n || rline[0] == '/' || strstr(rline, "..")) continue;
				snprintf(old_path, sizeof(old_path), "%s/%s", app.game_dir, rline);
				if (remove(old_path) == 0) gone++;
				/* (the folders it was in, as far up as they are empty) */
				while ((slash = strrchr(old_path, '/')) != NULL && (size_t) (slash - old_path) > strlen(app.game_dir)) {
					*slash = 0;
					if (rmdir(old_path) != 0) break;
				}
			}
			free(removed);
		}
		if (gone) LOGI("%d files of an earlier version removed", gone);
	}
	f = fopen(stamp_path, "w");
	if (f) { fputs(version, f); fclose(f); }
	free(version); free(list);
	LOGI("game data extracted (%lld bytes)", done);
	return 0;
}

int s3dp_startup(void)
{
	AConfiguration *config = AConfiguration_new();
	AConfiguration_fromAssetManager(config, app.activity->assetManager);
	app.dpi = (float) AConfiguration_getDensity(config);
	if (app.dpi <= 0 || app.dpi > 2000) app.dpi = 320;
	AConfiguration_delete(config);

	snprintf(app.internal_path, sizeof(app.internal_path), "%s", app.activity->internalDataPath);
	snprintf(app.game_dir, sizeof(app.game_dir), "%s/game", app.internal_path);
	mkdirs(app.internal_path);
	setenv("HOME", app.internal_path, 1);
	setenv("TMPDIR", app.internal_path, 1);

	if (s3dp_gl_create(24, -1) != 0) return -1; /* -1: the saved setting */
	if (extract_assets() != 0) return -1;
	if (chdir(app.game_dir) != 0) { LOGE("chdir %s failed", app.game_dir); return -1; }
	return 0;
}

/* ------------------------------------------------------------------ */
/* game thread                                                          */

/* wait (bounded, 3 s) for the other thread; app.mutex must be held */
static void wait_until(int (*done)(void))
{
	struct timespec ts;
	clock_gettime(CLOCK_REALTIME, &ts);
	ts.tv_sec += 3;
	while (!done()) {
		if (pthread_cond_timedwait(&app.cond, &app.mutex, &ts) == ETIMEDOUT) {
			LOGW("other thread busy, not waiting any longer");
			break;
		}
	}
}

/* Scorched3D is full of singletons: a fresh process is the only clean way
 * to start it again, so the process ends with the activity.  The game thread
 * asks the activity to finish and onDestroy() ends the process; _exit() skips
 * the static destructors, which would race with the other thread. */
static void finish_and_exit(void)
{
	int i, destroyed;
	diag_end("normally");
	save_shader_cache();
	s3dp_net_shutdown(); /* a Wi-Fi Direct group would outlive the process */
	pthread_mutex_lock(&app.mutex);
	app.game_finished = 1;
	destroyed = app.activity_destroyed;
	pthread_cond_broadcast(&app.cond);
	pthread_mutex_unlock(&app.mutex);
	if (!destroyed) {
		ANativeActivity_finish(app.activity);
		/* keep serving the UI thread (window and input queue teardown) until
		 * onDestroy() ends the process; give up after ~3 s */
		for (i = 0; i < 300; i++) {
			int ident, fd, events;
			void *data;
			ident = ALooper_pollOnce(10, &fd, &events, &data);
			if (ident == LOOPER_ID_MAIN) process_cmd(read_cmd());
			else if (ident == LOOPER_ID_INPUT) process_input();
		}
	}
	_exit(0);
}

static void *game_thread(void *arg)
{
	static char *argv[] = { (char *) "scorched3d", NULL };
	int ret;
	(void) arg;
	diag_thread();
	clock_gettime(CLOCK_MONOTONIC, &app.t0);
	app.looper = ALooper_prepare(ALOOPER_PREPARE_ALLOW_NON_CALLBACKS);
	ALooper_addFd(app.looper, app.msgread, LOOPER_ID_MAIN, ALOOPER_EVENT_INPUT, NULL, NULL);
	app.surface = EGL_NO_SURFACE;
	app.ctx = EGL_NO_CONTEXT;
	app.dpy = EGL_NO_DISPLAY;

	if (s3dp_startup() != 0) {
		LOGE("startup failed");
		s3dp_crash_note("startup failed");
		finish_and_exit();
		return NULL;
	}
	LOGI("starting game");
	ret = s3d_game_main(1, argv);
	LOGI("game exited with %d", ret);
	finish_and_exit();
	return NULL;
}

/* ------------------------------------------------------------------ */
/* UI thread callbacks                                                  */

static void write_cmd(int8_t cmd)
{
	if (write(app.msgwrite, &cmd, sizeof(cmd)) != sizeof(cmd)) LOGE("cmd pipe full");
}

static int window_synced(void) { return app.window == app.pending_window; }
static int input_synced(void) { return app.input_queue == app.pending_input_queue; }

static void onNativeWindowCreated(ANativeActivity *a, ANativeWindow *w)
{
	pthread_mutex_lock(&app.mutex);
	app.pending_window = w;
	write_cmd(CMD_INIT_WINDOW);
	wait_until(window_synced);
	pthread_mutex_unlock(&app.mutex);
}

static void onNativeWindowDestroyed(ANativeActivity *a, ANativeWindow *w)
{
	pthread_mutex_lock(&app.mutex);
	app.pending_window = NULL;
	write_cmd(CMD_TERM_WINDOW);
	wait_until(window_synced);
	pthread_mutex_unlock(&app.mutex);
}

static void onInputQueueCreated(ANativeActivity *a, AInputQueue *q)
{
	pthread_mutex_lock(&app.mutex);
	app.pending_input_queue = q;
	write_cmd(CMD_INPUT_CHANGED);
	wait_until(input_synced);
	pthread_mutex_unlock(&app.mutex);
}

static void onInputQueueDestroyed(ANativeActivity *a, AInputQueue *q)
{
	pthread_mutex_lock(&app.mutex);
	app.pending_input_queue = NULL;
	write_cmd(CMD_INPUT_CHANGED);
	wait_until(input_synced);
	pthread_mutex_unlock(&app.mutex);
}

static void onWindowFocusChanged(ANativeActivity *a, int focused)
{
	if (focused) {
		set_immersive(a);
		update_cutout(a);
	}
	write_cmd(focused ? CMD_GAINED_FOCUS : CMD_LOST_FOCUS);
}

static void onStart(ANativeActivity *a) { diag_phase("started"); write_cmd(CMD_START); }
static void onResume(ANativeActivity *a) { diag_phase("on screen"); write_cmd(CMD_RESUME); }
static void onPause(ANativeActivity *a) { diag_phase("paused"); write_cmd(CMD_PAUSE); }
static void onStop(ANativeActivity *a) { diag_phase("in the background"); write_cmd(CMD_STOP); }
static void onConfigurationChanged(ANativeActivity *a) { write_cmd(CMD_CONFIG_CHANGED); }
/* after every layout of the content view, e.g. once the turned window is laid out */
static void onContentRectChanged(ANativeActivity *a, const ARect *r)
{
	(void) r;
	update_cutout(a);
	write_cmd(CMD_WINDOW_RESIZED);
}
static void onLowMemory(ANativeActivity *a)
{
	s3dp_crash_note("the system says that memory is low");
	diag_phase(NULL);
	write_cmd(CMD_LOW_MEMORY);
}
static void *onSaveInstanceState(ANativeActivity *a, size_t *len) { *len = 0; return NULL; }

static int game_finished_sync(void) { return app.game_finished; }

static void onDestroy(ANativeActivity *a)
{
	LOGI("activity destroyed");
	pthread_mutex_lock(&app.mutex);
	if (!app.game_finished) {
		/* (in the background that is the system's right and nothing to
		 * report; the journal has whether the game was on screen) */
		diag_end("the system closed the game's window for good");
		/* destroyed by the system while running: let the game quit (it
		 * gets SDL_QUIT), but never touch the activity after returning */
		write_cmd(CMD_DESTROY);
		wait_until(game_finished_sync);
	}
	app.activity_destroyed = 1;
	pthread_cond_broadcast(&app.cond);
	pthread_mutex_unlock(&app.mutex);
	_exit(0);
}

static void onNativeWindowResized(ANativeActivity *a, ANativeWindow *w)
{
	(void) w;
	update_cutout(a);
	write_cmd(CMD_WINDOW_RESIZED);
}

__attribute__((visibility("default")))
void ANativeActivity_onCreate(ANativeActivity *activity, void *savedState, size_t savedStateSize)
{
	int p[2];
	(void) savedState; (void) savedStateSize;
	activity->callbacks->onStart = onStart;
	activity->callbacks->onResume = onResume;
	activity->callbacks->onPause = onPause;
	activity->callbacks->onStop = onStop;
	activity->callbacks->onDestroy = onDestroy;
	activity->callbacks->onSaveInstanceState = onSaveInstanceState;
	activity->callbacks->onWindowFocusChanged = onWindowFocusChanged;
	activity->callbacks->onNativeWindowCreated = onNativeWindowCreated;
	activity->callbacks->onNativeWindowDestroyed = onNativeWindowDestroyed;
	activity->callbacks->onNativeWindowResized = onNativeWindowResized;
	activity->callbacks->onInputQueueCreated = onInputQueueCreated;
	activity->callbacks->onInputQueueDestroyed = onInputQueueDestroyed;
	activity->callbacks->onConfigurationChanged = onConfigurationChanged;
	activity->callbacks->onContentRectChanged = onContentRectChanged;
	activity->callbacks->onLowMemory = onLowMemory;

	ANativeActivity_setWindowFlags(activity,
		AWINDOW_FLAG_KEEP_SCREEN_ON | AWINDOW_FLAG_FULLSCREEN, 0);
	set_immersive(activity);

	if (app.thread_started) {
		/* A second activity instance in the same process (rare: the system
		 * recreated the activity).  The game cannot restart in-process. */
		LOGW("activity recreated, restarting process");
		app.activity = activity;
		diag_phase("on screen");
		diag_end("the system made the game's window anew while the game ran, which it cannot follow");
		_exit(0);
	}

	memset(&app, 0, sizeof(app));
	app.activity = activity;
	/* the orientation from s3d_android.cfg, before the window is shown */
	snprintf(app.internal_path, sizeof(app.internal_path), "%s", activity->internalDataPath);
	diag_init(app.internal_path);
	load_cfg();
	apply_orientation(activity->env);
	pthread_mutex_init(&app.mutex, NULL);
	pthread_cond_init(&app.cond, NULL);
	if (pipe(p) != 0) { LOGE("pipe failed"); return; }
	app.msgread = p[0];
	app.msgwrite = p[1];
	redirect_stdio();

	pthread_attr_t attr;
	pthread_attr_init(&attr);
	pthread_attr_setstacksize(&attr, 8 * 1024 * 1024); /* the game recurses deeply when loading */
	pthread_attr_setdetachstate(&attr, PTHREAD_CREATE_DETACHED);
	pthread_create(&app.thread, &attr, game_thread, NULL);
	app.thread_started = 1;
}
