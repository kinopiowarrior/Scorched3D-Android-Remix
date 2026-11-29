/*
 * Scorched3D mobile port - a game connection carried by Bluetooth and,
 * when there is one, by a TCP connection over Wi-Fi as well
 * (see s3d_tunnel.h).
 *
 * Copyright (c) 2026, released under the GPL v2 or later like Scorched3D.
 *
 * How it works.  Each end numbers the bytes the game gives it and keeps
 * them until the other end has said (in every frame it sends) how far it
 * has got.  Frames go out on one carrier at a time - Wi-Fi when it is up
 * and has been heard from lately, Bluetooth otherwise.  Whenever the
 * carrier changes, sending starts again at the first byte that is not
 * known to have arrived.  A carrier is a stream: what is put into it
 * arrives in order or not at all.  So the frames that reach the other end
 * over any one carrier never leave a gap behind what it already has - they
 * only repeat - and it takes of each frame just the bytes that are new.
 *
 *   frame:  type (1)  0 (1)  payload length (2)  first byte's number (8)
 *           the sender has received up to (8)    payload
 */
#include "s3d_tunnel.h"

#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <pthread.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <arpa/inet.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <sys/socket.h>
#include <sys/types.h>

enum { F_HELLO = 1, F_DATA, F_PING, F_INFO, F_BYE };
enum { BT = 0, WIFI = 1 };

#define HEADER 20
#define MAX_PAYLOAD 8192
#define IN_SIZE (HEADER + MAX_PAYLOAD)
#define QUEUE_HIGH (48 * 1024)         /* a carrier's waiting frames: no more are made beyond this */
#define KEEP_HIGH (1024 * 1024)        /* bytes kept for sending again: the game is not read beyond this */
#define DELIVER_HIGH (1024 * 1024)     /* bytes waiting for the game: carriers are not read beyond this */
#define PING_MS 1000
#define SILENT_MS 4000                 /* a Wi-Fi carrier not heard from for so long has failed */
#define CONNECT_MS 3000                /* one attempt to reach the host over Wi-Fi */
#define HELLO_MS 5000                  /* the host's answer on a new Wi-Fi carrier */
#define MAX_TUNNELS 16

typedef struct
{
	int fd;                    /* -1: none */
	int hello_in, hello_out;
	unsigned char in[IN_SIZE];
	int in_len;
	unsigned char *out;
	size_t out_len, out_cap;
	unsigned int last_heard, last_ping, since;
} carrier;

typedef struct s3d_tunnel
{
	int id, host;
	uint64_t token;
	void (*log)(const char *text);
	void (*ended)(int id, int host);
	pthread_t thread;
	int wake[2];

	int local_fd, local_done, local_failed;   /* done: the game says no more; failed: nor takes any */
	carrier c[2];
	int active;                /* the carrier the game's bytes go out on: BT, WIFI, -1 */

	/* the game's bytes on their way out: those from number keep_base on */
	unsigned char *keep;
	size_t keep_len, keep_cap;
	uint64_t keep_base, sent;
	/* ... and in */
	uint64_t next;             /* the number of the next byte wanted */
	unsigned char *deliver;
	size_t deliver_len, deliver_cap;
	int ack_due, bye_seen, bye_out;
	uint64_t bye_at;           /* where the other end's bytes end */

	/* reaching the host over Wi-Fi (joining phone) */
	char candidates[256];
	int cand_version, cand_seen, cand_index;
	int connect_fd;
	unsigned int connect_since, next_try;
	int tried;                 /* at least one attempt has been made or is on */

	/* what the joining phones are told (hosting phone) / were told */
	int info_sent;
	char info_in[512];
	int info_in_version;

	/* asked for by other threads (tun_lock) */
	int stop, drop_wifi;
	int handed_fd;             /* a Wi-Fi carrier that came in for this tunnel, -1: none */
	int state;
} s3d_tunnel;

static pthread_mutex_t tun_lock = PTHREAD_MUTEX_INITIALIZER;
static s3d_tunnel *tunnels[MAX_TUNNELS];
static int next_id = 1;
static char host_info[512];
static int host_info_version;
static int listen_fd = -1, listen_port;
static int test_retry_ms = -1, test_drop_ms = -1;

static unsigned int now_ms(void)
{
	struct timespec ts;
	clock_gettime(CLOCK_MONOTONIC, &ts);
	return (unsigned int) ((uint64_t) ts.tv_sec * 1000u + (uint64_t) ts.tv_nsec / 1000000u);
}

