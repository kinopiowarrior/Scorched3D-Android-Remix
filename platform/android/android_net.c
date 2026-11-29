/*
 * Scorched3D mobile port - playing with phones nearby (see s3d_platform.h).
 *
 * Bluetooth: the host listens for RFCOMM connections and passes each one to
 * its game server on 127.0.0.1 (two threads per connection copy the bytes
 * between the BluetoothSocket's streams and a TCP socket); a joining phone
 * connects its BluetoothSocket to the host and gives its game a TCP port on
 * 127.0.0.1 to connect to.  The game's own network code is unchanged.
 *
 * "Bluetooth + Wi-Fi Direct" (version 15): a second Bluetooth service whose
 * connections end in a tunnel (s3d_tunnel.h) on both phones.  Over the
 * Bluetooth connection the host says where it can be reached over Wi-Fi -
 * its addresses, and the name and passphrase of its Wi-Fi Direct group -
 * the joining phone joins that group (Android 10 and later can join a
 * group by name and passphrase, with no invitation to answer) and the
 * tunnels move the game onto a TCP connection between the phones, with
 * Bluetooth standing by.  The first service is as it always was.
 *
 * Wi-Fi Direct and the Bluetooth search answer through Java listener
 * objects; the APK has no Java code, so a tiny DEX (tools/make_dex.py) with
 * two classes whose callbacks are native methods is loaded at run time:
 * NativeHandler (an InvocationHandler: java.lang.reflect.Proxy makes any
 * listener interface out of it) and NativeReceiver (a BroadcastReceiver).
 * Their callbacks arrive on the UI thread; the game thread polls the state.
 *
 * Copyright (c) 2026, released under the GPL v2 or later like Scorched3D.
 */
#include <jni.h>
#include <android/log.h>
#include <android/native_activity.h>
#include <pthread.h>
#include <stdarg.h>
#include <stdint.h>
#include <time.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <limits.h>
#include <unistd.h>
#include <poll.h>
#include <fcntl.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <arpa/inet.h>
#include <ifaddrs.h>
#include <net/if.h>

#include "s3d_platform.h"
#include "android_net.h"
#include "s3d_helper_dex.h"
#include "s3d_tunnel.h"

#define LOGI(...) __android_log_print(ANDROID_LOG_INFO, "Scorched3D", __VA_ARGS__)

/* the game's own Bluetooth service (any fixed random UUID) */
#define S3D_BT_UUID "8f3c2a8e-6d1b-4c7e-9a52-53c0a1d3e9f1"
/* ... and the one whose connections are tunnels (Bluetooth + Wi-Fi Direct) */
#define S3D_BT_UUID_TUNNEL "8f3c2a8e-6d1b-4c7e-9a52-53c0a1d3e9f2"

/* ------------------------------------------------------------------ */
/* JNI helpers                                                          */

static JNIEnv *net_env(int *attached)
{
	ANativeActivity *a = s3dp_android_activity();
	JavaVM *vm;
	JNIEnv *env = NULL;
	if (attached) *attached = 0;
	if (!a) return NULL;
	vm = a->vm;
	if ((*vm)->GetEnv(vm, (void **) &env, JNI_VERSION_1_6) == JNI_OK) return env;
	if ((*vm)->AttachCurrentThread(vm, &env, NULL) != JNI_OK) return NULL;
	if (attached) *attached = 1;
	return env;
}

static void net_detach(int attached)
{
	ANativeActivity *a = s3dp_android_activity();
	if (attached && a) (*a->vm)->DetachCurrentThread(a->vm);
}

static int sdk(void)
{
	ANativeActivity *a = s3dp_android_activity();
	return a ? a->sdkVersion : 0;
}

static jobject activity(void)
{
	ANativeActivity *a = s3dp_android_activity();
	return a ? a->clazz : NULL;
}

static int jok(JNIEnv *env)
{
	if ((*env)->ExceptionCheck(env)) {
		(*env)->ExceptionClear(env);
		return 0;
	}
	return 1;
}

static jmethodID method(JNIEnv *env, jobject obj, const char *name, const char *sig)
{
	jclass c;
	jmethodID m;
	if (!obj) return NULL;
	c = (*env)->GetObjectClass(env, obj);
	m = (*env)->GetMethodID(env, c, name, sig);
	(*env)->DeleteLocalRef(env, c);
	return jok(env) ? m : NULL;
}

static jobject callo(JNIEnv *env, jobject obj, const char *name, const char *sig, ...)
{
	jmethodID m = method(env, obj, name, sig);
	jobject r;
	va_list ap;
	if (!m) return NULL;
	va_start(ap, sig);
	r = (*env)->CallObjectMethodV(env, obj, m, ap);
	va_end(ap);
	return jok(env) ? r : NULL;
}

/* INT_MIN when it threw */
static int calli(JNIEnv *env, jobject obj, const char *name, const char *sig, ...)
{
	jmethodID m = method(env, obj, name, sig);
	int r;
	va_list ap;
	if (!m) return INT_MIN;
	va_start(ap, sig);
	r = (*env)->CallIntMethodV(env, obj, m, ap);
	va_end(ap);
	return jok(env) ? r : INT_MIN;
}

/* -1 when it threw */
static int callz(JNIEnv *env, jobject obj, const char *name, const char *sig, ...)
{
	jmethodID m = method(env, obj, name, sig);
	jboolean r;
	va_list ap;
	if (!m) return -1;
	va_start(ap, sig);
	r = (*env)->CallBooleanMethodV(env, obj, m, ap);
	va_end(ap);
	return jok(env) ? (r ? 1 : 0) : -1;
}

/* 0 when it threw */
static int callv(JNIEnv *env, jobject obj, const char *name, const char *sig, ...)
{
	jmethodID m = method(env, obj, name, sig);
	va_list ap;
	if (!m) return 0;
	va_start(ap, sig);
	(*env)->CallVoidMethodV(env, obj, m, ap);
	va_end(ap);
	return jok(env);
}

static jobject scallo(JNIEnv *env, const char *cls, const char *name, const char *sig, ...)
{
	jclass c = (*env)->FindClass(env, cls);
	jmethodID m;
	jobject r;
	va_list ap;
	if (!jok(env) || !c) return NULL;
	m = (*env)->GetStaticMethodID(env, c, name, sig);
	if (!jok(env) || !m) return NULL;
	va_start(ap, sig);
	r = (*env)->CallStaticObjectMethodV(env, c, m, ap);
	va_end(ap);
	return jok(env) ? r : NULL;
}

static jobject newo(JNIEnv *env, const char *cls, const char *sig, ...)
{
	jclass c = (*env)->FindClass(env, cls);
	jmethodID m;
	jobject r;
	va_list ap;
	if (!jok(env) || !c) return NULL;
	m = (*env)->GetMethodID(env, c, "<init>", sig);
	if (!jok(env) || !m) return NULL;
	va_start(ap, sig);
	r = (*env)->NewObjectV(env, c, m, ap);
	va_end(ap);
	return jok(env) ? r : NULL;
}

static jstring jstr(JNIEnv *env, const char *s)
{
	jstring r = (*env)->NewStringUTF(env, s);
	return jok(env) ? r : NULL;
}

static void cstr(JNIEnv *env, jobject s, char *out, int size)
{
	const char *c;
	out[0] = '\0';
	if (!s) return;
	c = (*env)->GetStringUTFChars(env, (jstring) s, NULL);
	if (!jok(env) || !c) return;
	snprintf(out, (size_t) size, "%s", c);
	(*env)->ReleaseStringUTFChars(env, (jstring) s, c);
}

/* a field of a framework class, looked up by class name */
static jfieldID field(JNIEnv *env, const char *cls, const char *name, const char *sig)
{
	jclass c = (*env)->FindClass(env, cls);
	jfieldID f;
	if (!jok(env) || !c) return NULL;
	f = (*env)->GetFieldID(env, c, name, sig);
	(*env)->DeleteLocalRef(env, c);
	return jok(env) ? f : NULL;
}

static jobject service(JNIEnv *env, const char *name)
{
	jobject ctx = callo(env, activity(), "getApplicationContext", "()Landroid/content/Context;");
	return callo(env, ctx ? ctx : activity(), "getSystemService", "(Ljava/lang/String;)Ljava/lang/Object;",
		jstr(env, name));
}

static int start_activity(JNIEnv *env, const char *action, const char *uri)
{
	jobject intent;
	if (uri) {
		jobject u = scallo(env, "android/net/Uri", "parse", "(Ljava/lang/String;)Landroid/net/Uri;", jstr(env, uri));
		intent = newo(env, "android/content/Intent", "(Ljava/lang/String;Landroid/net/Uri;)V", jstr(env, action), u);
	} else {
		intent = newo(env, "android/content/Intent", "(Ljava/lang/String;)V", jstr(env, action));
	}
	if (!intent) return 0;
	return callv(env, activity(), "startActivity", "(Landroid/content/Intent;)V", intent);
}

static unsigned int now_ms(void)
{
	struct timespec ts;
	clock_gettime(CLOCK_MONOTONIC, &ts);
	return (unsigned int) (ts.tv_sec * 1000u + ts.tv_nsec / 1000000u);
}

/* ------------------------------------------------------------------ */
/* permissions                                                          */

static const char *const PERM_BT31[] = { "android.permission.BLUETOOTH_CONNECT",
	"android.permission.BLUETOOTH_SCAN", "android.permission.BLUETOOTH_ADVERTISE", NULL };
static const char *const PERM_LOCATION[] = { "android.permission.ACCESS_FINE_LOCATION",
	"android.permission.ACCESS_COARSE_LOCATION", NULL };
static const char *const PERM_NEARBY[] = { "android.permission.NEARBY_WIFI_DEVICES", NULL };

static const char *const *permissions_for(int kind)
{
	int v = sdk();
	switch (kind) {
	case S3DP_NET_BLUETOOTH: return v >= 31 ? PERM_BT31 : NULL;          /* older: install time */
	case S3DP_NET_BT_SEARCH: return v >= 31 ? PERM_BT31 : PERM_LOCATION;  /* found devices */
	case S3DP_NET_WIFI_DIRECT: return v >= 33 ? PERM_NEARBY : PERM_LOCATION;
	default: return NULL;
	}
}

int s3dp_net_permission(int kind, int ask)
{
	JNIEnv *env = net_env(NULL);
	const char *const *p = permissions_for(kind);
	int missing = 0, n = 0, i;
	if (!p || sdk() < 23) return 1;
	if (!env || (*env)->PushLocalFrame(env, 32) != 0) return 0;
	for (i = 0; p[i]; i++, n++) {
		int r = calli(env, activity(), "checkSelfPermission", "(Ljava/lang/String;)I", jstr(env, p[i]));
		if (r != 0) missing++;
	}
	if (missing && ask) {
		jclass sc = (*env)->FindClass(env, "java/lang/String");
		jobjectArray arr = sc ? (*env)->NewObjectArray(env, n, sc, NULL) : NULL;
		if (jok(env) && arr) {
			for (i = 0; i < n; i++) (*env)->SetObjectArrayElement(env, arr, i, jstr(env, p[i]));
			if (callv(env, activity(), "requestPermissions", "([Ljava/lang/String;I)V", arr, 3301 + kind))
				LOGI("net: asked for the permissions of connection kind %d", kind);
		}
	}
	(*env)->PopLocalFrame(env, NULL);
	return missing == 0;
}

void s3dp_net_open_app_settings(void)
{
	JNIEnv *env = net_env(NULL);
	char uri[256];
	jobject name;
	if (!env || (*env)->PushLocalFrame(env, 16) != 0) return;
	name = callo(env, activity(), "getPackageName", "()Ljava/lang/String;");
	strcpy(uri, "package:");
	cstr(env, name, uri + 8, (int) sizeof(uri) - 8);
	start_activity(env, "android.settings.APPLICATION_DETAILS_SETTINGS", uri);
	(*env)->PopLocalFrame(env, NULL);
}

static jobject multicast_lock;

