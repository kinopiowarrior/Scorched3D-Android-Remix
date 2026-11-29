/*
 * SDL 1.2 video driver for the Scorched3D mobile port.
 *
 * Only OpenGL mode is supported.  The GL context is a GLES2 EGL context
 * created by the platform backend, with gl4es translating the desktop GL 1.x
 * calls Scorched3D makes.  Input comes from the backend's event queue: keys
 * and physical mice map 1:1 to SDL events, touches are handed to the game's
 * touch layer (see client/touch/TouchControls.cpp) which turns them into
 * on-screen controls, gestures or emulated mouse clicks.
 *
 * This file is linked into libSDL (it needs SDL's private headers).
 * Licensed under the LGPL 2.1 like SDL 1.2.
 */
#include "SDL_config.h"
#include "SDL_video.h"
#include "SDL_mouse.h"
#include "SDL_sysvideo.h"
#include "SDL_pixels_c.h"
#include "SDL_events_c.h"
#include "s3d_platform.h"
#include <gl4esinit.h>

/* SDL_sysvideo.h undefines _THIS; drivers define their own */
#undef _THIS
#define _THIS SDL_VideoDevice *this

#define S3DVID_DRIVER_NAME "s3d"

struct SDL_PrivateVideoData {
	int w, h;
	int gl_created;
};

static s3d_touch_handler_fn touch_handler = 0;
static int pointer_is_touch = 0; /* last pointer input came from a touch screen */

int s3d_pointer_is_touch(void) { return pointer_is_touch; }
static s3d_frame_hook_fn frame_hook = 0;

void s3d_set_frame_hook(s3d_frame_hook_fn fn)
{
	frame_hook = fn;
}

/* SDL_WM_SetCaption calls into the (disabled) audio subsystem */
void SDL_Audio_SetCaption(const char *caption) {}

/* ---- tapped keys: pressed now, released a few frames later ---- */
#define MAX_TAPS 16
static struct { int sym; int mod; int frames; } taps[MAX_TAPS];

static void press_sym(int sym, int down, int unicode)
{
	SDL_keysym ks;
	SDL_memset(&ks, 0, sizeof(ks));
	ks.sym = (SDLKey) sym;
	ks.unicode = (Uint16) unicode;
	SDL_PrivateKeyboard(down ? SDL_PRESSED : SDL_RELEASED, &ks);
}

void s3d_emulate_key(int sym, int down, int unicode)
{
	press_sym(sym, down, unicode);
}

void s3d_tap_key(int sym, int mod)
{
	int i;
	for (i = 0; i < MAX_TAPS; i++) {
		if (taps[i].frames == 0) {
			if (mod & KMOD_LSHIFT) press_sym(SDLK_LSHIFT, 1, 0);
			if (mod & KMOD_LCTRL) press_sym(SDLK_LCTRL, 1, 0);
			if (mod & KMOD_LALT) press_sym(SDLK_LALT, 1, 0);
			press_sym(sym, 1, 0);
			taps[i].sym = sym;
			taps[i].mod = mod;
			taps[i].frames = 3;
			return;
		}
	}
}

void s3d_update_tapped_keys(void)
{
	int i;
	for (i = 0; i < MAX_TAPS; i++) {
		if (taps[i].frames > 0 && --taps[i].frames == 0) {
			press_sym(taps[i].sym, 0, 0);
			if (taps[i].mod & KMOD_LALT) press_sym(SDLK_LALT, 0, 0);
			if (taps[i].mod & KMOD_LCTRL) press_sym(SDLK_LCTRL, 0, 0);
			if (taps[i].mod & KMOD_LSHIFT) press_sym(SDLK_LSHIFT, 0, 0);
		}
	}
}

void s3d_set_touch_handler(s3d_touch_handler_fn fn)
{
	touch_handler = fn;
}

static Sint16 clamp_coord(int v)
{
	if (v < 1) v = 1; /* SDL treats (0,0) as "current position" */
	if (v > 32000) v = 32000;
	return (Sint16) v;
}

void s3d_emulate_mouse_motion(int x, int y)
{
	SDL_PrivateMouseMotion(0, 0, clamp_coord(x), clamp_coord(y));
}

void s3d_emulate_mouse_button(int button, int down, int x, int y)
{
	s3d_emulate_mouse_motion(x, y);
	SDL_PrivateMouseButton(down ? SDL_PRESSED : SDL_RELEASED, (Uint8) button,
		clamp_coord(x), clamp_coord(y));
}

/* Fallback when the game has not installed a touch handler (early boot):
 * the first finger behaves like the left mouse button. */
static int primary_touch = -1;
static void default_touch(const s3dp_event *ev)
{
	int x = (int) ev->x, y = (int) ev->y;
	switch (ev->action) {
	case S3DP_TOUCH_DOWN:
		if (primary_touch < 0) {
			primary_touch = ev->id;
			s3d_emulate_mouse_button(SDL_BUTTON_LEFT, 1, x, y);
		}
		break;
	case S3DP_TOUCH_MOVE:
		if (ev->id == primary_touch) s3d_emulate_mouse_motion(x, y);
		break;
	default:
		if (ev->id == primary_touch) {
			s3d_emulate_mouse_button(SDL_BUTTON_LEFT, 0, x, y);
			primary_touch = -1;
		}
		break;
	}
}