static void say(s3d_tunnel *t, const char *fmt, ...)
{
	char text[320];
	va_list ap;
	int n;
	if (!t->log) return;
	n = snprintf(text, sizeof(text), "net: tunnel %d (%s): ", t->id, t->host ? "host" : "join");
	va_start(ap, fmt);
	vsnprintf(text + n, sizeof(text) - (size_t) n, fmt, ap);
	va_end(ap);
	t->log(text);
}

static void nonblocking(int fd)
{
	int flags = fcntl(fd, F_GETFL, 0);
	if (flags >= 0) fcntl(fd, F_SETFL, flags | O_NONBLOCK);
}

static void put64(unsigned char *p, uint64_t v)
{
	int i;
	for (i = 7; i >= 0; i--) { p[i] = (unsigned char) (v & 0xff); v >>= 8; }
}

static uint64_t get64(const unsigned char *p)
{
	uint64_t v = 0;
	int i;
	for (i = 0; i < 8; i++) v = (v << 8) | p[i];
	return v;
}

static void wake(s3d_tunnel *t)
{
	char b = 1;
	if (write(t->wake[1], &b, 1) < 0) { /* (the pipe is full: it will wake anyway) */ }
}

/* ---- carriers ---------------------------------------------------- */

static void carrier_init(carrier *c)
{
	memset(c, 0, sizeof(*c));
	c->fd = -1;
}

static void carrier_close(carrier *c)
{
	if (c->fd >= 0) close(c->fd);
	free(c->out);
	carrier_init(c);
}

/* a frame into a carrier's queue */
static int frame(s3d_tunnel *t, carrier *c, int type, uint64_t seq, const unsigned char *payload, size_t len)
{
	unsigned char *p;
	if (c->fd < 0) return 0;
	if (c->out_len + HEADER + len > c->out_cap) {
		size_t cap = c->out_cap ? c->out_cap * 2 : 4096;
		while (cap < c->out_len + HEADER + len) cap *= 2;
		p = (unsigned char *) realloc(c->out, cap);
		if (!p) return 0;
		c->out = p;
		c->out_cap = cap;
	}
	p = c->out + c->out_len;
	p[0] = (unsigned char) type;
	p[1] = 0;
	p[2] = (unsigned char) (len >> 8);
	p[3] = (unsigned char) (len & 0xff);
	put64(p + 4, seq);
	put64(p + 12, t->next);
	if (len) memcpy(p + HEADER, payload, len);
	c->out_len += HEADER + len;
	return 1;
}

static void hello(s3d_tunnel *t, carrier *c)
{
	unsigned char payload[9];
	put64(payload, t->token);
	payload[8] = (unsigned char) (t->host ? 1 : 0);
	frame(t, c, F_HELLO, 0, payload, sizeof(payload));
	c->hello_out = 1;
}

/* ---- the game's bytes -------------------------------------------- */

static int usable(s3d_tunnel *t, int k)
{
	return t->c[k].fd >= 0 && t->c[k].hello_in && t->c[k].hello_out;
}

/* which carrier the game's bytes go out on from now */
static void choose(s3d_tunnel *t)
{
	int want = usable(t, WIFI) ? WIFI : (usable(t, BT) ? BT : -1);
	if (want == t->active) return;
	t->active = want;
	/* from the first byte that is not known to have arrived */
	t->sent = t->keep_base;
	if (want >= 0) say(t, "the game now goes over %s%s", want == WIFI ? "Wi-Fi" : "Bluetooth",
		want == WIFI ? (t->c[BT].fd >= 0 ? " (Bluetooth standing by)" : " alone") : "");
}

/* the other end has everything before `ack` */
static void acked(s3d_tunnel *t, uint64_t ack)
{
	size_t n;
	if (ack <= t->keep_base || ack > t->keep_base + t->keep_len) return;
	n = (size_t) (ack - t->keep_base);
	memmove(t->keep, t->keep + n, t->keep_len - n);
	t->keep_len -= n;
	t->keep_base = ack;
	if (t->sent < ack) t->sent = ack;
}