void s3dp_net_multicast_lock(int on)
{
	JNIEnv *env = net_env(NULL);
	if (!env || (*env)->PushLocalFrame(env, 16) != 0) return;
	if (on && !multicast_lock) {
		jobject wm = service(env, "wifi");
		jobject lock = callo(env, wm, "createMulticastLock",
			"(Ljava/lang/String;)Landroid/net/wifi/WifiManager$MulticastLock;", jstr(env, "scorched3d"));
		if (lock && callv(env, lock, "setReferenceCounted", "(Z)V", JNI_FALSE) &&
			callv(env, lock, "acquire", "()V")) {
			multicast_lock = (*env)->NewGlobalRef(env, lock);
			LOGI("net: multicast lock held");
		}
	} else if (!on && multicast_lock) {
		callv(env, multicast_lock, "release", "()V");
		(*env)->DeleteGlobalRef(env, multicast_lock);
		multicast_lock = NULL;
	}
	(*env)->PopLocalFrame(env, NULL);
}

/* ------------------------------------------------------------------ */
/* the helper classes (tools/make_dex.py)                               */

enum {
	TAG_NONE = 0,
	TAG_P2P_CHANNEL,      /* ChannelListener */
	TAG_P2P_PEERS,        /* PeerListListener */
	TAG_P2P_GROUPINFO,    /* GroupInfoListener */
	TAG_P2P_CONNINFO,     /* ConnectionInfoListener */
	TAG_P2P_CREATE,       /* ActionListener of createGroup */
	TAG_P2P_DISCOVER,     /* ... of discoverPeers */
	TAG_P2P_CONNECT,      /* ... of connect */
	TAG_P2P_REMOVE,       /* ... of removeGroup */
	TAG_BT_SEARCH,        /* the NativeReceiver of a Bluetooth search */
	TAG_TEXT_SHOW,        /* Runnables on the UI thread: show the keyboard */
	TAG_TEXT_RETRY,       /* ... again, the view was not ready */
	TAG_TEXT_HIDE,        /* ... hide it */
	TAG_COUNT
};

static int helper_state;   /* 0 not tried, 1 loaded, -1 failed */
static jclass helper_handler, helper_receiver;
static jfieldID helper_handler_tag, helper_receiver_tag;
static jobject helper_parent_loader;

static void p2p_callback(JNIEnv *env, int tag, const char *name, jobjectArray args);
static void bt_receive(JNIEnv *env, jobject intent);
static void text_ui(JNIEnv *env, int tag);
static int text_register(JNIEnv *env, jobject loader);

static jobject JNICALL helper_invoke(JNIEnv *env, jobject thiz, jobject proxy, jobject m, jobjectArray args)
{
	char name[64];
	int tag = (int) (*env)->GetLongField(env, thiz, helper_handler_tag);
	cstr(env, callo(env, m, "getName", "()Ljava/lang/String;"), name, sizeof(name));
	/* a proxy sends Object's methods here too */
	if (!strcmp(name, "hashCode")) {
		jclass sys = (*env)->FindClass(env, "java/lang/System");
		jmethodID ih = sys ? (*env)->GetStaticMethodID(env, sys, "identityHashCode", "(Ljava/lang/Object;)I") : NULL;
		int h = ih ? (*env)->CallStaticIntMethod(env, sys, ih, proxy) : tag;
		jok(env);
		return scallo(env, "java/lang/Integer", "valueOf", "(I)Ljava/lang/Integer;", h);
	}
	if (!strcmp(name, "equals")) {
		jobject other = args ? (*env)->GetObjectArrayElement(env, args, 0) : NULL;
		return scallo(env, "java/lang/Boolean", "valueOf", "(Z)Ljava/lang/Boolean;",
			(*env)->IsSameObject(env, proxy, other) ? JNI_TRUE : JNI_FALSE);
	}
	if (!strcmp(name, "toString")) return jstr(env, "Scorched3D listener");
	if (tag >= TAG_TEXT_SHOW && tag <= TAG_TEXT_HIDE) {
		text_ui(env, tag); /* a Runnable, on the UI thread */
		return NULL;
	}
	p2p_callback(env, tag, name, args);
	return NULL;
}

static void JNICALL helper_on_receive(JNIEnv *env, jobject thiz, jobject context, jobject intent)
{
	(void) thiz; (void) context;
	bt_receive(env, intent);
}

/* a class loader for a DEX held in the library (local reference, or NULL) */
static jobject dex_loader(JNIEnv *env, const unsigned char *dex, size_t size, const char *file, jobject parent)
{
	jobject loader = NULL;
	if (sdk() >= 26) {
		jobject buf = (*env)->NewDirectByteBuffer(env, (void *) dex, (jlong) size);
		if (jok(env) && buf)
			loader = newo(env, "dalvik/system/InMemoryDexClassLoader",
				"(Ljava/nio/ByteBuffer;Ljava/lang/ClassLoader;)V", buf, parent);
	} else {
		/* Android 7: from a file in the code cache */
		char dir[512], path[600];
		jobject d = callo(env, activity(), "getCodeCacheDir", "()Ljava/io/File;");
		cstr(env, callo(env, d, "getAbsolutePath", "()Ljava/lang/String;"), dir, sizeof(dir));
		if (dir[0]) {
			FILE *f;
			snprintf(path, sizeof(path), "%s/%s", dir, file);
			unlink(path);
			f = fopen(path, "wb");
			if (f) {
				int ok = fwrite(dex, 1, size, f) == size;
				if (fclose(f) == 0 && ok) {
					chmod(path, 0400);
					loader = newo(env, "dalvik/system/DexClassLoader",
						"(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/lang/ClassLoader;)V",
						jstr(env, path), jstr(env, dir), NULL, parent);
				}
			}
		}
	}
	return loader;
}

static int helper_load(JNIEnv *env)
{
	static const JNINativeMethod handler_natives[] = {
		{ "invoke", "(Ljava/lang/Object;Ljava/lang/reflect/Method;[Ljava/lang/Object;)Ljava/lang/Object;",
			(void *) helper_invoke } };
	static const JNINativeMethod receiver_natives[] = {
		{ "onReceive", "(Landroid/content/Context;Landroid/content/Intent;)V", (void *) helper_on_receive } };
	jobject parent, loader = NULL, h, r;
	if (helper_state) return helper_state > 0;
	helper_state = -1;
	if (!env || (*env)->PushLocalFrame(env, 32) != 0) return 0;
	parent = callo(env, activity(), "getClassLoader", "()Ljava/lang/ClassLoader;");
	loader = dex_loader(env, s3d_helper_dex, sizeof(s3d_helper_dex), "s3d_helper.dex", parent);
	h = callo(env, loader, "loadClass", "(Ljava/lang/String;)Ljava/lang/Class;", jstr(env, "org.scorched3d.NativeHandler"));
	r = callo(env, loader, "loadClass", "(Ljava/lang/String;)Ljava/lang/Class;", jstr(env, "org.scorched3d.NativeReceiver"));
	if (h && r &&
		(*env)->RegisterNatives(env, (jclass) h, handler_natives, 1) == 0 && jok(env) &&
		(*env)->RegisterNatives(env, (jclass) r, receiver_natives, 1) == 0 && jok(env)) {
		helper_handler_tag = (*env)->GetFieldID(env, (jclass) h, "tag", "J");
		helper_receiver_tag = (*env)->GetFieldID(env, (jclass) r, "tag", "J");
		if (jok(env) && helper_handler_tag && helper_receiver_tag) {
			helper_handler = (jclass) (*env)->NewGlobalRef(env, h);
			helper_receiver = (jclass) (*env)->NewGlobalRef(env, r);
			helper_parent_loader = parent ? (*env)->NewGlobalRef(env, parent) : NULL;
			helper_state = 1;
		}
	}
	/* the keyboard's classes, a DEX of their own: optional (networking
	 * works without them, the keyboard then is NativeActivity's own) */
	if (helper_state > 0) {
		jobject tl = dex_loader(env, s3d_text_dex, sizeof(s3d_text_dex), "s3d_text.dex", parent);
		if (!tl || !text_register(env, tl)) LOGI("net: keyboard classes could not be loaded");
	}
	LOGI("net: helper classes %s", helper_state > 0 ? "loaded" : "could not be loaded");
	(*env)->PopLocalFrame(env, NULL);
	return helper_state > 0;
}

/* an object implementing the listener interface `iface` whose calls arrive
 * in p2p_callback() with `tag` (local reference) */
static jobject listener(JNIEnv *env, const char *iface, int tag)
{
	jobject handler, itf, proxy;
	jclass class_cls;
	jobjectArray arr;
	jmethodID ctor;
	if (!helper_load(env)) return NULL;
	ctor = (*env)->GetMethodID(env, helper_handler, "<init>", "()V");
	if (!jok(env) || !ctor) return NULL;
	handler = (*env)->NewObject(env, helper_handler, ctor);
	if (!jok(env) || !handler) return NULL;
	(*env)->SetLongField(env, handler, helper_handler_tag, (jlong) tag);
	itf = (*env)->FindClass(env, iface);
	class_cls = (*env)->FindClass(env, "java/lang/Class");
	if (!jok(env) || !itf || !class_cls) return NULL;
	arr = (*env)->NewObjectArray(env, 1, class_cls, itf);
	if (!jok(env) || !arr) return NULL;
	proxy = scallo(env, "java/lang/reflect/Proxy", "newProxyInstance",
		"(Ljava/lang/ClassLoader;[Ljava/lang/Class;Ljava/lang/reflect/InvocationHandler;)Ljava/lang/Object;",
		helper_parent_loader, arr, handler);
	return proxy;
}

/* ------------------------------------------------------------------ */
/* the on-screen keyboard                                               */

/* NativeActivity's own showSoftInput() brings up no keyboard on current
 * Android (its view is no text editor), and a keyboard that does come up
 * types through an InputConnection, not key events.  So: a 1x1 view in the
 * activity that says it is a text editor (NativeTextView) and hands the
 * keyboard a NativeInputConnection; what is typed arrives in the native
 * methods below (UI thread) and goes, as UTF-16 units, through a queue to
 * the game thread, which turns it into key presses (s3dp_android_text_pop).
 * Text that is still being composed (a word with suggestions) is typed as
 * it changes: what differs from before is erased and typed again. */

#define TEXTQ_SIZE 512
#define TEXT_BACKSPACE (-1)
#define TEXT_ENTER (-2)
#define TEXT_DONE (-3)      /* the keyboard was put away with its Done key */

static struct {
	pthread_mutex_t lock;
	int q[TEXTQ_SIZE], head, tail;
	jclass view_cls, conn_cls;   /* global */
	jmethodID view_ctor, conn_ctor;
	jobject view;                /* global; made on the UI thread */
	jchar composing[256];        /* typed already, still being composed (UI thread) */
	int composing_len;
	int retried;
} text = { PTHREAD_MUTEX_INITIALIZER };

static void text_push(int unit)
{
	pthread_mutex_lock(&text.lock);
	if ((text.head + 1) % TEXTQ_SIZE != text.tail) {
		text.q[text.head] = unit;
		text.head = (text.head + 1) % TEXTQ_SIZE;
	}
	pthread_mutex_unlock(&text.lock);
}

int s3dp_android_text_pop(int *unit)
{
	int got = 0;
	pthread_mutex_lock(&text.lock);
	if (text.tail != text.head) {
		*unit = text.q[text.tail];
		text.tail = (text.tail + 1) % TEXTQ_SIZE;
		got = 1;
	}
	pthread_mutex_unlock(&text.lock);
	return got;
}

static int text_units(JNIEnv *env, jobject chars, jchar *out, int max)
{
	jobject str = chars ? callo(env, chars, "toString", "()Ljava/lang/String;") : NULL;
	int n;
	if (!str) return 0;
	n = (*env)->GetStringLength(env, str);
	if (n > max) n = max;
	(*env)->GetStringRegion(env, (jstring) str, 0, n, out);
	(*env)->DeleteLocalRef(env, str);
	return jok(env) ? n : 0;
}

static void text_type(const jchar *u, int n)
{
	int i;
	for (i = 0; i < n; i++) text_push(u[i] == '\n' ? TEXT_ENTER : (int) u[i]);
}

/* erases what was typed from unit `from` of the composing text on */
static void text_erase_composing(int from)
{
	int i;
	for (i = from; i < text.composing_len; i++)
		if (text.composing[i] < 0xDC00 || text.composing[i] > 0xDFFF) text_push(TEXT_BACKSPACE);
}

/* the keyboard's text that is being composed is now `chars` (commit: and it
 * is final) */
