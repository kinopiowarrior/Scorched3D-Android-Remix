/*
 * Scorched3D mobile port - what android_net.c needs from android_backend.c.
 *
 * Copyright (c) 2026, released under the GPL v2 or later like Scorched3D.
 */
#ifndef S3D_ANDROID_NET_H
#define S3D_ANDROID_NET_H

#include <android/native_activity.h>

ANativeActivity *s3dp_android_activity(void);

/* called by the backend when the activity goes away (closes connections) */
void s3dp_net_shutdown(void);

/* the on-screen keyboard through the helper classes: 0 when they are not
 * there (then NativeActivity's own showSoftInput is all there is) */
int s3dp_android_text_input(int show);
/* what was typed, one UTF-16 unit at a time (-1 backspace, -2 enter, -3 the
 * keyboard was put away with its Done key);
 * 0 when nothing is waiting (game thread) */
int s3dp_android_text_pop(int *unit);

#endif