/* frames with the game's bytes into the active carrier's queue */
static void fill(s3d_tunnel *t)
{
	carrier *c;
	if (t->active < 0) return;
	c = &t->c[t->active];
	while (c->out_len < QUEUE_HIGH && t->sent < t->keep_base + t->keep_len) {
		size_t off = (size_t) (t->sent - t->keep_base), n = t->keep_len - off;
		if (n > MAX_PAYLOAD) n = MAX_PAYLOAD;
		if (!frame(t, c, F_DATA, t->sent, t->keep + off, n)) break;
		t->sent += n;
		t->ack_due = 0;
	}
}

static int grow(unsigned char **buf, size_t *cap, size_t need)
{
	unsigned char *p;
	size_t n = *cap ? *cap : 16384;
	if (need <= *cap) return 1;
	while (n < need) n *= 2;
	p = (unsigned char *) realloc(*buf, n);
	if (!p) return 0;
	*buf = p;
	*cap = n;
	return 1;
}

/* one frame that came in on carrier k; 0: the carrier talks nonsense */
static int incoming(s3d_tunnel *t, int k, int type, uint64_t seq, uint64_t ack, const unsigned char *payload, size_t len)
{
	carrier *c = &t->c[k];
	c->last_heard = now_ms();
	switch (type) {
	case F_HELLO:
		if (len < 9) return 0;
		if (t->host) {
			/* (the joining phone names the connection; a Wi-Fi carrier was
			 * matched by that name before it was handed over) */
			if (k == BT && !c->hello_in) t->token = get64(payload);
		} else if (k == WIFI && get64(payload) != t->token) return 0;
		if (!c->hello_in) {
			c->hello_in = 1;
			if (!c->hello_out) hello(t, c);
		}
		return 1;
	case F_DATA:
		acked(t, ack);
		if (seq <= t->next && seq + len > t->next) {
			size_t skip = (size_t) (t->next - seq), n = len - skip;
			if (!t->local_failed) {
				/* (a game that has gone takes no more) */
				if (!grow(&t->deliver, &t->deliver_cap, t->deliver_len + n)) return 0;
				memcpy(t->deliver + t->deliver_len, payload + skip, n);
				t->deliver_len += n;
			}
			t->next += n;
		}
		/* (whatever it was - new, a repeat, or ahead of us, which a stream
		 * cannot do: the other end hears how far we are) */
		t->ack_due = 1;
		return 1;
	case F_PING:
		acked(t, ack);
		return 1;
	case F_INFO:
		acked(t, ack);
		if (!t->host) {
			size_t n = len < sizeof(t->info_in) - 1 ? len : sizeof(t->info_in) - 1;
			pthread_mutex_lock(&tun_lock);
			memcpy(t->info_in, payload, n);
			t->info_in[n] = '\0';
			t->info_in_version++;
			pthread_mutex_unlock(&tun_lock);
			say(t, "the host says where it can be reached over Wi-Fi");
		}
		return 1;
	case F_BYE:
		/* (the other game has closed its connection: over for us once
		 * every byte before that has arrived - it may still be on its way
		 * over the other carrier) */
		acked(t, ack);
		t->bye_seen = 1;
		t->bye_at = seq;
		return 1;
	}
	return 0;
}

/* reads what a carrier has; 0: it has failed */
static int carrier_read(s3d_tunnel *t, int k)
{
	carrier *c = &t->c[k];
	for (;;) {
		ssize_t n;
		if (t->deliver_len > DELIVER_HIGH) return 1;
		n = recv(c->fd, c->in + c->in_len, sizeof(c->in) - (size_t) c->in_len, 0);
		if (n < 0 && errno == EINTR) continue;
		if (n < 0 && (errno == EAGAIN || errno == EWOULDBLOCK)) return 1;
		if (n <= 0) return 0;
		c->in_len += (int) n;
		for (;;) {
			size_t len;
			if (c->in_len < HEADER) break;
			len = ((size_t) c->in[2] << 8) | c->in[3];
			if (len > MAX_PAYLOAD) return 0;
			if ((size_t) c->in_len < HEADER + len) break;
			if (!incoming(t, k, c->in[0], get64(c->in + 4), get64(c->in + 12), c->in + HEADER, len)) return 0;
			memmove(c->in, c->in + HEADER + len, (size_t) c->in_len - HEADER - len);
			c->in_len -= (int) (HEADER + len);
		}
	}
}