static void text_compose(JNIEnv *env, jobject chars, int commit)
{
	jchar buf[256];
	int n = text_units(env, chars, buf, 256), same = 0;
	while (same < n && same < text.composing_len && buf[same] == text.composing[same]) same++;
	text_erase_composing(same);
	text_type(buf + same, n - same);
	if (commit) text.composing_len = 0;
	else {
		memcpy(text.composing, buf, (size_t) n * sizeof(jchar));
		text.composing_len = n;
	}
}

static void text_hide_ui(JNIEnv *env);

static jboolean JNICALL text_is_editor(JNIEnv *env, jobject thiz)
{
	(void) env; (void) thiz;
	return JNI_TRUE;
}

static jobject JNICALL text_create_connection(JNIEnv *env, jobject thiz, jobject info)
{
	jclass c = info ? (*env)->GetObjectClass(env, info) : NULL;
	if (c) {
		jfieldID type = (*env)->GetFieldID(env, c, "inputType", "I");
		jfieldID opts = (*env)->GetFieldID(env, c, "imeOptions", "I");
		/* plain text without suggestions, of the "visible password" kind:
		 * keyboards then start with letters and digits and type them one
		 * by one (a Japanese or Chinese keyboard would otherwise compose
		 * characters the game's font does not have); a Done key, never
		 * the full-screen editor of landscape phones */
		if (jok(env) && type && opts) {
			(*env)->SetIntField(env, info, type, 0x00000001 | 0x00000090 | 0x00080000);
			(*env)->SetIntField(env, info, opts, 6 | 0x02000000 | 0x10000000);
		}
		(*env)->DeleteLocalRef(env, c);
	}
	text.composing_len = 0;
	{
		/* (no exception may go back to the keyboard's caller) */
		jobject conn = (*env)->NewObject(env, text.conn_cls, text.conn_ctor, thiz, JNI_FALSE);
		return jok(env) ? conn : NULL;
	}
}

static jboolean JNICALL text_commit(JNIEnv *env, jobject thiz, jobject chars, jint pos)
{
	(void) thiz; (void) pos;
	text_compose(env, chars, 1);
	return JNI_TRUE;
}

static jboolean JNICALL text_set_composing(JNIEnv *env, jobject thiz, jobject chars, jint pos)
{
	(void) thiz; (void) pos;
	text_compose(env, chars, 0);
	return JNI_TRUE;
}

static jboolean JNICALL text_finish_composing(JNIEnv *env, jobject thiz)
{
	(void) env; (void) thiz;
	text.composing_len = 0; /* it stays typed */
	return JNI_TRUE;
}

static jboolean JNICALL text_delete(JNIEnv *env, jobject thiz, jint before, jint after)
{
	int i;
	(void) env; (void) thiz; (void) after;
	if (before > 64) before = 64;
	for (i = 0; i < before; i++) {
		if (text.composing_len > 0) text.composing_len--; /* (it ate into that) */
		text_push(TEXT_BACKSPACE);
	}
	return JNI_TRUE;
}

static jboolean JNICALL text_key(JNIEnv *env, jobject thiz, jobject event)
{
	int action, code;
	(void) thiz;
	if (!event) return JNI_FALSE;
	action = calli(env, event, "getAction", "()I");
	code = calli(env, event, "getKeyCode", "()I");
	if (action == 2) { /* ACTION_MULTIPLE: a string */
		jchar buf[256];
		int n = text_units(env, callo(env, event, "getCharacters", "()Ljava/lang/String;"), buf, 256);
		text_type(buf, n);
		return JNI_TRUE;
	}
	if (action != 0) return JNI_TRUE; /* (the key going up) */
	if (code == 67) text_push(TEXT_BACKSPACE);                  /* KEYCODE_DEL */
	else if (code == 66 || code == 160) text_push(TEXT_ENTER);  /* ENTER, NUMPAD_ENTER */
	else {
		int c = calli(env, event, "getUnicodeChar", "()I");
		if (c > 0 && c < 0x110000) {
			if (c >= 0x10000) {
				text_push(0xD800 + ((c - 0x10000) >> 10));
				text_push(0xDC00 + ((c - 0x10000) & 0x3FF));
			} else text_push(c);
		}
	}
	return JNI_TRUE;
}

static jboolean JNICALL text_action(JNIEnv *env, jobject thiz, jint action)
{
	(void) thiz; (void) action;
	text_hide_ui(env); /* Done: the keyboard goes */
	text_push(TEXT_DONE);
	return JNI_TRUE;
}

static int text_register(JNIEnv *env, jobject loader)
{
	static const JNINativeMethod view_natives[] = {
		{ "onCheckIsTextEditor", "()Z", (void *) text_is_editor },
		{ "onCreateInputConnection",
			"(Landroid/view/inputmethod/EditorInfo;)Landroid/view/inputmethod/InputConnection;",
			(void *) text_create_connection } };
	static const JNINativeMethod conn_natives[] = {
		{ "commitText", "(Ljava/lang/CharSequence;I)Z", (void *) text_commit },
		{ "setComposingText", "(Ljava/lang/CharSequence;I)Z", (void *) text_set_composing },
		{ "finishComposingText", "()Z", (void *) text_finish_composing },
		{ "deleteSurroundingText", "(II)Z", (void *) text_delete },
		{ "deleteSurroundingTextInCodePoints", "(II)Z", (void *) text_delete },
		{ "sendKeyEvent", "(Landroid/view/KeyEvent;)Z", (void *) text_key },
		{ "performEditorAction", "(I)Z", (void *) text_action } };
	jobject v = callo(env, loader, "loadClass", "(Ljava/lang/String;)Ljava/lang/Class;",
		jstr(env, "org.scorched3d.NativeTextView"));
	jobject c = callo(env, loader, "loadClass", "(Ljava/lang/String;)Ljava/lang/Class;",
		jstr(env, "org.scorched3d.NativeInputConnection"));
	if (!v || !c) return 0;
	if ((*env)->RegisterNatives(env, (jclass) v, view_natives, 2) != 0 || !jok(env)) return 0;
	if ((*env)->RegisterNatives(env, (jclass) c, conn_natives, 7) != 0 || !jok(env)) return 0;
	text.view_ctor = (*env)->GetMethodID(env, (jclass) v, "<init>", "(Landroid/content/Context;)V");
	text.conn_ctor = (*env)->GetMethodID(env, (jclass) c, "<init>", "(Landroid/view/View;Z)V");
	if (!jok(env) || !text.view_ctor || !text.conn_ctor) return 0;
	text.view_cls = (jclass) (*env)->NewGlobalRef(env, v);
	text.conn_cls = (jclass) (*env)->NewGlobalRef(env, c);
	LOGI("net: keyboard classes loaded");
	return 1;
}

/* (UI thread) */
static void text_show_ui(JNIEnv *env, int retry)
{
	jobject imm, r;
	int shown;
	if (!text.view) {
		jobject v = (*env)->NewObject(env, text.view_cls, text.view_ctor, activity());
		jobject lp, win;
		if (!jok(env) || !v) {
			/* this phone does not take the class after all: NativeActivity's
			 * own request from now on */
			LOGI("net: no text editor view, using the activity's keyboard request");
			text.view_cls = NULL;
			ANativeActivity_showSoftInput(s3dp_android_activity(), ANATIVEACTIVITY_SHOW_SOFT_INPUT_FORCED);
			return;
		}
		/* the keyboard lies over the game: the window is neither resized
		 * nor moved for it (NativeActivity asks for a resize, which would
		 * shrink the whole game into what the keyboard leaves) */
		win = callo(env, activity(), "getWindow", "()Landroid/view/Window;");
		if (win) callv(env, win, "setSoftInputMode", "(I)V", 0x30 /* SOFT_INPUT_ADJUST_NOTHING */);
		callv(env, v, "setFocusable", "(Z)V", JNI_TRUE);
		callv(env, v, "setFocusableInTouchMode", "(Z)V", JNI_TRUE);
		lp = newo(env, "android/view/ViewGroup$LayoutParams", "(II)V", 1, 1);
		if (!lp || !callv(env, activity(), "addContentView",
			"(Landroid/view/View;Landroid/view/ViewGroup$LayoutParams;)V", v, lp)) return;
		text.view = (*env)->NewGlobalRef(env, v);
	}
	callz(env, text.view, "requestFocus", "()Z");
	imm = service(env, "input_method");
	if (!retry) callv(env, imm, "restartInput", "(Landroid/view/View;)V", text.view);
	shown = callz(env, imm, "showSoftInput", "(Landroid/view/View;I)Z", text.view, 0);
	LOGI("net: keyboard %s", shown == 1 ? "shown" : "not shown yet");
	if (shown != 1 && !retry) {
		/* a view added just now is not in the window yet: once more soon */
		r = listener(env, "java/lang/Runnable", TAG_TEXT_RETRY);
		if (r) callz(env, text.view, "postDelayed", "(Ljava/lang/Runnable;J)Z", r, (jlong) 150);
	}
}

static void text_hide_ui(JNIEnv *env)
{
	jobject imm, token;
	if (!text.view) return;
	imm = service(env, "input_method");
	token = callo(env, text.view, "getWindowToken", "()Landroid/os/IBinder;");
	if (token) callz(env, imm, "hideSoftInputFromWindow", "(Landroid/os/IBinder;I)Z", token, 0);
	callv(env, text.view, "clearFocus", "()V");
	text.composing_len = 0;
}

static void text_ui(JNIEnv *env, int tag)
{
	if ((*env)->PushLocalFrame(env, 32) != 0) return;
	if (text.view_cls) {
		if (tag == TAG_TEXT_HIDE) text_hide_ui(env);
		else text_show_ui(env, tag == TAG_TEXT_RETRY);
	}
	(*env)->PopLocalFrame(env, NULL);
}

int s3dp_android_text_input(int show)
{
	JNIEnv *env = net_env(NULL);
	jobject r;
	int ok = 0;
	if (!env || !helper_load(env) || !text.view_cls) return 0;
	if ((*env)->PushLocalFrame(env, 16) != 0) return 0;
	r = listener(env, "java/lang/Runnable", show ? TAG_TEXT_SHOW : TAG_TEXT_HIDE);
	ok = r && callv(env, activity(), "runOnUiThread", "(Ljava/lang/Runnable;)V", r);
	(*env)->PopLocalFrame(env, NULL);
	return ok;
}

/* ------------------------------------------------------------------ */
/* Wi-Fi Direct                                                         */

#define P2P "android/net/wifi/p2p/WifiP2pManager"
#define P2P_CHANNEL "Landroid/net/wifi/p2p/WifiP2pManager$Channel;"
#define P2P_ACTION "Landroid/net/wifi/p2p/WifiP2pManager$ActionListener;"

static struct {
	pthread_mutex_t lock;
	int init;                 /* 0 not tried, 1 ready, -1 not available */
	jobject manager, channel; /* global */
	int channel_lost;
	int hosting, searching, active;
	int group_requested;      /* createGroup succeeded or is on its way */
	unsigned int next_poll, next_discover, next_create;
	s3dp_p2p_peer peers[16];
	int npeers;
	int group_formed, is_owner;
	char owner_ip[48];
	/* the group this phone owns, as a phone needs it to join by name
	 * (Bluetooth + Wi-Fi Direct) */
	char ssid[64], pass[80];
	unsigned int next_group_info;
	int action_result[TAG_COUNT]; /* 1 success, <= 0 -failure reason, 99 waiting */
	int host_problem;             /* the last createGroup failure: its reason + 1 */
} p2p = { PTHREAD_MUTEX_INITIALIZER };