/* ---- driver ---- */

static int S3D_VideoInit(_THIS, SDL_PixelFormat *vformat)
{
	int w, h;
	s3dp_get_window_size(&w, &h);
	vformat->BitsPerPixel = 32;
	vformat->BytesPerPixel = 4;
	this->info.current_w = w;
	this->info.current_h = h;
	this->info.hw_available = 1;
	this->hidden->w = w;
	this->hidden->h = h;
	return 0;
}

static SDL_Rect **S3D_ListModes(_THIS, SDL_PixelFormat *format, Uint32 flags)
{
	static SDL_Rect mode;
	static SDL_Rect *modes[2];
	mode.x = mode.y = 0;
	mode.w = (Uint16) this->hidden->w;
	mode.h = (Uint16) this->hidden->h;
	modes[0] = &mode;
	modes[1] = NULL;
	return modes;
}

static SDL_Surface *S3D_SetVideoMode(_THIS, SDL_Surface *current,
	int width, int height, int bpp, Uint32 flags)
{
	int w, h;
	if (!(flags & SDL_OPENGL)) {
		SDL_SetError("The s3d video driver only supports OpenGL");
		return NULL;
	}
	if (!this->hidden->gl_created) {
		if (s3dp_gl_create(this->gl_config.depth_size,
				this->gl_config.multisamplebuffers ? this->gl_config.multisamplesamples : 0) != 0) {
			SDL_SetError("Could not create the EGL/GLES2 context");
			return NULL;
		}
		this->hidden->gl_created = 1;
	}
	s3dp_get_window_size(&w, &h);
	if (!SDL_ReallocFormat(current, 32, 0x000000FF, 0x0000FF00, 0x00FF0000, 0xFF000000)) {
		return NULL;
	}
	current->flags = SDL_OPENGL | SDL_FULLSCREEN | SDL_HWSURFACE;
	current->w = w;
	current->h = h;
	current->pitch = (Uint16) (w * 4);
	current->pixels = NULL;
	this->hidden->w = w;
	this->hidden->h = h;
	return current;
}

static int S3D_SetColors(_THIS, int firstcolor, int ncolors, SDL_Color *colors) { return 1; }
static void S3D_UpdateRects(_THIS, int numrects, SDL_Rect *rects) {}
static int S3D_AllocHWSurface(_THIS, SDL_Surface *surface) { return -1; }
static void S3D_FreeHWSurface(_THIS, SDL_Surface *surface) {}
static int S3D_LockHWSurface(_THIS, SDL_Surface *surface) { return 0; }
static void S3D_UnlockHWSurface(_THIS, SDL_Surface *surface) {}

static void S3D_VideoQuit(_THIS)
{
	if (this->hidden->gl_created) {
		s3dp_gl_destroy();
		this->hidden->gl_created = 0;
	}
}

static int S3D_GL_LoadLibrary(_THIS, const char *path)
{
	this->gl_config.driver_loaded = 1;
	return 0;
}

static void *S3D_GL_GetProcAddress(_THIS, const char *proc)
{
	return gl4es_GetProcAddress(proc);
}

static int S3D_GL_GetAttribute(_THIS, SDL_GLattr attrib, int *value)
{
	switch (attrib) {
	case SDL_GL_RED_SIZE: case SDL_GL_GREEN_SIZE: case SDL_GL_BLUE_SIZE: *value = 8; break;
	case SDL_GL_ALPHA_SIZE: *value = 8; break;
	case SDL_GL_DOUBLEBUFFER: *value = 1; break;
	case SDL_GL_BUFFER_SIZE: *value = 32; break;
	case SDL_GL_DEPTH_SIZE: *value = this->gl_config.depth_size ? this->gl_config.depth_size : 24; break;
	case SDL_GL_STENCIL_SIZE: *value = 8; break;
	case SDL_GL_ACCELERATED_VISUAL: *value = 1; break;
	case SDL_GL_MULTISAMPLEBUFFERS: *value = s3dp_gl_samples() > 0 ? 1 : 0; break;
	case SDL_GL_MULTISAMPLESAMPLES: *value = s3dp_gl_samples(); break;
	default: *value = 0; break;
	}
	return 0;
}

static int S3D_GL_MakeCurrent(_THIS) { return 0; }

static void S3D_GL_SwapBuffers(_THIS)
{
	s3dp_gl_swap();
	s3d_update_tapped_keys();
	if (frame_hook) frame_hook();
}

static int S3D_SetGammaRamp(_THIS, Uint16 *ramp) { return -1; }
static int S3D_GetGammaRamp(_THIS, Uint16 *ramp) { return -1; }
/* A "window manager" cursor that is never drawn: this keeps SDL from
 * drawing its software cursor into the (non-existent) framebuffer. */