/* writes what waits for a carrier; 0: it has failed */
static int carrier_write(carrier *c)
{
	while (c->out_len) {
		ssize_t n = send(c->fd, c->out, c->out_len, MSG_NOSIGNAL);
		if (n < 0 && errno == EINTR) continue;
		if (n < 0 && (errno == EAGAIN || errno == EWOULDBLOCK)) return 1;
		if (n <= 0) return 0;
		memmove(c->out, c->out + n, c->out_len - (size_t) n);
		c->out_len -= (size_t) n;
	}
	return 1;
}

static void lose(s3d_tunnel *t, int k, const char *why)
{
	if (t->c[k].fd < 0) return;
	say(t, "%s %s", k == WIFI ? "the Wi-Fi way" : "Bluetooth", why);
	carrier_close(&t->c[k]);
	if (k == WIFI) {
		t->next_try = now_ms() + (unsigned int) (test_retry_ms >= 0 ? test_retry_ms : 10000);
		t->cand_index = 0;
	}
	choose(t);
}

/* ---- reaching the host over Wi-Fi (joining phone) ------------------ */

static void take_wifi(s3d_tunnel *t, int fd, int said_hello)
{
	int one = 1;
	if (t->c[WIFI].fd >= 0) lose(t, WIFI, "is replaced by a new one");
	nonblocking(fd);
	setsockopt(fd, IPPROTO_TCP, TCP_NODELAY, &one, sizeof(one));
	t->c[WIFI].fd = fd;
	t->c[WIFI].hello_in = said_hello;
	t->c[WIFI].last_heard = t->c[WIFI].last_ping = t->c[WIFI].since = now_ms();
	hello(t, &t->c[WIFI]);
	choose(t);
}

/* the next address of the list, as a socket that is connecting; -1: the
 * list is through */
static int connect_next(s3d_tunnel *t)
{
	char list[256], *item, *save = NULL;
	int index = 0;
	pthread_mutex_lock(&tun_lock);
	snprintf(list, sizeof(list), "%s", t->candidates);
	pthread_mutex_unlock(&tun_lock);
	for (item = strtok_r(list, " ", &save); item; item = strtok_r(NULL, " ", &save), index++) {
		struct sockaddr_in a;
		char *colon = strrchr(item, ':');
		int fd;
		if (index < t->cand_index || !colon) continue;
		t->cand_index = index + 1;
		*colon = '\0';
		memset(&a, 0, sizeof(a));
		a.sin_family = AF_INET;
		a.sin_port = htons((unsigned short) atoi(colon + 1));
		if (!a.sin_port || inet_pton(AF_INET, item, &a.sin_addr) != 1) continue;
		fd = socket(AF_INET, SOCK_STREAM, 0);
		if (fd < 0) continue;
		nonblocking(fd);
		if (connect(fd, (struct sockaddr *) &a, sizeof(a)) != 0 && errno != EINPROGRESS) {
			close(fd);
			continue;
		}
		say(t, "trying the host at %s:%s", item, colon + 1);
		t->connect_since = now_ms();
		t->tried = 1;
		return fd;
	}
	return -1;
}

static void wifi_attempts(s3d_tunnel *t, unsigned int now)
{
	int version;
	if (t->host) return;
	pthread_mutex_lock(&tun_lock);
	version = t->cand_version;
	pthread_mutex_unlock(&tun_lock);
	if (version != t->cand_seen) {
		/* a new list: from its start, now */
		t->cand_seen = version;
		t->cand_index = 0;
		t->next_try = now;
		if (t->connect_fd >= 0) { close(t->connect_fd); t->connect_fd = -1; }
	}
	if (t->c[WIFI].fd >= 0 || !version) return;
	if (t->connect_fd >= 0 && (int) (now - t->connect_since) > CONNECT_MS) {
		close(t->connect_fd);
		t->connect_fd = -1;
	}
	if (t->connect_fd < 0 && (int) (now - t->next_try) >= 0) {
		t->connect_fd = connect_next(t);
		if (t->connect_fd < 0) {
			/* through the list without luck: again in a while */
			t->cand_index = 0;
			t->next_try = now + (unsigned int) (test_retry_ms >= 0 ? test_retry_ms : 10000);
		}
	}
}

/* ---- a tunnel's thread ------------------------------------------- */

static int compute_state(s3d_tunnel *t)
{
	if (t->active == WIFI) return t->c[BT].fd >= 0 ? 3 : 4;
	if (t->connect_fd >= 0 || t->c[WIFI].fd >= 0) return 2;
	return 1;
}