/* UI thread (the listeners were made with the main looper) */
static void p2p_callback(JNIEnv *env, int tag, const char *name, jobjectArray args)
{
	jobject a0 = NULL;
	if (args && (*env)->GetArrayLength(env, args) > 0) a0 = (*env)->GetObjectArrayElement(env, args, 0);
	jok(env);
	if (tag == TAG_P2P_CHANNEL) {
		pthread_mutex_lock(&p2p.lock);
		p2p.channel_lost = 1;
		pthread_mutex_unlock(&p2p.lock);
		LOGI("net: Wi-Fi Direct channel lost");
	} else if (tag == TAG_P2P_PEERS && !strcmp(name, "onPeersAvailable")) {
		s3dp_p2p_peer found[16];
		int n = 0, i, len;
		jobject list = callo(env, a0, "getDeviceList", "()Ljava/util/Collection;");
		jobjectArray arr = (jobjectArray) callo(env, list, "toArray", "()[Ljava/lang/Object;");
		jfieldID fn = field(env, "android/net/wifi/p2p/WifiP2pDevice", "deviceName", "Ljava/lang/String;");
		jfieldID fa = field(env, "android/net/wifi/p2p/WifiP2pDevice", "deviceAddress", "Ljava/lang/String;");
		jfieldID fs = field(env, "android/net/wifi/p2p/WifiP2pDevice", "status", "I");
		len = arr ? (*env)->GetArrayLength(env, arr) : 0;
		for (i = 0; i < len && n < 16 && fn && fa && fs; i++) {
			jobject d = (*env)->GetObjectArrayElement(env, arr, i);
			jobject s;
			if (!jok(env) || !d) continue;
			s = (*env)->GetObjectField(env, d, fn);
			cstr(env, s, found[n].name, sizeof(found[n].name));
			(*env)->DeleteLocalRef(env, s);
			s = (*env)->GetObjectField(env, d, fa);
			cstr(env, s, found[n].address, sizeof(found[n].address));
			(*env)->DeleteLocalRef(env, s);
			found[n].status = (*env)->GetIntField(env, d, fs);
			(*env)->DeleteLocalRef(env, d);
			if (jok(env) && found[n].address[0]) n++;
		}
		pthread_mutex_lock(&p2p.lock);
		memcpy(p2p.peers, found, sizeof(found[0]) * (size_t) n);
		p2p.npeers = n;
		pthread_mutex_unlock(&p2p.lock);
	} else if (tag == TAG_P2P_GROUPINFO && !strcmp(name, "onGroupInfoAvailable")) {
		/* (null when there is no group) */
		char ssid[64] = "", pass[80] = "";
		if (a0) {
			cstr(env, callo(env, a0, "getNetworkName", "()Ljava/lang/String;"), ssid, sizeof(ssid));
			cstr(env, callo(env, a0, "getPassphrase", "()Ljava/lang/String;"), pass, sizeof(pass));
			jok(env);
		}
		pthread_mutex_lock(&p2p.lock);
		if (strcmp(ssid, p2p.ssid) || strcmp(pass, p2p.pass))
			LOGI("net: Wi-Fi Direct group %s", ssid[0] && pass[0] ? "has a name and a passphrase to pass on" : "has no name to pass on");
		snprintf(p2p.ssid, sizeof(p2p.ssid), "%s", ssid);
		snprintf(p2p.pass, sizeof(p2p.pass), "%s", pass);
		pthread_mutex_unlock(&p2p.lock);
	} else if (tag == TAG_P2P_CONNINFO && !strcmp(name, "onConnectionInfoAvailable")) {
		jfieldID ff = field(env, "android/net/wifi/p2p/WifiP2pInfo", "groupFormed", "Z");
		jfieldID fo = field(env, "android/net/wifi/p2p/WifiP2pInfo", "isGroupOwner", "Z");
		jfieldID fa = field(env, "android/net/wifi/p2p/WifiP2pInfo", "groupOwnerAddress", "Ljava/net/InetAddress;");
		int formed = 0, owner = 0;
		char ip[48] = "";
		if (a0 && ff && fo && fa) {
			formed = (*env)->GetBooleanField(env, a0, ff) ? 1 : 0;
			owner = (*env)->GetBooleanField(env, a0, fo) ? 1 : 0;
			cstr(env, callo(env, (*env)->GetObjectField(env, a0, fa), "getHostAddress", "()Ljava/lang/String;"),
				ip, sizeof(ip));
			jok(env);
		}
		pthread_mutex_lock(&p2p.lock);
		if (formed != p2p.group_formed || strcmp(ip, p2p.owner_ip))
			LOGI("net: Wi-Fi Direct group %s (owner %s%s)", formed ? "formed" : "none", ip,
				owner ? ", this phone" : "");
		p2p.group_formed = formed;
		p2p.is_owner = owner;
		snprintf(p2p.owner_ip, sizeof(p2p.owner_ip), "%s", ip);
		pthread_mutex_unlock(&p2p.lock);
	} else if (tag > TAG_P2P_CONNINFO && tag < TAG_BT_SEARCH) {
		int result = 1;
		if (!strcmp(name, "onFailure")) {
			int reason = 0;
			if (a0) reason = calli(env, a0, "intValue", "()I");
			result = reason > 0 ? -reason : 0;
		} else if (strcmp(name, "onSuccess")) {
			return;
		}
		pthread_mutex_lock(&p2p.lock);
		p2p.action_result[tag] = result;
		if (tag == TAG_P2P_CREATE && result <= 0) {
			p2p.group_requested = 0;
			p2p.host_problem = 1 - result; /* ERROR 0, P2P_UNSUPPORTED 1, BUSY 2 */
		}
		pthread_mutex_unlock(&p2p.lock);
		LOGI("net: Wi-Fi Direct action %d: %s %d", tag, result > 0 ? "done" : "failed", -result);
	}
}

static int p2p_init(JNIEnv *env)
{
	jobject m, looper, cl, ch;
	if (p2p.init) return p2p.init > 0;
	p2p.init = -1;
	if (!env || (*env)->PushLocalFrame(env, 16) != 0) return 0;
	if (helper_load(env) && (m = service(env, "wifip2p")) != NULL) {
		looper = scallo(env, "android/os/Looper", "getMainLooper", "()Landroid/os/Looper;");
		cl = listener(env, P2P "$ChannelListener", TAG_P2P_CHANNEL);
		ch = callo(env, m, "initialize",
			"(Landroid/content/Context;Landroid/os/Looper;L" P2P "$ChannelListener;)" P2P_CHANNEL,
			activity(), looper, cl);
		if (ch) {
			p2p.manager = (*env)->NewGlobalRef(env, m);
			p2p.channel = (*env)->NewGlobalRef(env, ch);
			p2p.init = 1;
		}
	}
	LOGI("net: Wi-Fi Direct %s", p2p.init > 0 ? "ready" : "not available");
	(*env)->PopLocalFrame(env, NULL);
	return p2p.init > 0;
}

/* manager.<name>(channel, ActionListener) */
static int p2p_action(JNIEnv *env, const char *name, int tag)
{
	jobject l = tag ? listener(env, P2P "$ActionListener", tag) : NULL;
	pthread_mutex_lock(&p2p.lock);
	p2p.action_result[tag] = 99;
	pthread_mutex_unlock(&p2p.lock);
	return callv(env, p2p.manager, name, "(" P2P_CHANNEL P2P_ACTION ")V", p2p.channel, l);
}

/* asks for the peers and the group now and then (game thread) */
static void p2p_poll(JNIEnv *env)
{
	unsigned int t = now_ms();
	int lost;
	if (p2p.init <= 0 || !p2p.active || (int) (t - p2p.next_poll) < 0) return;
	p2p.next_poll = t + 1000;
	if ((*env)->PushLocalFrame(env, 32) != 0) return;
	pthread_mutex_lock(&p2p.lock);
	lost = p2p.channel_lost;
	p2p.channel_lost = 0;
	pthread_mutex_unlock(&p2p.lock);
	if (lost) {
		/* the framework dropped the channel (Wi-Fi switched off and on...): a new one */
		jobject looper = scallo(env, "android/os/Looper", "getMainLooper", "()Landroid/os/Looper;");
		jobject cl = listener(env, P2P "$ChannelListener", TAG_P2P_CHANNEL);
		jobject ch = callo(env, p2p.manager, "initialize",
			"(Landroid/content/Context;Landroid/os/Looper;L" P2P "$ChannelListener;)" P2P_CHANNEL,
			activity(), looper, cl);
		if (ch) {
			(*env)->DeleteGlobalRef(env, p2p.channel);
			p2p.channel = (*env)->NewGlobalRef(env, ch);
			p2p.group_requested = 0;
		}
	}
	if (p2p.searching || p2p.hosting) {
		if ((int) (t - p2p.next_discover) >= 0) {
			/* a search lasts a couple of minutes; the owner of a group
			 * searching too stays easy to find */
			p2p.next_discover = t + 20000;
			p2p_action(env, "discoverPeers", TAG_P2P_DISCOVER);
		}
		callv(env, p2p.manager, "requestPeers", "(" P2P_CHANNEL "L" P2P "$PeerListListener;)V",
			p2p.channel, listener(env, P2P "$PeerListListener", TAG_P2P_PEERS));
	}
	if (p2p.hosting && p2p.group_requested && !p2p.group_formed && (int) (t - p2p.next_create) >= 15000) {
		/* asked for a group that never came (or went): ask again */
		p2p.group_requested = 0;
	}
	if (p2p.hosting && !p2p.group_requested && (int) (t - p2p.next_create) >= 0) {
		/* (again after a failure: a group of an earlier game may be in the way) */
		p2p.next_create = t + 4000;
		pthread_mutex_lock(&p2p.lock);
		lost = p2p.action_result[TAG_P2P_CREATE] < 0;
		if (lost) p2p.action_result[TAG_P2P_CREATE] = 0;
		pthread_mutex_unlock(&p2p.lock);
		if (lost) callv(env, p2p.manager, "removeGroup", "(" P2P_CHANNEL P2P_ACTION ")V", p2p.channel, NULL);
		else {
			p2p.group_requested = 1;
			p2p_action(env, "createGroup", TAG_P2P_CREATE);
		}
	}
	callv(env, p2p.manager, "requestConnectionInfo", "(" P2P_CHANNEL "L" P2P "$ConnectionInfoListener;)V",
		p2p.channel, listener(env, P2P "$ConnectionInfoListener", TAG_P2P_CONNINFO));
	if (p2p.hosting && p2p.group_formed && p2p.is_owner && (int) (t - p2p.next_group_info) >= 0) {
		/* the group's name and passphrase, for the phones that come by
		 * Bluetooth (asked again now and then: a group can be made anew) */
		p2p.next_group_info = t + (p2p.ssid[0] ? 15000 : 2000);
		callv(env, p2p.manager, "requestGroupInfo", "(" P2P_CHANNEL "L" P2P "$GroupInfoListener;)V",
			p2p.channel, listener(env, P2P "$GroupInfoListener", TAG_P2P_GROUPINFO));
	}
	(*env)->PopLocalFrame(env, NULL);
}

/* a Wi-Fi interface (wlan0, ...) that is up and has an IPv4 address */
static int wifi_has_address(void)
{
	struct ifaddrs *list = NULL, *i;
	int found = 0;
	if (getifaddrs(&list) != 0) return 0;
	for (i = list; i && !found; i = i->ifa_next) {
		if (!i->ifa_addr || i->ifa_addr->sa_family != AF_INET || !i->ifa_name) continue;
		if (!(i->ifa_flags & IFF_UP) || (i->ifa_flags & IFF_LOOPBACK)) continue;
		if (strncmp(i->ifa_name, "wlan", 4) == 0 || strncmp(i->ifa_name, "swlan", 5) == 0) found = 1;
	}
	freeifaddrs(list);
	return found;
}

/* Is Wi-Fi on?  1 yes, 0 no.  Some phones answer isWifiEnabled() wrongly
 * (or throw), so the Wi-Fi state, the Wi-Fi Direct state broadcast and the
 * phone's own addresses count too: any of them saying "on" is believed. */
static int wifi_on(JNIEnv *env)
{
	jobject wm, filter, intent;
	int on, st;
	if (wifi_has_address()) return 1;
	if ((*env)->PushLocalFrame(env, 16) != 0) return 0;
	wm = service(env, "wifi");
	on = callz(env, wm, "isWifiEnabled", "()Z");
	st = on == 1 ? 3 : calli(env, wm, "getWifiState", "()I"); /* 2 enabling, 3 enabled */
	if (on != 1 && st != 2 && st != 3) {
		/* the last (sticky) WIFI_P2P_STATE_CHANGED: 2 = enabled */
		filter = newo(env, "android/content/IntentFilter", "(Ljava/lang/String;)V",
			jstr(env, "android.net.wifi.p2p.STATE_CHANGED"));
		intent = filter ? callo(env, activity(), "registerReceiver",
			"(Landroid/content/BroadcastReceiver;Landroid/content/IntentFilter;)Landroid/content/Intent;",
			NULL, filter) : NULL;
		if (intent && calli(env, intent, "getIntExtra", "(Ljava/lang/String;I)I",
			jstr(env, "wifi_p2p_state"), 0) == 2) st = 3;
		LOGI("net: Wi-Fi seems off (isWifiEnabled %d, state %d, p2p %s)", on, st, intent ? "known" : "unknown");
	}
	(*env)->PopLocalFrame(env, NULL);
	return (on == 1 || st == 2 || st == 3) ? 1 : 0;
}

