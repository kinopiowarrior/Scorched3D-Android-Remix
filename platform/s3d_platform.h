/*
 * Scorched3D mobile port - platform abstraction.
 *
 * The game talks to the OS through SDL 1.2.  On Android there is no SDL 1.2
 * backend, so this port adds a small SDL video driver ("s3d") that forwards
 * everything to one of two backends implementing this header:
 *
 *   platform/android/android_backend.c   NativeActivity + EGL + touch input
 *   platform/headless/headless_backend.c EGL pbuffer + scripted input, used to
 *                                        test the exact same code on Linux
 *
 * Copyright (c) 2026, released under the GPL v2 or later like Scorched3D.
 */
#ifndef S3D_PLATFORM_H
#define S3D_PLATFORM_H

#ifdef __cplusplus
extern "C" {
#endif

/* ------------------------------------------------------------------ */
/* Implemented by the backend                                          */
/* ------------------------------------------------------------------ */

/* Prepare the process: environment, data directory, logging.
 * Called at the very start of the game's main(). */
int s3dp_startup(void);

/* Size of the render buffer in pixels.  Blocks until a window exists. */
void s3dp_get_window_size(int *w, int *h);

/* Physical size of the display (in pixels) and its density in dpi. */
void s3dp_get_display_info(int *phys_w, int *phys_h, float *dpi);

/* Create the GLES2 context and window surface; gl4es is initialised here.
 * samples: multisample anti-aliasing wanted (0, 2, 4; a config without is
 * used when the device has none).  Returns 0 on success. */
int s3dp_gl_create(int depth_bits, int samples);
/* the multisampling the window surface really has */
int s3dp_gl_samples(void);
/* multisampling for the next start (0, 2, 4; saved with the render height) */
void s3dp_set_samples(int samples);
void s3dp_gl_swap(void);
void s3dp_gl_destroy(void);

enum {
	S3DP_EV_NONE = 0,
	S3DP_EV_TOUCH,    /* action: S3DP_TOUCH_*, id, x, y              */
	S3DP_EV_KEY,      /* action: 1 down / 0 up, sym (SDLKey), mod, unicode */
	S3DP_EV_MOUSE,    /* physical mouse: action 1 down/0 up/2 move, button, x, y */
	S3DP_EV_WHEEL,    /* physical mouse wheel: y = notches (+up)     */
	S3DP_EV_FOCUS,    /* action: 1 gained / 0 lost                    */
	S3DP_EV_QUIT,
	S3DP_EV_RESIZE    /* the render buffer changed size (rotation): x = width, y = height */
};
enum { S3DP_TOUCH_DOWN = 0, S3DP_TOUCH_MOVE = 1, S3DP_TOUCH_UP = 2, S3DP_TOUCH_CANCEL = 3 };

typedef struct s3dp_event {
	int type;
	int action;
	int id;
	float x, y;          /* render-buffer pixel coordinates, origin top-left */
	int sym, mod, unicode;
	int button;
	unsigned int time_ms;
} s3dp_event;

/* Returns 1 and fills *ev if an event is pending.  While the app is in the
 * background this blocks (the game is effectively paused). */
int s3dp_poll_event(s3dp_event *ev);

void s3dp_show_keyboard(int show);
/* 1, once, after the user put the on-screen keyboard away with its Done
 * key (the game did not ask for that) */
int s3dp_keyboard_dismissed(void);
void s3dp_open_url(const char *url);
/* Height of the 3D render buffer in pixels (0 = native resolution), or -1
 * when the platform has no such setting.  A new value is used from the next
 * start of the game. */
int s3dp_get_render_height(void);
void s3dp_set_render_height(int height);
void s3dp_vibrate(int ms);
/* whether s3dp_vibrate does anything (the player's setting; on by default) */
void s3dp_set_vibration(int on);
/* ---- what happened last time ----
 * A phone does not say why an app stopped.  The backend keeps a short
 * journal of the run (where the game was, how much memory it used, whether
 * it was on screen) and, when the game dies by a signal, writes down where:
 * the next start can then show the player a report to pass on.
 *   s3dp_crash_note   a line worth having in such a report (the last few
 *                     dozen are kept); any thread
 *   s3dp_crash_state  where the game is now, in one line (replaces the last)
 *   s3dp_crash_last_report
 *                     what the run before this one left behind when it
 *                     ended in a way it should not have, or NULL
 *   s3dp_crash_dismiss the player has seen it
 *   s3dp_share_text   hands a text to the system's "share" sheet (to send
 *                     it with any app); 0 when that is not possible */
void s3dp_crash_note(const char *line);
void s3dp_crash_state(const char *state);
const char *s3dp_crash_last_report(void);
void s3dp_crash_dismiss(void);
int s3dp_share_text(const char *title, const char *text);
/* Called (on the game's thread) when the app goes to the background: it may
 * be closed there without another word, so this is the time to save. */
void s3dp_set_pause_hook(void (*hook)(void));
const char *s3dp_platform_name(void);
/* milliseconds since startup, monotonic */
unsigned int s3dp_ticks(void);

/* ---- frame pacing / power ----
 * The game asks for a frame rate (0 = as fast as the display refreshes).
 * The backend paces the swaps to it in whole display refreshes, ends a wait
 * early when input arrives and, on Android 11+, asks the display for a
 * matching refresh rate, so a 90/120 Hz panel can drop to 60 Hz or lower
 * while the game is idle. */
void s3dp_set_target_fps(int fps);
/* display refresh rate in Hz (0 when unknown) */
float s3dp_get_display_refresh(void);
/* s3dp_ticks() of the latest touch, key or mouse input */
unsigned int s3dp_last_input_ms(void);
/* 0 = no limit, otherwise the most frames per second the device should run
 * at right now (Battery Saver, heat, Android Game Mode "battery"); the
 * backend applies it on its own, this is for display */
int s3dp_power_fps_cap(void);
/* keep the screen from turning off (on when the game starts) */
void s3dp_keep_screen_on(int on);

/* ---- screen orientation ----
 * 0 = follow the device (auto-rotate setting), 1 = landscape, 2 = portrait.
 * Applied at once and kept for the next starts.  A rotation arrives as
 * S3DP_EV_RESIZE with the new render buffer size. */
enum { S3DP_ORIENT_AUTO = 0, S3DP_ORIENT_LANDSCAPE = 1, S3DP_ORIENT_PORTRAIT = 2 };
void s3dp_set_orientation(int orientation);
int s3dp_get_orientation(void);

/* The display cutout (camera hole): how far in from each edge of the
 * picture, in render buffer pixels, the safe area starts.  All zero on
 * screens without one.  Changes with the orientation. */
void s3dp_get_safe_insets(int *left, int *top, int *right, int *bottom);

/* The radii of the screen's rounded corners in render buffer pixels:
 * top-left, top-right, bottom-right, bottom-left (as the picture is turned
 * now).  -1 where the system does not say (before Android 12): the game
 * then assumes a typical phone corner. */
void s3dp_get_corner_radii(int radii[4]);

/* ------------------------------------------------------------------ */
/* Playing with other phones nearby                                     */
/*                                                                      */
/* The game itself talks TCP (its normal network play): over Wi-Fi the  */
/* phones reach each other directly, over Bluetooth a bridge carries    */
/* the connection (the host's server and the joining game both see a    */
/* TCP connection on 127.0.0.1).  Wi-Fi Direct makes a small Wi-Fi      */
/* network of the phones, the host owning it.  All of these functions   */
/* are for the game thread and never block.                             */

/* What a kind of connection needs the user to allow (Android's runtime
 * permissions).  1: allowed, 0: not (yet).  ask: show the system's
 * request when not allowed - the answer arrives later, ask again. */
#define S3DP_NET_BLUETOOTH 1      /* paired phones, hosting, joining */
#define S3DP_NET_BT_SEARCH 2      /* finding phones that are not paired */
#define S3DP_NET_WIFI_DIRECT 3
int s3dp_net_permission(int kind, int ask);
/* the app's page in the system settings (permissions refused for good) */
void s3dp_net_open_app_settings(void);
/* while hosting: let the Wi-Fi hand over the broadcasts that find games */
void s3dp_net_multicast_lock(int on);

/* Bluetooth: -1 none, 0 switched off, 1 on */
int s3dp_bt_state(void);
void s3dp_bt_request_enable(void);              /* the system's "turn on?" */
void s3dp_bt_request_discoverable(int seconds); /* the system's "make visible?" */
void s3dp_bt_open_settings(void);               /* Android's Bluetooth screen (pairing) */
typedef struct
{
	char name[64];
	char address[18];
	int paired;
} s3dp_bt_device;
/* paired phones and those a search found; returns how many */
int s3dp_bt_devices(s3dp_bt_device *out, int max);
/* start (1) / stop (0) a search; returns 1 while one runs */
int s3dp_bt_search(int on);
/* Host: passes each Bluetooth connection on to the game server at
 * 127.0.0.1:port.  0 when Bluetooth cannot listen. */
int s3dp_bt_host_start(int port);
void s3dp_bt_host_stop(void);
int s3dp_bt_host_count(void);                   /* connected phones */
/* Join: connects to a host; once connected (state 1) the game connects to
 * 127.0.0.1:*port.  States: 0 connecting, 1 connected, 2 closed, -1 failed */
int s3dp_bt_join_start(const char *address);
int s3dp_bt_join_state(int *port);
void s3dp_bt_join_stop(void);

/* "Bluetooth + Wi-Fi Direct": a connection that starts over Bluetooth and
 * moves onto Wi-Fi - the same network, or the host's Wi-Fi Direct group,
 * whose name and passphrase come over Bluetooth - with Bluetooth standing
 * by.  on: a game hosted from now on (s3dp_bt_host_start) serves phones
 * that come this way as well as plain ones, and this phone's joins
 * (s3dp_bt_join_start) are made this way. */
void s3dp_bt_boost(int on);
/* How this phone's Bluetooth connection goes (hosting: the best of them);
 * also does what such a connection needs done now and then - call it every
 * frame while hosting or joined.
 * 0 none, 1 over Bluetooth, 2 over Bluetooth with a way over Wi-Fi being
 * tried, 3 over Wi-Fi with Bluetooth standing by, 4 over Wi-Fi alone */
int s3dp_bt_link(void);

/* Wi-Fi Direct: -1 not available, 0 switched off (Wi-Fi off), 1 ready */
int s3dp_p2p_state(void);
int s3dp_p2p_host_start(void);                  /* a group with this phone as owner */
/* how hosting goes: 0 not hosting, 1 the group is there (phones can join),
 * 2 being made, -1 it could not be made (and is tried again), -2 this phone
 * has no Wi-Fi Direct, -3 busy (tried again) */
int s3dp_p2p_host_state(void);
void s3dp_p2p_stop(void);                       /* leave the group, stop searching */
int s3dp_p2p_search(int on);
typedef struct
{
	char name[64];
	char address[18];
	int status;    /* WifiP2pDevice: 0 connected, 1 invited, 2 failed, 3 available, 4 unavailable */
} s3dp_p2p_peer;
int s3dp_p2p_peers(s3dp_p2p_peer *out, int max);
int s3dp_p2p_connect(const char *address);
/* 1 once in a group: the owner's address (where the host's game is) and
 * whether this phone owns it; 0 not in a group */
int s3dp_p2p_group(char owner_ip[48], int *is_owner);

/* ------------------------------------------------------------------ */
/* Implemented by the SDL driver, used by the game's touch layer        */
/* ------------------------------------------------------------------ */

/* The touch handler gets every touch event first.  It translates them into
 * on-screen-control actions, camera gestures or emulated mouse events. */
typedef void (*s3d_touch_handler_fn)(int action, int id, float x, float y, unsigned int time_ms);
void s3d_set_touch_handler(s3d_touch_handler_fn fn);

/* Emulated input, coordinates in render-buffer pixels. button: 1 left,
 * 2 middle, 3 right, 4/5 wheel. */
void s3d_emulate_mouse_button(int button, int down, int x, int y);
void s3d_emulate_mouse_motion(int x, int y);
void s3d_emulate_key(int sym, int down, int unicode);
/* Press a key for a few frames (for one-shot game actions). */
void s3d_tap_key(int sym, int mod);
/* 1 when the last pointer input was a touch (the mouse pointer is then only
 * an emulation and should not trigger hover effects), 0 for a real mouse */
int s3d_pointer_is_touch(void);
/* Called once per frame by the driver to release tapped keys. */
void s3d_update_tapped_keys(void);
/* Optional callback run once per presented frame (after the swap). */
typedef void (*s3d_frame_hook_fn)(void);
void s3d_set_frame_hook(s3d_frame_hook_fn fn);

#ifdef __cplusplus
}
#endif

#endif