static void *tunnel_thread(void *arg)
{
	s3d_tunnel *t = (s3d_tunnel *) arg;
	unsigned int bye_since = 0;
	int k;
	say(t, "started over Bluetooth");
	hello(t, &t->c[BT]);
	for (;;) {
		struct pollfd p[5];
		int n = 0, i_local = -1, i_c[2] = { -1, -1 }, i_conn = -1, handed, stop, drop, version, timeout = 250;
		unsigned int now = now_ms();

		/* what other threads want */
		pthread_mutex_lock(&tun_lock);
		stop = t->stop;
		drop = t->drop_wifi;
		t->drop_wifi = 0;
		handed = t->handed_fd;
		t->handed_fd = -1;
		version = host_info_version;
		pthread_mutex_unlock(&tun_lock);
		if (stop) break;
		if (handed >= 0) take_wifi(t, handed, 1);
		if (drop) lose(t, WIFI, "is taken away (a test)");
		if (test_drop_ms >= 0 && t->active == WIFI && (int) (now - t->c[WIFI].since) > test_drop_ms)
			lose(t, WIFI, "is taken away (a test)");

		/* a Wi-Fi carrier that says nothing has failed; so has one whose
		 * host never answered */
		if (t->c[WIFI].fd >= 0 && (int) (now - t->c[WIFI].last_heard) >
			(t->c[WIFI].hello_in ? SILENT_MS : HELLO_MS)) lose(t, WIFI, "has gone quiet");
		wifi_attempts(t, now);

		/* what there is to say */
		if (t->host && t->c[BT].fd >= 0 && t->c[BT].hello_in && version != t->info_sent) {
			char text[512];
			pthread_mutex_lock(&tun_lock);
			snprintf(text, sizeof(text), "%s", host_info);
			pthread_mutex_unlock(&tun_lock);
			t->info_sent = version;
			if (text[0]) frame(t, &t->c[BT], F_INFO, 0, (const unsigned char *) text, strlen(text));
		}
		choose(t);
		fill(t);
		for (k = 0; k < 2; k++) {
			carrier *c = &t->c[k];
			if (c->fd < 0 || !c->hello_out) continue;
			if ((t->ack_due && k == t->active) || (int) (now - c->last_ping) >= PING_MS) {
				frame(t, c, F_PING, 0, NULL, 0);
				c->last_ping = now;
				if (k == t->active) t->ack_due = 0;
			}
		}
		/* The end.  The game here has closed its connection: said to the
		 * other end once everything is on its way, with the number of the
		 * last byte, and over when the other end says the same back (it has
		 * everything then).  The other game has closed its: our game gets
		 * what is left and is closed. */
		{
			int peer_done = t->bye_seen && t->next >= t->bye_at;
			if (peer_done) t->local_done = 1;
			if (!t->bye_out && t->local_done &&
				(peer_done || t->active < 0 || t->sent == t->keep_base + t->keep_len)) {
				for (k = 0; k < 2; k++) frame(t, &t->c[k], F_BYE, t->keep_base + t->keep_len, NULL, 0);
				t->bye_out = 1;
				bye_since = now;
			}
			if (t->bye_out && ((peer_done && !t->c[BT].out_len && !t->c[WIFI].out_len && !t->deliver_len) ||
				(int) (now - bye_since) > 3000)) break;
		}
		/* no carrier left */
		if (t->c[BT].fd < 0 && t->c[WIFI].fd < 0) { say(t, "no way to the other phone is left"); break; }

		pthread_mutex_lock(&tun_lock);
		t->state = compute_state(t);
		pthread_mutex_unlock(&tun_lock);

		p[n].fd = t->wake[0]; p[n].events = POLLIN; n++;
		if (t->local_fd >= 0) {
			p[n].fd = t->local_fd;
			p[n].events = (short) ((!t->local_done && t->keep_len < KEEP_HIGH ? POLLIN : 0) | (t->deliver_len ? POLLOUT : 0));
			i_local = n++;
		}
		for (k = 0; k < 2; k++) {
			if (t->c[k].fd < 0) continue;
			p[n].fd = t->c[k].fd;
			p[n].events = (short) ((t->deliver_len <= DELIVER_HIGH ? POLLIN : 0) | (t->c[k].out_len ? POLLOUT : 0));
			i_c[k] = n++;
		}
		if (t->connect_fd >= 0) {
			p[n].fd = t->connect_fd; p[n].events = POLLOUT;
			i_conn = n++;
		}
		for (k = 0; k < n; k++) p[k].revents = 0;
		if (poll(p, (nfds_t) n, timeout) < 0 && errno != EINTR) break;

		if (p[0].revents & POLLIN) {
			char buf[64];
			if (read(t->wake[0], buf, sizeof(buf)) < 0) { /* nothing */ }
		}
		if (i_conn >= 0 && (p[i_conn].revents & (POLLOUT | POLLERR | POLLHUP))) {
			int err = 0;
			socklen_t len = sizeof(err);
			int fd = t->connect_fd;
			t->connect_fd = -1;
			if (getsockopt(fd, SOL_SOCKET, SO_ERROR, &err, &len) == 0 && err == 0 && !(p[i_conn].revents & POLLERR)) {
				say(t, "reached the host over Wi-Fi");
				take_wifi(t, fd, 0);
			} else close(fd);
		}
		for (k = 0; k < 2; k++) {
			if (i_c[k] < 0 || t->c[k].fd < 0) continue;
			if ((p[i_c[k]].revents & (POLLIN | POLLHUP | POLLERR)) && !carrier_read(t, k)) { lose(t, k, "has gone"); continue; }
			if ((p[i_c[k]].revents & POLLOUT) && !carrier_write(&t->c[k])) lose(t, k, "has gone");
		}
		if (i_local >= 0) {
			if (p[i_local].revents & POLLOUT) {
				ssize_t w = send(t->local_fd, t->deliver, t->deliver_len, MSG_NOSIGNAL);
				if (w > 0) {
					memmove(t->deliver, t->deliver + w, t->deliver_len - (size_t) w);
					t->deliver_len -= (size_t) w;
				} else if (w < 0 && errno != EAGAIN && errno != EWOULDBLOCK && errno != EINTR) {
					t->local_done = t->local_failed = 1;
					t->deliver_len = 0;
				}
			}
			if (!t->local_done && (p[i_local].revents & (POLLIN | POLLHUP | POLLERR))) {
				if (grow(&t->keep, &t->keep_cap, t->keep_len + 16384)) {
					ssize_t r = recv(t->local_fd, t->keep + t->keep_len, 16384, 0);
					if (r > 0) t->keep_len += (size_t) r;
					else if (r == 0 || (errno != EAGAIN && errno != EWOULDBLOCK && errno != EINTR)) t->local_done = 1;
				}
			}
		}
		/* (what was read is sent on without waiting for the next round) */
		choose(t);
		fill(t);
		for (k = 0; k < 2; k++)
			if (t->c[k].fd >= 0 && t->c[k].out_len && !carrier_write(&t->c[k])) lose(t, k, "has gone");
		if (t->deliver_len && t->local_fd >= 0 && !t->local_failed) {
			ssize_t w = send(t->local_fd, t->deliver, t->deliver_len, MSG_NOSIGNAL);
			if (w > 0) {
				memmove(t->deliver, t->deliver + w, t->deliver_len - (size_t) w);
				t->deliver_len -= (size_t) w;
			}
		}
	}

	/* over */
	pthread_mutex_lock(&tun_lock);
	for (k = 0; k < MAX_TUNNELS; k++) if (tunnels[k] == t) tunnels[k] = NULL;
	if (t->handed_fd >= 0) close(t->handed_fd);
	pthread_mutex_unlock(&tun_lock);
	say(t, "closed");
	if (t->local_fd >= 0) close(t->local_fd);
	if (t->connect_fd >= 0) close(t->connect_fd);
	carrier_close(&t->c[BT]);
	carrier_close(&t->c[WIFI]);
	close(t->wake[0]);
	close(t->wake[1]);
	free(t->keep);
	free(t->deliver);
	if (t->ended) t->ended(t->id, t->host);
	free(t);
	return NULL;
}