int s3dp_p2p_state(void)
{
	static unsigned int next_check = 0;
	static int last = 0;
	JNIEnv *env = net_env(NULL);
	unsigned int t = now_ms();
	if (!env || !p2p_init(env)) return -1;
	/* asked every frame while the Play with Friends screen shows */
	if (!next_check || (int) (t - next_check) >= 0) {
		next_check = t + 1000;
		if (!next_check) next_check = 1;
		last = wifi_on(env);
	}
	p2p_poll(env);
	return last;
}

int s3dp_p2p_host_state(void)
{
	JNIEnv *env = net_env(NULL);
	int state;
	if (!p2p.hosting) return 0;
	if (env) p2p_poll(env);
	pthread_mutex_lock(&p2p.lock);
	if (p2p.group_formed && p2p.is_owner) {
		p2p.host_problem = 0;
		state = 1;
	} else if (p2p.host_problem) state = p2p.host_problem > 3 ? -1 : -p2p.host_problem;
	else state = 2;
	pthread_mutex_unlock(&p2p.lock);
	return state;
}

int s3dp_p2p_host_start(void)
{
	JNIEnv *env = net_env(NULL);
	if (!env || !p2p_init(env)) return 0;
	p2p.active = p2p.hosting = 1;
	p2p.group_requested = 0;
	p2p.host_problem = 0;
	p2p.action_result[TAG_P2P_CREATE] = 0;
	p2p.next_create = p2p.next_poll = p2p.next_discover = now_ms();
	p2p_poll(env);
	return 1;
}

int s3dp_p2p_search(int on)
{
	JNIEnv *env = net_env(NULL);
	if (!env || !p2p_init(env)) return 0;
	if (on && !p2p.searching) {
		p2p.active = p2p.searching = 1;
		p2p.next_discover = p2p.next_poll = now_ms();
		p2p_poll(env);
	} else if (!on && p2p.searching) {
		p2p.searching = 0;
		if (!p2p.hosting) callv(env, p2p.manager, "stopPeerDiscovery", "(" P2P_CHANNEL P2P_ACTION ")V",
			p2p.channel, NULL);
	}
	return p2p.searching;
}

int s3dp_p2p_peers(s3dp_p2p_peer *out, int max)
{
	JNIEnv *env = net_env(NULL);
	int n;
	if (env) p2p_poll(env);
	pthread_mutex_lock(&p2p.lock);
	n = p2p.npeers < max ? p2p.npeers : max;
	memcpy(out, p2p.peers, sizeof(out[0]) * (size_t) n);
	pthread_mutex_unlock(&p2p.lock);
	return n;
}

int s3dp_p2p_connect(const char *address)
{
	JNIEnv *env = net_env(NULL);
	jobject config;
	jfieldID fa, fi;
	int ok = 0;
	if (!env || !p2p_init(env) || (*env)->PushLocalFrame(env, 16) != 0) return 0;
	config = newo(env, "android/net/wifi/p2p/WifiP2pConfig", "()V");
	fa = field(env, "android/net/wifi/p2p/WifiP2pConfig", "deviceAddress", "Ljava/lang/String;");
	fi = field(env, "android/net/wifi/p2p/WifiP2pConfig", "groupOwnerIntent", "I");
	if (config && fa && fi) {
		(*env)->SetObjectField(env, config, fa, jstr(env, address));
		(*env)->SetIntField(env, config, fi, 0); /* the host owns the group */
		pthread_mutex_lock(&p2p.lock);
		p2p.action_result[TAG_P2P_CONNECT] = 99;
		pthread_mutex_unlock(&p2p.lock);
		ok = callv(env, p2p.manager, "connect", "(" P2P_CHANNEL "Landroid/net/wifi/p2p/WifiP2pConfig;" P2P_ACTION ")V",
			p2p.channel, config, listener(env, P2P "$ActionListener", TAG_P2P_CONNECT));
		p2p.active = 1;
		LOGI("net: Wi-Fi Direct connecting to %s", address);
	}
	(*env)->PopLocalFrame(env, NULL);
	return ok;
}

/* Joins a group by its name and passphrase (Android 10 and later): no
 * search, and nobody is asked to accept an invitation. */
static int p2p_join(JNIEnv *env, const char *ssid, const char *pass)
{
	jobject builder, config = NULL;
	int ok = 0;
	if (sdk() < 29 || !p2p_init(env) || (*env)->PushLocalFrame(env, 16) != 0) return 0;
	builder = newo(env, "android/net/wifi/p2p/WifiP2pConfig$Builder", "()V");
	if (builder) {
		callo(env, builder, "setNetworkName", "(Ljava/lang/String;)Landroid/net/wifi/p2p/WifiP2pConfig$Builder;",
			jstr(env, ssid));
		callo(env, builder, "setPassphrase", "(Ljava/lang/String;)Landroid/net/wifi/p2p/WifiP2pConfig$Builder;",
			jstr(env, pass));
		if (jok(env)) config = callo(env, builder, "build", "()Landroid/net/wifi/p2p/WifiP2pConfig;");
	}
	if (config) {
		pthread_mutex_lock(&p2p.lock);
		p2p.action_result[TAG_P2P_CONNECT] = 99;
		pthread_mutex_unlock(&p2p.lock);
		ok = callv(env, p2p.manager, "connect", "(" P2P_CHANNEL "Landroid/net/wifi/p2p/WifiP2pConfig;" P2P_ACTION ")V",
			p2p.channel, config, listener(env, P2P "$ActionListener", TAG_P2P_CONNECT));
		p2p.active = 1;
	}
	LOGI("net: Wi-Fi Direct joining the host's group by its name: %s", ok ? "asked" : "not possible");
	(*env)->PopLocalFrame(env, NULL);
	return ok;
}

int s3dp_p2p_group(char owner_ip[48], int *is_owner)
{
	JNIEnv *env = net_env(NULL);
	int formed;
	if (env) p2p_poll(env);
	pthread_mutex_lock(&p2p.lock);
	formed = p2p.group_formed;
	if (owner_ip) snprintf(owner_ip, 48, "%s", p2p.owner_ip);
	if (is_owner) *is_owner = p2p.is_owner;
	pthread_mutex_unlock(&p2p.lock);
	return formed;
}

void s3dp_p2p_stop(void)
{
	JNIEnv *env = net_env(NULL);
	if (!env || p2p.init <= 0 || !p2p.active) return;
	if ((*env)->PushLocalFrame(env, 8) != 0) return;
	callv(env, p2p.manager, "stopPeerDiscovery", "(" P2P_CHANNEL P2P_ACTION ")V", p2p.channel, NULL);
	callv(env, p2p.manager, "cancelConnect", "(" P2P_CHANNEL P2P_ACTION ")V", p2p.channel, NULL);
	callv(env, p2p.manager, "removeGroup", "(" P2P_CHANNEL P2P_ACTION ")V", p2p.channel, NULL);
	(*env)->PopLocalFrame(env, NULL);
	pthread_mutex_lock(&p2p.lock);
	p2p.active = p2p.hosting = p2p.searching = p2p.group_requested = 0;
	p2p.npeers = 0;
	p2p.group_formed = p2p.is_owner = 0;
	p2p.owner_ip[0] = p2p.ssid[0] = p2p.pass[0] = '\0';
	pthread_mutex_unlock(&p2p.lock);
	LOGI("net: Wi-Fi Direct stopped");
}

/* ------------------------------------------------------------------ */
/* Bluetooth                                                            */

typedef struct bridge {
	jobject sock, in, out;   /* global */
	int fd;                  /* the TCP side (of a tunnel's Bluetooth carrier: the socket pair's end) */
	int host;                /* 1: a phone playing on our server, 0: our way to a host */
	int tunnel;              /* 1: the Bluetooth carrier of a tunnel (s3d_tunnel.h) */
	int closed, threads;
	struct bridge *next;
} bridge;

static struct {
	pthread_mutex_t lock;
	int adapter_tried;
	jobject adapter;          /* global */
	jobject receiver;         /* global NativeReceiver while searching */
	int searching;
	s3dp_bt_device found[24];
	int nfound;
	/* hosting */
	jobject server;           /* global BluetoothServerSocket */
	jobject server_tunnel;    /* ... of the service whose connections are tunnels */
	int hosting, host_port;
	/* joining */
	int join_state, join_port, join_cancel, join_listen_fd, join_generation;
	jobject join_sock;        /* global, while connecting */
	char join_addr[18];
	bridge *bridges;
	/* Bluetooth + Wi-Fi Direct */
	int boost;                /* joins are made as tunnels */
	int join_tunnel;          /* the joining side's tunnel, 0: none */
	int boost_p2p;            /* this phone joined a group for it */
	int info_version;         /* of what the host said */
	int info_port;
	char info_ips[6][48];
	char info_ssid[64], info_pass[80];
	unsigned int next_boost, next_p2p_join;
} bt = { PTHREAD_MUTEX_INITIALIZER, 0, NULL, NULL, 0, { { "", "", 0 } }, 0, NULL, NULL, 0, 0, 0, 0, 0, -1, 0 };

static jobject bt_adapter(JNIEnv *env)
{
	if (!bt.adapter_tried) {
		jobject a;
		bt.adapter_tried = 1;
		a = scallo(env, "android/bluetooth/BluetoothAdapter", "getDefaultAdapter",
			"()Landroid/bluetooth/BluetoothAdapter;");
		if (a) bt.adapter = (*env)->NewGlobalRef(env, a);
		LOGI("net: Bluetooth %s", bt.adapter ? "present" : "not present");
	}
	return bt.adapter;
}

static jobject bt_uuid(JNIEnv *env, int tunnel)
{
	return scallo(env, "java/util/UUID", "fromString", "(Ljava/lang/String;)Ljava/util/UUID;",
		jstr(env, tunnel ? S3D_BT_UUID_TUNNEL : S3D_BT_UUID));
}

int s3dp_bt_state(void)
{
	static unsigned int next_check = 0;
	static int last = 0;
	JNIEnv *env = net_env(NULL);
	unsigned int t = now_ms();
	if (!env || !bt_adapter(env)) return -1;
	/* asked every frame while the Play with Friends screen shows */
	if (!next_check || (int) (t - next_check) >= 0) {
		next_check = t + 500;
		if (!next_check) next_check = 1;
		last = callz(env, bt.adapter, "isEnabled", "()Z") > 0 ? 1 : 0;
	}
	return last;
}

void s3dp_bt_request_enable(void)
{
	JNIEnv *env = net_env(NULL);
	if (!env || (*env)->PushLocalFrame(env, 8) != 0) return;
	start_activity(env, "android.bluetooth.adapter.action.REQUEST_ENABLE", NULL);
	(*env)->PopLocalFrame(env, NULL);
}

void s3dp_bt_request_discoverable(int seconds)
{
	JNIEnv *env = net_env(NULL);
	jobject intent;
	if (!env || (*env)->PushLocalFrame(env, 8) != 0) return;
	intent = newo(env, "android/content/Intent", "(Ljava/lang/String;)V",
		jstr(env, "android.bluetooth.adapter.action.REQUEST_DISCOVERABLE"));
	if (intent && callo(env, intent, "putExtra", "(Ljava/lang/String;I)Landroid/content/Intent;",
		jstr(env, "android.bluetooth.adapter.extra.DISCOVERABLE_DURATION"), seconds))
		callv(env, activity(), "startActivity", "(Landroid/content/Intent;)V", intent);
	(*env)->PopLocalFrame(env, NULL);
}

void s3dp_bt_open_settings(void)
{
	JNIEnv *env = net_env(NULL);
	if (!env || (*env)->PushLocalFrame(env, 8) != 0) return;
	start_activity(env, "android.settings.BLUETOOTH_SETTINGS", NULL);
	(*env)->PopLocalFrame(env, NULL);
}

static void device_info(JNIEnv *env, jobject d, s3dp_bt_device *out)
{
	cstr(env, callo(env, d, "getAddress", "()Ljava/lang/String;"), out->address, sizeof(out->address));
	cstr(env, callo(env, d, "getName", "()Ljava/lang/String;"), out->name, sizeof(out->name));
	if (!out->name[0]) snprintf(out->name, sizeof(out->name), "%s", out->address);
}

