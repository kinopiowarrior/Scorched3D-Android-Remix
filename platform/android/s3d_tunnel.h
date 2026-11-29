/*
 * Scorched3D mobile port - a game connection carried by Bluetooth and,
 * when there is one, by a TCP connection over Wi-Fi as well.
 *
 * Copyright (c) 2026, released under the GPL v2 or later like Scorched3D.
 *
 * "Bluetooth + Wi-Fi Direct" of Play with Friends.  The game's own TCP
 * connection (to 127.0.0.1, on both phones) ends in a tunnel on each
 * phone.  The two tunnels talk over carriers: the Bluetooth connection,
 * which is there from the start, and a TCP connection between the phones
 * that is made later, when the phones have found a way to each other over
 * Wi-Fi (the same network, or a Wi-Fi Direct group whose name and
 * passphrase the host has sent over Bluetooth).  The game's bytes go over
 * Wi-Fi while that carrier is healthy and over Bluetooth otherwise; what
 * was on its way over a carrier that failed is sent again over the other,
 * and nothing arrives twice or out of order.  The game notices nothing.
 *
 * Nothing in here knows about Android: carriers and the game's side are
 * stream sockets.  (tests/tunnel_test.c runs two tunnels against each
 * other and takes their carriers away while data flows.)
 */
#ifndef S3D_TUNNEL_H
#define S3D_TUNNEL_H

#ifdef __cplusplus
extern "C" {
#endif

typedef struct
{
	int host;                 /* 1: the hosting phone's end, 0: the joining phone's */
	int local_fd;             /* the game's connection (the tunnel closes it) */
	int bt_fd;                /* the Bluetooth carrier, a stream socket (the tunnel closes it) */
	unsigned long long token; /* joining phone: a random number that names this connection */
	void (*log)(const char *text);   /* may be NULL; called on the tunnel's thread */
	void (*ended)(int id, int host); /* may be NULL; called on the tunnel's thread as its last act */
} s3d_tunnel_config;

/* Starts a tunnel (its own thread).  Returns its number (> 0), 0 when it
 * could not be started - the two sockets are closed then as well. */
int s3d_tunnel_start(const s3d_tunnel_config *config);
/* Ends a tunnel: its sockets are closed, its thread ends. */
void s3d_tunnel_close(int id);
/* ... all those of the hosting (1) or the joining (0) side */
void s3d_tunnel_close_all(int host);
/* how many there are */
int s3d_tunnel_count(int host);

/* How a tunnel's connection goes:
 * 0 there is no such tunnel (any more)
 * 1 over Bluetooth
 * 2 over Bluetooth, a way over Wi-Fi is being tried
 * 3 over Wi-Fi, Bluetooth standing by
 * 4 over Wi-Fi alone (the Bluetooth connection has gone) */
int s3d_tunnel_state(int id);
/* the best of the hosting (1) or joining (0) side's tunnels, as above */
int s3d_tunnel_best(int host);

/* Hosting phone: where the Wi-Fi carriers come in.  Starts listening (once)
 * and returns the TCP port, 0 when that failed. */
int s3d_tunnel_listen(void);
void s3d_tunnel_listen_stop(void);
/* Hosting phone: what the joining phones are told (a short text: this
 * phone's addresses, the port above, a Wi-Fi Direct group's name and
 * passphrase).  Sent to every joining phone, again when it changes. */
void s3d_tunnel_set_info(const char *text);

/* Joining phone: the text the host last sent; returns a number that goes up
 * with every new text (0: none yet). */
int s3d_tunnel_get_info(int id, char *out, int size);
/* Joining phone: where the host may be reached over Wi-Fi, "address:port"
 * items with spaces between.  The tunnel tries them in turn, and again
 * every few seconds while it has no Wi-Fi carrier. */
void s3d_tunnel_set_candidates(int id, const char *list);

/* For the tests: take a tunnel's Wi-Fi carrier away (closed at once). */
void s3d_tunnel_test_drop(int id);

#ifdef __cplusplus
}
#endif

#endif