/* ---- for the other threads ---------------------------------------- */

int s3d_tunnel_start(const s3d_tunnel_config *config)
{
	s3d_tunnel *t = (s3d_tunnel *) calloc(1, sizeof(s3d_tunnel));
	pthread_attr_t attr;
	int slot, ok = 0;
	const char *e;
	if ((e = getenv("S3D_TEST_TUNNEL_RETRY")) != NULL) test_retry_ms = atoi(e);
	if ((e = getenv("S3D_TEST_TUNNEL_DROP")) != NULL) test_drop_ms = atoi(e);
	if (t && pipe(t->wake) == 0) {
		nonblocking(t->wake[0]);
		nonblocking(t->wake[1]);
		t->host = config->host;
		t->token = config->token;
		t->log = config->log;
		t->ended = config->ended;
		t->local_fd = config->local_fd;
		carrier_init(&t->c[BT]);
		carrier_init(&t->c[WIFI]);
		t->c[BT].fd = config->bt_fd;
		t->c[BT].last_heard = t->c[BT].last_ping = now_ms();
		t->active = -1;
		t->connect_fd = t->handed_fd = -1;
		t->state = 1;
		nonblocking(t->local_fd);
		nonblocking(t->c[BT].fd);
		pthread_mutex_lock(&tun_lock);
		for (slot = 0; slot < MAX_TUNNELS && tunnels[slot]; slot++) {}
		if (slot < MAX_TUNNELS) {
			t->id = next_id++;
			tunnels[slot] = t;
			pthread_attr_init(&attr);
			pthread_attr_setdetachstate(&attr, PTHREAD_CREATE_DETACHED);
			ok = pthread_create(&t->thread, &attr, tunnel_thread, t) == 0;
			pthread_attr_destroy(&attr);
			if (!ok) tunnels[slot] = NULL;
		}
		pthread_mutex_unlock(&tun_lock);
		if (ok) return t->id;
		close(t->wake[0]);
		close(t->wake[1]);
	}
	close(config->local_fd);
	close(config->bt_fd);
	free(t);
	return 0;
}