int s3dp_bt_devices(s3dp_bt_device *out, int max)
{
	JNIEnv *env = net_env(NULL);
	int n = 0, i, j, len;
	jobjectArray arr;
	if (!env || !bt_adapter(env) || (*env)->PushLocalFrame(env, 64) != 0) return 0;
	arr = (jobjectArray) callo(env, callo(env, bt.adapter, "getBondedDevices", "()Ljava/util/Set;"),
		"toArray", "()[Ljava/lang/Object;");
	len = arr ? (*env)->GetArrayLength(env, arr) : 0;
	for (i = 0; i < len && n < max; i++) {
		jobject d = (*env)->GetObjectArrayElement(env, arr, i);
		if (!jok(env) || !d) continue;
		device_info(env, d, &out[n]);
		out[n].paired = 1;
		if (out[n].address[0]) n++;
		(*env)->DeleteLocalRef(env, d);
	}
	(*env)->PopLocalFrame(env, NULL);
	pthread_mutex_lock(&bt.lock);
	for (i = 0; i < bt.nfound && n < max; i++) {
		for (j = 0; j < n && strcmp(out[j].address, bt.found[i].address); j++) {}
		if (j == n) out[n++] = bt.found[i];
	}
	pthread_mutex_unlock(&bt.lock);
	return n;
}

/* UI thread: a device found / the search ended */
static void bt_receive(JNIEnv *env, jobject intent)
{
	char action[96];
	if ((*env)->PushLocalFrame(env, 16) != 0) return;
	cstr(env, callo(env, intent, "getAction", "()Ljava/lang/String;"), action, sizeof(action));
	if (!strcmp(action, "android.bluetooth.device.action.FOUND")) {
		s3dp_bt_device dev;
		jobject d = callo(env, intent, "getParcelableExtra", "(Ljava/lang/String;)Landroid/os/Parcelable;",
			jstr(env, "android.bluetooth.device.extra.DEVICE"));
		memset(&dev, 0, sizeof(dev));
		if (d) device_info(env, d, &dev);
		if (dev.address[0]) {
			int i;
			pthread_mutex_lock(&bt.lock);
			for (i = 0; i < bt.nfound && strcmp(bt.found[i].address, dev.address); i++) {}
			if (i < 24) {
				bt.found[i] = dev;
				if (i == bt.nfound) bt.nfound++;
			}
			pthread_mutex_unlock(&bt.lock);
		}
	} else if (!strcmp(action, "android.bluetooth.adapter.action.DISCOVERY_FINISHED")) {
		pthread_mutex_lock(&bt.lock);
		bt.searching = 0;
		pthread_mutex_unlock(&bt.lock);
	}
	(*env)->PopLocalFrame(env, NULL);
}

int s3dp_bt_search(int on)
{
	JNIEnv *env = net_env(NULL);
	int searching;
	if (!env || !bt_adapter(env) || (*env)->PushLocalFrame(env, 16) != 0) return 0;
	if (on) {
		pthread_mutex_lock(&bt.lock);
		searching = bt.searching;
		pthread_mutex_unlock(&bt.lock);
		if (!searching && helper_load(env)) {
			if (!bt.receiver) {
				jmethodID ctor = (*env)->GetMethodID(env, helper_receiver, "<init>", "()V");
				jobject r = jok(env) && ctor ? (*env)->NewObject(env, helper_receiver, ctor) : NULL;
				jobject filter = newo(env, "android/content/IntentFilter", "(Ljava/lang/String;)V",
					jstr(env, "android.bluetooth.device.action.FOUND"));
				if (jok(env) && r && filter) {
					jobject done;
					(*env)->SetLongField(env, r, helper_receiver_tag, (jlong) TAG_BT_SEARCH);
					callv(env, filter, "addAction", "(Ljava/lang/String;)V",
						jstr(env, "android.bluetooth.adapter.action.DISCOVERY_FINISHED"));
					/* Android 13+: say who may send (only the system sends these) */
					if (sdk() >= 33) done = callo(env, activity(), "registerReceiver",
						"(Landroid/content/BroadcastReceiver;Landroid/content/IntentFilter;I)Landroid/content/Intent;",
						r, filter, 2 /* RECEIVER_EXPORTED */);
					else done = callo(env, activity(), "registerReceiver",
						"(Landroid/content/BroadcastReceiver;Landroid/content/IntentFilter;)Landroid/content/Intent;",
						r, filter);
					(void) done;
					if (jok(env)) bt.receiver = (*env)->NewGlobalRef(env, r);
				}
			}
			if (bt.receiver && callz(env, bt.adapter, "startDiscovery", "()Z") > 0) {
				pthread_mutex_lock(&bt.lock);
				bt.searching = 1;
				pthread_mutex_unlock(&bt.lock);
				LOGI("net: Bluetooth search started");
			}
		}
	} else {
		callz(env, bt.adapter, "cancelDiscovery", "()Z");
		if (bt.receiver) {
			callv(env, activity(), "unregisterReceiver", "(Landroid/content/BroadcastReceiver;)V", bt.receiver);
			(*env)->DeleteGlobalRef(env, bt.receiver);
			bt.receiver = NULL;
		}
		pthread_mutex_lock(&bt.lock);
		bt.searching = 0;
		pthread_mutex_unlock(&bt.lock);
	}
	(*env)->PopLocalFrame(env, NULL);
	pthread_mutex_lock(&bt.lock);
	searching = bt.searching;
	pthread_mutex_unlock(&bt.lock);
	return searching;
}

/* ---- the byte bridges -------------------------------------------- */

static int send_all(int fd, const char *buf, int n)
{
	while (n > 0) {
		ssize_t w = send(fd, buf, (size_t) n, MSG_NOSIGNAL);
		if (w < 0 && errno == EINTR) continue;
		if (w <= 0) return -1;
		buf += w;
		n -= (int) w;
	}
	return 0;
}

static void bridge_close(JNIEnv *env, bridge *b)
{
	int first;
	pthread_mutex_lock(&bt.lock);
	first = !b->closed;
	b->closed = 1;
	pthread_mutex_unlock(&bt.lock);
	if (!first) return;
	shutdown(b->fd, SHUT_RDWR);           /* ends the recv() of the other thread */
	callv(env, b->sock, "close", "()V");  /* ends its read() */
}

/* each of the two threads at its end; the last one frees the bridge */
static void bridge_release(JNIEnv *env, bridge *b)
{
	bridge **p;
	int last;
	pthread_mutex_lock(&bt.lock);
	last = --b->threads == 0;
	if (last) {
		for (p = &bt.bridges; *p; p = &(*p)->next) if (*p == b) { *p = b->next; break; }
		/* (a tunnel may live on over Wi-Fi: it says itself when it is over) */
		if (!b->host && !b->tunnel && bt.join_state == 1) bt.join_state = 2;
	}
	pthread_mutex_unlock(&bt.lock);
	if (!last) return;
	LOGI("net: Bluetooth connection closed");
	close(b->fd);
	(*env)->DeleteGlobalRef(env, b->sock);
	(*env)->DeleteGlobalRef(env, b->in);
	(*env)->DeleteGlobalRef(env, b->out);
	free(b);
}

static void *bridge_from_bt(void *arg)
{
	bridge *b = (bridge *) arg;
	int attached;
	JNIEnv *env = net_env(&attached);
	char buf[4096];
	jbyteArray arr;
	jclass is;
	jmethodID read;
	if (!env) return NULL; /* (cannot happen: threads are started from Java-capable threads) */
	arr = (*env)->NewByteArray(env, (jsize) sizeof(buf));
	is = (*env)->FindClass(env, "java/io/InputStream");
	read = is ? (*env)->GetMethodID(env, is, "read", "([B)I") : NULL;
	if (jok(env) && arr && read) {
		for (;;) {
			int n = (*env)->CallIntMethod(env, b->in, read, arr);
			if (!jok(env) || n < 0) break;
			if (n == 0) continue;
			if (n > (int) sizeof(buf)) n = (int) sizeof(buf);
			(*env)->GetByteArrayRegion(env, arr, 0, n, (jbyte *) buf);
			if (send_all(b->fd, buf, n) < 0) break;
		}
	}
	if (arr) (*env)->DeleteLocalRef(env, arr);
	if (is) (*env)->DeleteLocalRef(env, is);
	bridge_close(env, b);
	bridge_release(env, b);
	net_detach(attached);
	return NULL;
}

static void *bridge_to_bt(void *arg)
{
	bridge *b = (bridge *) arg;
	int attached;
	JNIEnv *env = net_env(&attached);
	char buf[4096];
	jbyteArray arr;
	jclass os;
	jmethodID write;
	if (!env) return NULL;
	arr = (*env)->NewByteArray(env, (jsize) sizeof(buf));
	os = (*env)->FindClass(env, "java/io/OutputStream");
	write = os ? (*env)->GetMethodID(env, os, "write", "([BII)V") : NULL;
	if (jok(env) && arr && write) {
		for (;;) {
			ssize_t n = recv(b->fd, buf, sizeof(buf), 0);
			if (n < 0 && errno == EINTR) continue;
			if (n <= 0) break;
			(*env)->SetByteArrayRegion(env, arr, 0, (jsize) n, (const jbyte *) buf);
			(*env)->CallVoidMethod(env, b->out, write, arr, 0, (jint) n);
			if (!jok(env)) break;
		}
	}
	if (arr) (*env)->DeleteLocalRef(env, arr);
	if (os) (*env)->DeleteLocalRef(env, os);
	bridge_close(env, b);
	bridge_release(env, b);
	net_detach(attached);
	return NULL;
}

/* takes over the socket (closes it on failure) */
static int bridge_start(JNIEnv *env, jobject sock, int fd, int host, int tunnel)
{
	bridge *b = (bridge *) calloc(1, sizeof(bridge));
	jobject in = callo(env, sock, "getInputStream", "()Ljava/io/InputStream;");
	jobject out = callo(env, sock, "getOutputStream", "()Ljava/io/OutputStream;");
	pthread_attr_t attr;
	pthread_t t;
	int started = 0;
	if (!b || !in || !out) {
		free(b);
		callv(env, sock, "close", "()V");
		close(fd);
		return 0;
	}
	b->sock = (*env)->NewGlobalRef(env, sock);
	b->in = (*env)->NewGlobalRef(env, in);
	b->out = (*env)->NewGlobalRef(env, out);
	b->fd = fd;
	b->host = host;
	b->tunnel = tunnel;
	b->threads = 2;
	pthread_mutex_lock(&bt.lock);
	b->next = bt.bridges;
	bt.bridges = b;
	pthread_mutex_unlock(&bt.lock);
	pthread_attr_init(&attr);
	pthread_attr_setdetachstate(&attr, PTHREAD_CREATE_DETACHED);
	if (pthread_create(&t, &attr, bridge_from_bt, b) == 0) started++;
	else { bridge_close(env, b); bridge_release(env, b); }
	if (pthread_create(&t, &attr, bridge_to_bt, b) == 0) started++;
	else { bridge_close(env, b); bridge_release(env, b); }
	pthread_attr_destroy(&attr);
	LOGI("net: Bluetooth connection bridged (%s%s)", host ? "a player joined" : "to the host",
		tunnel ? ", as a tunnel's Bluetooth side" : "");
	return started == 2;
}

/* ---- Bluetooth + Wi-Fi Direct: the tunnels ------------------------- */

static void tunnel_log(const char *text)
{
	LOGI("%s", text);
}

static void tunnel_ended(int id, int host)
{
	if (host) return;
	pthread_mutex_lock(&bt.lock);
	if (bt.join_tunnel == id) {
		bt.join_tunnel = 0;
		if (bt.join_state == 1) bt.join_state = 2;
	}
	pthread_mutex_unlock(&bt.lock);
}

/* A Bluetooth connection (sock) and the game's own (fd) joined by a tunnel:
 * the tunnel's Bluetooth carrier is one end of a socket pair, the bridge
 * copies between the other end and the BluetoothSocket.  Takes over both;
 * returns the tunnel's number, 0 when it could not be done. */