struct WMcursor { int unused; };
static WMcursor *S3D_CreateWMCursor(_THIS, Uint8 *data, Uint8 *mask, int w, int h, int hx, int hy)
{
	return (WMcursor *) SDL_malloc(sizeof(WMcursor));
}
static void S3D_FreeWMCursor(_THIS, WMcursor *cursor) { SDL_free(cursor); }
static int S3D_ShowWMCursor(_THIS, WMcursor *cursor) { return 1; }
static void S3D_WarpWMCursor(_THIS, Uint16 x, Uint16 y) { SDL_PrivateMouseMotion(0, 0, x, y); }
static void S3D_InitOSKeymap(_THIS) {}

static void S3D_PumpEvents(_THIS)
{
	s3dp_event ev;
	while (s3dp_poll_event(&ev)) {
		switch (ev.type) {
		case S3DP_EV_TOUCH:
			pointer_is_touch = 1;
			if (touch_handler) touch_handler(ev.action, ev.id, ev.x, ev.y, ev.time_ms);
			else default_touch(&ev);
			break;
		case S3DP_EV_KEY:
			press_sym(ev.sym, ev.action, ev.unicode);
			break;
		case S3DP_EV_MOUSE:
			pointer_is_touch = 0;
			if (ev.action == 2) s3d_emulate_mouse_motion((int) ev.x, (int) ev.y);
			else s3d_emulate_mouse_button(ev.button, ev.action, (int) ev.x, (int) ev.y);
			break;
		case S3DP_EV_WHEEL: {
			int b = ev.y > 0 ? SDL_BUTTON_WHEELUP : SDL_BUTTON_WHEELDOWN;
			SDL_PrivateMouseButton(SDL_PRESSED, (Uint8) b, 0, 0);
			SDL_PrivateMouseButton(SDL_RELEASED, (Uint8) b, 0, 0);
			break;
		}
		case S3DP_EV_FOCUS:
			SDL_PrivateAppActive((Uint8) ev.action, SDL_APPACTIVE | SDL_APPINPUTFOCUS | SDL_APPMOUSEFOCUS);
			break;
		case S3DP_EV_QUIT:
			SDL_PrivateQuit();
			break;
		case S3DP_EV_RESIZE:
			/* rotation: the new render buffer size (the GL context stays) */
			if (this->screen) {
				this->screen->w = (int) ev.x;
				this->screen->h = (int) ev.y;
			}
			SDL_PrivateResize((int) ev.x, (int) ev.y);
			break;
		}
	}
}

static int S3D_Available(void) { return 1; }

static void S3D_DeleteDevice(SDL_VideoDevice *device)
{
	SDL_free(device->hidden);
	SDL_free(device);
}

static SDL_VideoDevice *S3D_CreateDevice(int devindex)
{
	SDL_VideoDevice *device = (SDL_VideoDevice *) SDL_malloc(sizeof(SDL_VideoDevice));
	if (!device) { SDL_OutOfMemory(); return 0; }
	SDL_memset(device, 0, sizeof(*device));
	device->hidden = (struct SDL_PrivateVideoData *) SDL_malloc(sizeof(*device->hidden));
	if (!device->hidden) { SDL_free(device); SDL_OutOfMemory(); return 0; }
	SDL_memset(device->hidden, 0, sizeof(*device->hidden));

	device->VideoInit = S3D_VideoInit;
	device->ListModes = S3D_ListModes;
	device->SetVideoMode = S3D_SetVideoMode;
	device->SetColors = S3D_SetColors;
	device->UpdateRects = S3D_UpdateRects;
	device->VideoQuit = S3D_VideoQuit;
	device->AllocHWSurface = S3D_AllocHWSurface;
	device->LockHWSurface = S3D_LockHWSurface;
	device->UnlockHWSurface = S3D_UnlockHWSurface;
	device->FreeHWSurface = S3D_FreeHWSurface;
	device->SetGammaRamp = S3D_SetGammaRamp;
	device->GetGammaRamp = S3D_GetGammaRamp;
	device->GL_LoadLibrary = S3D_GL_LoadLibrary;
	device->GL_GetProcAddress = S3D_GL_GetProcAddress;
	device->GL_GetAttribute = S3D_GL_GetAttribute;
	device->GL_MakeCurrent = S3D_GL_MakeCurrent;
	device->GL_SwapBuffers = S3D_GL_SwapBuffers;
	device->CreateWMCursor = S3D_CreateWMCursor;
	device->FreeWMCursor = S3D_FreeWMCursor;
	device->ShowWMCursor = S3D_ShowWMCursor;
	device->WarpWMCursor = S3D_WarpWMCursor;
	device->InitOSKeymap = S3D_InitOSKeymap;
	device->PumpEvents = S3D_PumpEvents;
	device->free = S3D_DeleteDevice;
	return device;
}

VideoBootStrap S3D_bootstrap = {
	S3DVID_DRIVER_NAME, "Scorched3D mobile (EGL/gl4es)",
	S3D_Available, S3D_CreateDevice
};