static s3d_tunnel *find(int id)
{
	int k;
	for (k = 0; k < MAX_TUNNELS; k++) if (tunnels[k] && tunnels[k]->id == id) return tunnels[k];
	return NULL;
}

void s3d_tunnel_close(int id)
{
	s3d_tunnel *t;
	pthread_mutex_lock(&tun_lock);
	t = find(id);
	if (t) { t->stop = 1; wake(t); }
	pthread_mutex_unlock(&tun_lock);
}

void s3d_tunnel_close_all(int host)
{
	int k;
	pthread_mutex_lock(&tun_lock);
	for (k = 0; k < MAX_TUNNELS; k++)
		if (tunnels[k] && tunnels[k]->host == host) { tunnels[k]->stop = 1; wake(tunnels[k]); }
	pthread_mutex_unlock(&tun_lock);
}

int s3d_tunnel_count(int host)
{
	int k, n = 0;
	pthread_mutex_lock(&tun_lock);
	for (k = 0; k < MAX_TUNNELS; k++) if (tunnels[k] && tunnels[k]->host == host && !tunnels[k]->stop) n++;
	pthread_mutex_unlock(&tun_lock);
	return n;
}

int s3d_tunnel_state(int id)
{
	s3d_tunnel *t;
	int state = 0;
	pthread_mutex_lock(&tun_lock);
	t = find(id);
	if (t && !t->stop) state = t->state;
	pthread_mutex_unlock(&tun_lock);
	return state;
}

int s3d_tunnel_best(int host)
{
	int k, best = 0;
	pthread_mutex_lock(&tun_lock);
	for (k = 0; k < MAX_TUNNELS; k++) {
		s3d_tunnel *t = tunnels[k];
		/* (Wi-Fi with Bluetooth behind it is better than Wi-Fi alone) */
		static const int rank[5] = { 0, 1, 2, 4, 3 };
		if (!t || t->host != host || t->stop) continue;
		if (rank[t->state] > rank[best]) best = t->state;
	}
	pthread_mutex_unlock(&tun_lock);
	return best;
}

void s3d_tunnel_set_info(const char *text)
{
	int k;
	pthread_mutex_lock(&tun_lock);
	if (strcmp(host_info, text ? text : "")) {
		snprintf(host_info, sizeof(host_info), "%s", text ? text : "");
		host_info_version++;
		for (k = 0; k < MAX_TUNNELS; k++) if (tunnels[k] && tunnels[k]->host) wake(tunnels[k]);
	}
	pthread_mutex_unlock(&tun_lock);
}

int s3d_tunnel_get_info(int id, char *out, int size)
{
	s3d_tunnel *t;
	int version = 0;
	pthread_mutex_lock(&tun_lock);
	t = find(id);
	if (t) {
		version = t->info_in_version;
		if (out && size > 0) snprintf(out, (size_t) size, "%s", t->info_in);
	}
	pthread_mutex_unlock(&tun_lock);
	return version;
}