static int tunnel_start(JNIEnv *env, jobject sock, int fd, int host)
{
	s3d_tunnel_config c;
	int pair[2];
	if (socketpair(AF_UNIX, SOCK_STREAM, 0, pair) != 0) {
		callv(env, sock, "close", "()V");
		close(fd);
		return 0;
	}
	if (!bridge_start(env, sock, pair[0], host, 1)) {
		/* (what was started of the bridge ends by itself and closes its end) */
		close(pair[1]);
		close(fd);
		return 0;
	}
	memset(&c, 0, sizeof(c));
	c.host = host;
	c.local_fd = fd;
	c.bt_fd = pair[1];
	c.log = tunnel_log;
	c.ended = tunnel_ended;
	if (!host) {
		/* a number that names this connection to the host's door for Wi-Fi */
		unsigned long long token = 0;
		int r = open("/dev/urandom", O_RDONLY);
		if (r >= 0) {
			if (read(r, &token, sizeof(token)) != (ssize_t) sizeof(token)) token = 0;
			close(r);
		}
		if (!token) token = ((unsigned long long) now_ms() << 20) ^ (unsigned long long) (uintptr_t) &c ^ 0x5bd1e9955bd1e995ull;
		c.token = token;
	}
	return s3d_tunnel_start(&c);
}

/* this phone's own addresses, with commas between */
static void own_addresses(char *out, size_t size)
{
	struct ifaddrs *list = NULL, *i;
	size_t used = 0;
	int n = 0, pass;
	out[0] = '\0';
	if (getifaddrs(&list) != 0) return;
	/* Wi-Fi's and Wi-Fi Direct's first (wlan0, p2p-wlan0-0, swlan0, ap0),
	 * then what else there is - never the mobile network's, which is of
	 * no use to a phone next to this one (rmnet_data0, ccmni0, pdp_ip0,
	 * wwan0, and the tunnels of such) */
	for (pass = 0; pass < 2; pass++) {
		for (i = list; i && n < 6; i = i->ifa_next) {
			static const char *const wifi[] = { "wlan", "p2p", "swlan", "ap", "softap", NULL };
			static const char *const mobile[] = { "rmnet", "ccmni", "pdp", "wwan", "dummy", "tun", "ppp", "clat", NULL };
			const char *name = i->ifa_name ? i->ifa_name : "";
			char ip[48];
			int k, is_wifi = 0, is_mobile = 0;
			if (!i->ifa_addr || i->ifa_addr->sa_family != AF_INET) continue;
			if (!(i->ifa_flags & IFF_UP) || (i->ifa_flags & IFF_LOOPBACK)) continue;
			for (k = 0; wifi[k]; k++) if (!strncmp(name, wifi[k], strlen(wifi[k]))) is_wifi = 1;
			for (k = 0; mobile[k]; k++) if (strstr(name, mobile[k])) is_mobile = 1;
			if (is_mobile || is_wifi != (pass == 0)) continue;
			if (!inet_ntop(AF_INET, &((struct sockaddr_in *) i->ifa_addr)->sin_addr, ip, sizeof(ip))) continue;
			if (used + strlen(ip) + 2 > size) break;
			used += (size_t) snprintf(out + used, size - used, "%s%s", n ? "," : "", ip);
			n++;
		}
	}
	freeifaddrs(list);
}

/* hosting: what the phones that come by Bluetooth are told */
static void boost_host_poll(JNIEnv *env)
{
	char text[512], ips[320], ssid[64], pass[80];
	int port;
	pthread_mutex_lock(&bt.lock);
	port = bt.server_tunnel != NULL;
	pthread_mutex_unlock(&bt.lock);
	if (!port || (port = s3d_tunnel_listen()) == 0) return;
	/* (the group, its name and its passphrase come by asking) */
	if (p2p.hosting) p2p_poll(env);
	own_addresses(ips, sizeof(ips));
	pthread_mutex_lock(&p2p.lock);
	snprintf(ssid, sizeof(ssid), "%s", p2p.hosting && p2p.group_formed && p2p.is_owner ? p2p.ssid : "");
	snprintf(pass, sizeof(pass), "%s", ssid[0] ? p2p.pass : "");
	pthread_mutex_unlock(&p2p.lock);
	if (getenv("S3D_TEST_TUNNEL_IPS")) snprintf(ips, sizeof(ips), "%s", getenv("S3D_TEST_TUNNEL_IPS"));
	snprintf(text, sizeof(text), "v=1\nport=%d\nip=%s\nssid=%s\npass=%s\n", port, ips, ssid, pass);
	s3d_tunnel_set_info(text);
}

/* joined: what the host said is acted on - its Wi-Fi Direct group joined,
 * the tunnel told where to try */
static void boost_join_poll(JNIEnv *env, int tunnel)
{
	char info[512], list[256], owner[48] = "";
	int version = s3d_tunnel_get_info(tunnel, info, sizeof(info)), formed = 0, k;
	size_t used = 0;
	unsigned int t = now_ms();
	if (version != bt.info_version) {
		char *line, *save = NULL, group[64 + 80];
		snprintf(group, sizeof(group), "%s\n%s", bt.info_ssid, bt.info_pass);
		bt.info_version = version;
		bt.info_port = 0;
		bt.info_ssid[0] = bt.info_pass[0] = '\0';
		memset(bt.info_ips, 0, sizeof(bt.info_ips));
		for (line = strtok_r(info, "\n", &save); line; line = strtok_r(NULL, "\n", &save)) {
			if (!strncmp(line, "port=", 5)) bt.info_port = atoi(line + 5);
			else if (!strncmp(line, "ssid=", 5)) snprintf(bt.info_ssid, sizeof(bt.info_ssid), "%s", line + 5);
			else if (!strncmp(line, "pass=", 5)) snprintf(bt.info_pass, sizeof(bt.info_pass), "%s", line + 5);
			else if (!strncmp(line, "ip=", 3)) {
				char *ip, *save2 = NULL;
				int n = 0;
				for (ip = strtok_r(line + 3, ",", &save2); ip && n < 6; ip = strtok_r(NULL, ",", &save2))
					snprintf(bt.info_ips[n++], sizeof(bt.info_ips[0]), "%s", ip);
			}
		}
		LOGI("net: the host can be reached over Wi-Fi at port %d%s", bt.info_port,
			bt.info_ssid[0] ? ", and has a Wi-Fi Direct group to join" : "");
		/* A group that is new to this phone is joined now - or after a
		 * moment for the host's own addresses: two phones on one Wi-Fi
		 * network need no group.  (The same group told again changes
		 * nothing: it is asked for again when its time has come.) */
		{
			char now_group[64 + 80];
			snprintf(now_group, sizeof(now_group), "%s\n%s", bt.info_ssid, bt.info_pass);
			if (strcmp(group, now_group)) {
				bt.next_p2p_join = t;
				for (k = 0; k < 6 && bt.info_ips[k][0]; k++)
					if (strncmp(bt.info_ips[k], "192.168.49.", 11)) bt.next_p2p_join = t + 5000;
			}
		}
	}
	if (!bt.info_port) return;

	/* the host's group: joined by its name - while the game is not on
	 * Wi-Fi anyway - and asked again when nothing came of it */
	if (bt.info_ssid[0] && bt.info_pass[0] && sdk() >= 29 && s3dp_net_permission(S3DP_NET_WIFI_DIRECT, 0) &&
		(bt.boost_p2p || s3d_tunnel_state(tunnel) < 3) && p2p_init(env) && wifi_on(env)) {
		pthread_mutex_lock(&p2p.lock);
		formed = p2p.group_formed && !p2p.is_owner;
		snprintf(owner, sizeof(owner), "%s", formed ? p2p.owner_ip : "");
		pthread_mutex_unlock(&p2p.lock);
		if (!formed && s3d_tunnel_state(tunnel) < 3 && (int) (t - bt.next_p2p_join) >= 0) {
			bt.next_p2p_join = t + 30000;
			if (p2p_join(env, bt.info_ssid, bt.info_pass)) bt.boost_p2p = 1;
		}
		p2p_poll(env);
	}

	/* where the tunnel is to try: the group's owner once this phone is in
	 * the group, then the host's other addresses (the same Wi-Fi network).
	 * The addresses of a group this phone is not in lead nowhere. */
	list[0] = '\0';
	if (owner[0]) used += (size_t) snprintf(list + used, sizeof(list) - used, "%s:%d", owner, bt.info_port);
	for (k = 0; k < 6 && bt.info_ips[k][0]; k++) {
		if (!strcmp(bt.info_ips[k], owner) || !strncmp(bt.info_ips[k], "192.168.49.", 11)) continue;
		if (used + strlen(bt.info_ips[k]) + 10 > sizeof(list)) break;
		used += (size_t) snprintf(list + used, sizeof(list) - used, "%s%s:%d", used ? " " : "", bt.info_ips[k], bt.info_port);
	}
	s3d_tunnel_set_candidates(tunnel, list);
}

void s3dp_bt_boost(int on)
{
	bt.boost = on ? 1 : 0;
}

int s3dp_bt_link(void)
{
	JNIEnv *env = net_env(NULL);
	unsigned int t = now_ms();
	int tunnel, hosting, state;
	bridge *b;
	pthread_mutex_lock(&bt.lock);
	tunnel = bt.join_tunnel;
	hosting = bt.hosting;
	pthread_mutex_unlock(&bt.lock);
	if (env && (int) (t - bt.next_boost) >= 0) {
		bt.next_boost = t + 1000;
		if (hosting) boost_host_poll(env);
		if (tunnel) boost_join_poll(env, tunnel);
	}
	state = tunnel ? s3d_tunnel_state(tunnel) : (hosting ? s3d_tunnel_best(1) : 0);
	if (!state) {
		/* (the plain kind) */
		pthread_mutex_lock(&bt.lock);
		for (b = bt.bridges; b; b = b->next) if (!b->closed && !b->tunnel) state = 1;
		pthread_mutex_unlock(&bt.lock);
	}
	return state;
}

static void bridges_close(JNIEnv *env, int host)
{
	/* closing makes the threads end and free them; the list may change
	 * meanwhile, so one at a time from the start */
	for (;;) {
		bridge *b;
		jobject sock = NULL;
		int fd = -1;
		pthread_mutex_lock(&bt.lock);
		for (b = bt.bridges; b && (b->host != host || b->closed); b = b->next) {}
		if (b) {
			b->closed = 1;
			sock = (*env)->NewLocalRef(env, b->sock);
			fd = b->fd;
			shutdown(fd, SHUT_RDWR);
		}
		pthread_mutex_unlock(&bt.lock);
		if (!b) break;
		if (sock) {
			callv(env, sock, "close", "()V");
			(*env)->DeleteLocalRef(env, sock);
		}
	}
}

static int tcp_connect_local(int port)
{
	struct sockaddr_in a;
	int fd = socket(AF_INET, SOCK_STREAM, 0), one = 1;
	if (fd < 0) return -1;
	memset(&a, 0, sizeof(a));
	a.sin_family = AF_INET;
	a.sin_port = htons((unsigned short) port);
	a.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
	if (connect(fd, (struct sockaddr *) &a, sizeof(a)) != 0) {
		close(fd);
		return -1;
	}
	setsockopt(fd, IPPROTO_TCP, TCP_NODELAY, &one, sizeof(one));
	return fd;
}

/* ---- hosting ----------------------------------------------------- */

static void *bt_accept_thread(void *arg)
{
	jobject server = (jobject) arg; /* global, ours */
	int attached, tunnel = 0;
	JNIEnv *env = net_env(&attached);
	if (!env) return NULL;
	for (;;) {
		jobject s;
		int fd, port, hosting;
		if ((*env)->PushLocalFrame(env, 16) != 0) break;
		s = callo(env, server, "accept", "()Landroid/bluetooth/BluetoothSocket;");
		pthread_mutex_lock(&bt.lock);
		/* (which of the two services this thread listens at) */
		tunnel = bt.server_tunnel && (*env)->IsSameObject(env, bt.server_tunnel, server);
		hosting = bt.hosting && (tunnel || (bt.server && (*env)->IsSameObject(env, bt.server, server)));
		port = bt.host_port;
		pthread_mutex_unlock(&bt.lock);
		if (!s || !hosting) {
			if (s) callv(env, s, "close", "()V");
			(*env)->PopLocalFrame(env, NULL);
			break;
		}
		fd = tcp_connect_local(port);
		if (fd < 0) callv(env, s, "close", "()V");
		else if (tunnel) tunnel_start(env, s, fd, 1);
		else bridge_start(env, s, fd, 1, 0);
		(*env)->PopLocalFrame(env, NULL);
	}
	(*env)->DeleteGlobalRef(env, server);
	LOGI("net: Bluetooth hosting ended");
	net_detach(attached);
	return NULL;
}

int s3dp_bt_host_start(int port)
{
	JNIEnv *env = net_env(NULL);
	jobject ss;
	pthread_t t;
	pthread_attr_t attr;
	int ok = 0;
	if (bt.hosting) return 1;
	if (!env || !bt_adapter(env) || (*env)->PushLocalFrame(env, 16) != 0) return 0;
	ss = callo(env, bt.adapter, "listenUsingInsecureRfcommWithServiceRecord",
		"(Ljava/lang/String;Ljava/util/UUID;)Landroid/bluetooth/BluetoothServerSocket;",
		jstr(env, "Scorched3D"), bt_uuid(env, 0));
	if (ss) {
		jobject mine = (*env)->NewGlobalRef(env, ss);
		pthread_mutex_lock(&bt.lock);
		bt.server = (*env)->NewGlobalRef(env, ss);
		bt.host_port = port;
		bt.hosting = 1;
		pthread_mutex_unlock(&bt.lock);
		pthread_attr_init(&attr);
		pthread_attr_setdetachstate(&attr, PTHREAD_CREATE_DETACHED);
		ok = pthread_create(&t, &attr, bt_accept_thread, mine) == 0;
		pthread_attr_destroy(&attr);
		if (!ok) {
			(*env)->DeleteGlobalRef(env, mine);
			s3dp_bt_host_stop();
		}
	}
	if (ok && bt.boost) {
		/* the second service: for the phones that come with "Bluetooth +
		 * Wi-Fi Direct" (hosting goes on without it if it cannot be had) */
		int ok2 = 0;
		ss = callo(env, bt.adapter, "listenUsingInsecureRfcommWithServiceRecord",
			"(Ljava/lang/String;Ljava/util/UUID;)Landroid/bluetooth/BluetoothServerSocket;",
			jstr(env, "Scorched3D+"), bt_uuid(env, 1));
		if (ss) {
			jobject mine = (*env)->NewGlobalRef(env, ss);
			pthread_mutex_lock(&bt.lock);
			bt.server_tunnel = (*env)->NewGlobalRef(env, ss);
			pthread_mutex_unlock(&bt.lock);
			pthread_attr_init(&attr);
			pthread_attr_setdetachstate(&attr, PTHREAD_CREATE_DETACHED);
			ok2 = pthread_create(&t, &attr, bt_accept_thread, mine) == 0;
			pthread_attr_destroy(&attr);
			if (!ok2) {
				(*env)->DeleteGlobalRef(env, mine);
				pthread_mutex_lock(&bt.lock);
				(*env)->DeleteGlobalRef(env, bt.server_tunnel);
				bt.server_tunnel = NULL;
				pthread_mutex_unlock(&bt.lock);
				callv(env, ss, "close", "()V");
			}
		}
		jok(env);
		LOGI("net: Bluetooth hosting for Bluetooth + Wi-Fi Direct %s (Wi-Fi door at port %d)",
			ok2 ? "started" : "not possible", ok2 ? s3d_tunnel_listen() : 0);
	}
	LOGI("net: Bluetooth hosting %s (game port %d)", ok ? "started" : "failed", port);
	(*env)->PopLocalFrame(env, NULL);
	return ok;
}

void s3dp_bt_host_stop(void)
{
	JNIEnv *env = net_env(NULL);
	jobject server, server_tunnel;
	if (!env) return;
	pthread_mutex_lock(&bt.lock);
	server = bt.server;
	server_tunnel = bt.server_tunnel;
	bt.server = bt.server_tunnel = NULL;
	bt.hosting = 0;
	pthread_mutex_unlock(&bt.lock);
	if (server) {
		callv(env, server, "close", "()V"); /* accept() throws: the thread ends */
		(*env)->DeleteGlobalRef(env, server);
	}
	if (server_tunnel) {
		callv(env, server_tunnel, "close", "()V");
		(*env)->DeleteGlobalRef(env, server_tunnel);
	}
	s3d_tunnel_close_all(1);
	s3d_tunnel_listen_stop();
	bridges_close(env, 1);
}

int s3dp_bt_host_count(void)
{
	bridge *b;
	int n = 0;
	pthread_mutex_lock(&bt.lock);
	for (b = bt.bridges; b; b = b->next) if (b->host && !b->closed && !b->tunnel) n++;
	pthread_mutex_unlock(&bt.lock);
	/* (a tunnel counts while it lives - over Wi-Fi alone as well) */
	return n + s3d_tunnel_count(1);
}

/* ---- joining ----------------------------------------------------- */

static void *bt_join_thread(void *arg)
{
	int generation = (int) (intptr_t) arg;
	int attached, attempt, connected = 0, lfd = -1, fd = -1, boost;
	JNIEnv *env = net_env(&attached);
	jobject dev, uuid, sock = NULL;
	char addr[18];
	struct sockaddr_in a;
	socklen_t alen = sizeof(a);
	if (!env) return NULL;
	if ((*env)->PushLocalFrame(env, 32) != 0) goto out;
	pthread_mutex_lock(&bt.lock);
	snprintf(addr, sizeof(addr), "%s", bt.join_addr);
	boost = bt.boost;
	pthread_mutex_unlock(&bt.lock);
	callz(env, bt.adapter, "cancelDiscovery", "()Z"); /* a search slows connecting down */
	dev = callo(env, bt.adapter, "getRemoteDevice", "(Ljava/lang/String;)Landroid/bluetooth/BluetoothDevice;",
		jstr(env, addr));
	uuid = bt_uuid(env, boost);
	for (attempt = 0; attempt < 2 && dev && uuid && !connected; attempt++) {
		int cancelled;
		/* first without pairing; phones paired already may insist on the secure kind */
		sock = callo(env, dev, attempt ? "createRfcommSocketToServiceRecord" : "createInsecureRfcommSocketToServiceRecord",
			"(Ljava/util/UUID;)Landroid/bluetooth/BluetoothSocket;", uuid);
		pthread_mutex_lock(&bt.lock);
		cancelled = bt.join_cancel || bt.join_generation != generation;
		if (!cancelled && sock) bt.join_sock = (*env)->NewGlobalRef(env, sock);
		pthread_mutex_unlock(&bt.lock);
		if (cancelled || !sock) break;
		LOGI("net: Bluetooth connecting to %s (%s%s)", addr, attempt ? "secure" : "insecure",
			boost ? ", for Bluetooth + Wi-Fi Direct" : "");
		connected = callv(env, sock, "connect", "()V");
		pthread_mutex_lock(&bt.lock);
		if (bt.join_sock) (*env)->DeleteGlobalRef(env, bt.join_sock);
		bt.join_sock = NULL;
		cancelled = bt.join_cancel || bt.join_generation != generation;
		pthread_mutex_unlock(&bt.lock);
		if (!connected || cancelled) {
			callv(env, sock, "close", "()V");
			connected = 0;
			if (cancelled) break;
		}
	}
	if (!connected) goto failed;

	/* the game connects here */
	lfd = socket(AF_INET, SOCK_STREAM, 0);
	memset(&a, 0, sizeof(a));
	a.sin_family = AF_INET;
	a.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
	if (lfd < 0 || bind(lfd, (struct sockaddr *) &a, sizeof(a)) != 0 || listen(lfd, 1) != 0 ||
		getsockname(lfd, (struct sockaddr *) &a, &alen) != 0) {
		callv(env, sock, "close", "()V");
		goto failed;
	}
	pthread_mutex_lock(&bt.lock);
	if (bt.join_generation == generation && !bt.join_cancel) {
		bt.join_port = ntohs(a.sin_port);
		bt.join_listen_fd = lfd;
		bt.join_state = 1;
	}
	pthread_mutex_unlock(&bt.lock);
	LOGI("net: Bluetooth connected to %s, game port %d", addr, ntohs(a.sin_port));
	{
		struct pollfd p;
		p.fd = lfd;
		p.events = POLLIN;
		if (poll(&p, 1, 60000) == 1 && (p.revents & POLLIN)) fd = accept(lfd, NULL, NULL);
	}
	pthread_mutex_lock(&bt.lock);
	if (bt.join_listen_fd == lfd) bt.join_listen_fd = -1;
	pthread_mutex_unlock(&bt.lock);
	close(lfd);
	if (fd < 0) {
		callv(env, sock, "close", "()V");
		goto failed;
	}
	{
		int one = 1;
		setsockopt(fd, IPPROTO_TCP, TCP_NODELAY, &one, sizeof(one));
	}
	if (boost) {
		int id = tunnel_start(env, sock, fd, 0);
		pthread_mutex_lock(&bt.lock);
		if (id && bt.join_generation == generation && !bt.join_cancel) {
			bt.join_tunnel = id;
			bt.info_version = 0;
			bt.info_port = 0;
			bt.info_ssid[0] = bt.info_pass[0] = '\0';
		} else if (id) s3d_tunnel_close(id);
		pthread_mutex_unlock(&bt.lock);
		if (!id) goto failed;
	} else bridge_start(env, sock, fd, 0, 0);
	goto done;
failed:
	pthread_mutex_lock(&bt.lock);
	if (bt.join_generation == generation) bt.join_state = -1;
	pthread_mutex_unlock(&bt.lock);
	LOGI("net: Bluetooth connection to %s failed", addr);
done:
	(*env)->PopLocalFrame(env, NULL);
out:
	net_detach(attached);
	return NULL;
}

int s3dp_bt_join_start(const char *address)
{
	JNIEnv *env = net_env(NULL);
	pthread_t t;
	pthread_attr_t attr;
	int generation, ok;
	if (!env || !bt_adapter(env) || !address) return 0;
	s3dp_bt_join_stop();
	pthread_mutex_lock(&bt.lock);
	snprintf(bt.join_addr, sizeof(bt.join_addr), "%s", address);
	bt.join_state = 0;
	bt.join_port = 0;
	bt.join_cancel = 0;
	generation = ++bt.join_generation;
	pthread_mutex_unlock(&bt.lock);
	pthread_attr_init(&attr);
	pthread_attr_setdetachstate(&attr, PTHREAD_CREATE_DETACHED);
	ok = pthread_create(&t, &attr, bt_join_thread, (void *) (intptr_t) generation) == 0;
	pthread_attr_destroy(&attr);
	if (!ok) bt.join_state = -1;
	return ok;
}

int s3dp_bt_join_state(int *port)
{
	int s;
	pthread_mutex_lock(&bt.lock);
	s = bt.join_state;
	if (port) *port = bt.join_port;
	pthread_mutex_unlock(&bt.lock);
	return s;
}

void s3dp_bt_join_stop(void)
{
	JNIEnv *env = net_env(NULL);
	jobject sock = NULL;
	if (!env) return;
	pthread_mutex_lock(&bt.lock);
	bt.join_cancel = 1;
	bt.join_generation++;
	if (bt.join_sock) sock = (*env)->NewLocalRef(env, bt.join_sock);
	if (bt.join_listen_fd >= 0) shutdown(bt.join_listen_fd, SHUT_RDWR);
	bt.join_state = 0;
	bt.join_port = 0;
	pthread_mutex_unlock(&bt.lock);
	if (sock) {
		callv(env, sock, "close", "()V"); /* connect() gives up */
		(*env)->DeleteLocalRef(env, sock);
	}
	s3d_tunnel_close_all(0);
	pthread_mutex_lock(&bt.lock);
	bt.join_tunnel = 0;
	pthread_mutex_unlock(&bt.lock);
	if (bt.boost_p2p) {
		/* (the host's group, joined for the tunnel) */
		bt.boost_p2p = 0;
		s3dp_p2p_stop();
	}
	bridges_close(env, 0);
}

/* ------------------------------------------------------------------ */

void s3dp_net_shutdown(void)
{
	/* only what was used (no Java calls otherwise) */
	if (bt.join_generation || bt.bridges) s3dp_bt_join_stop();
	if (bt.hosting) s3dp_bt_host_stop();
	if (bt.receiver) s3dp_bt_search(0);
	if (p2p.active) s3dp_p2p_stop();
	if (multicast_lock) s3dp_net_multicast_lock(0);
}