void s3d_tunnel_set_candidates(int id, const char *list)
{
	s3d_tunnel *t;
	pthread_mutex_lock(&tun_lock);
	t = find(id);
	if (t && strcmp(t->candidates, list ? list : "")) {
		snprintf(t->candidates, sizeof(t->candidates), "%s", list ? list : "");
		t->cand_version++;
		wake(t);
	}
	pthread_mutex_unlock(&tun_lock);
}

void s3d_tunnel_test_drop(int id)
{
	s3d_tunnel *t;
	pthread_mutex_lock(&tun_lock);
	t = find(id);
	if (t) { t->drop_wifi = 1; wake(t); }
	pthread_mutex_unlock(&tun_lock);
}

/* ---- the hosting phone's door for Wi-Fi carriers -------------------- */

static int read_all(int fd, unsigned char *buf, size_t n)
{
	while (n) {
		ssize_t r = recv(fd, buf, n, 0);
		if (r < 0 && errno == EINTR) continue;
		if (r <= 0) return 0;
		buf += r;
		n -= (size_t) r;
	}
	return 1;
}

static void *listen_thread(void *arg)
{
	int lfd = (int) (intptr_t) arg;
	for (;;) {
		unsigned char head[HEADER + 9];
		struct timeval tv;
		uint64_t token;
		int fd = accept(lfd, NULL, NULL), k, taken = 0;
		if (fd < 0) {
			if (errno == EINTR) continue;
			break;
		}
		/* its first words: which connection it belongs to */
		tv.tv_sec = 5;
		tv.tv_usec = 0;
		setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof(tv));
		if (read_all(fd, head, sizeof(head)) && head[0] == F_HELLO && head[2] == 0 && head[3] == 9) {
			token = get64(head + HEADER);
			tv.tv_sec = 0;
			setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof(tv));
			pthread_mutex_lock(&tun_lock);
			for (k = 0; k < MAX_TUNNELS && !taken; k++) {
				s3d_tunnel *t = tunnels[k];
				if (!t || !t->host || t->stop || !t->token || t->token != token) continue;
				if (t->handed_fd >= 0) close(t->handed_fd);
				t->handed_fd = fd;
				wake(t);
				taken = 1;
			}
			pthread_mutex_unlock(&tun_lock);
		}
		if (!taken) close(fd);
	}
	close(lfd);
	return NULL;
}

int s3d_tunnel_listen(void)
{
	struct sockaddr_in a;
	socklen_t alen = sizeof(a);
	pthread_attr_t attr;
	pthread_t thread;
	int fd, ok, one = 1;
	pthread_mutex_lock(&tun_lock);
	if (listen_fd >= 0) {
		ok = listen_port;
		pthread_mutex_unlock(&tun_lock);
		return ok;
	}
	pthread_mutex_unlock(&tun_lock);
	fd = socket(AF_INET, SOCK_STREAM, 0);
	if (fd < 0) return 0;
	setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &one, sizeof(one));
	memset(&a, 0, sizeof(a));
	a.sin_family = AF_INET;
	a.sin_addr.s_addr = htonl(INADDR_ANY);
	if (bind(fd, (struct sockaddr *) &a, sizeof(a)) != 0 || listen(fd, 8) != 0 ||
		getsockname(fd, (struct sockaddr *) &a, &alen) != 0) {
		close(fd);
		return 0;
	}
	pthread_attr_init(&attr);
	pthread_attr_setdetachstate(&attr, PTHREAD_CREATE_DETACHED);
	ok = pthread_create(&thread, &attr, listen_thread, (void *) (intptr_t) fd) == 0;
	pthread_attr_destroy(&attr);
	if (!ok) {
		close(fd);
		return 0;
	}
	pthread_mutex_lock(&tun_lock);
	listen_fd = fd;
	listen_port = ntohs(a.sin_port);
	ok = listen_port;
	pthread_mutex_unlock(&tun_lock);
	return ok;
}

void s3d_tunnel_listen_stop(void)
{
	pthread_mutex_lock(&tun_lock);
	if (listen_fd >= 0) shutdown(listen_fd, SHUT_RDWR); /* accept() returns: the thread ends and closes it */
	listen_fd = -1;
	listen_port = 0;
	host_info[0] = '\0';
	host_info_version++;
	pthread_mutex_unlock(&tun_lock);
}
