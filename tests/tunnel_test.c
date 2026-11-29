/*
 * Scorched3D mobile port - test of platform/android/s3d_tunnel.c: two
 * tunnels in one process, the "phones" of a joined game, with something
 * in the middle of both of their carriers that can break either.
 *
 *   cc -O1 -g -pthread -fsanitize=address,undefined -o /tmp/tunnel_test \
 *      tests/tunnel_test.c platform/android/s3d_tunnel.c -Iplatform/android
 *   S3D_TEST_TUNNEL_RETRY=200 /tmp/tunnel_test
 *
 * Each case sends a stream of numbers that can be checked byte by byte in
 * both directions while the case does to the carriers what it is about:
 *   1 bluetooth   no Wi-Fi at all
 *   2 upgrade     the Wi-Fi way comes up while data flows
 *   3 chaos       the Wi-Fi way is cut again and again, at random moments
 *   4 silence     the Wi-Fi way stops carrying anything without closing
 *   5 wifi alone  Bluetooth goes while Wi-Fi is up; then Wi-Fi goes too
 *   6 goodbye     one game closes its connection: the other sees the end,
 *                 after every byte
 * It says "ALL OK" at the end, or what went wrong.
 */
#include "s3d_tunnel.h"

#include <errno.h>
#include <poll.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <arpa/inet.h>
#include <netinet/in.h>
#include <sys/socket.h>

static int failures;
#define FAIL(...) do { failures++; printf("  FAILED: "); printf(__VA_ARGS__); printf("\n"); } while (0)

static unsigned int now_ms(void)
{
	struct timespec ts;
	clock_gettime(CLOCK_MONOTONIC, &ts);
	return (unsigned int) ((uint64_t) ts.tv_sec * 1000u + (uint64_t) ts.tv_nsec / 1000000u);
}

static void sleep_ms(int ms)
{
	struct timespec ts = { ms / 1000, (long) (ms % 1000) * 1000000L };
	nanosleep(&ts, NULL);
}

static int verbose;
static void tunnel_log(const char *text) { if (verbose) printf("    %s\n", text); }

/* ---- something in the middle of a carrier -------------------------- */

typedef struct
{
	int a, b;                 /* the two sides */
	volatile int mode;        /* 0 passes, 1 holds everything back, 2 cut */
	volatile int done;
} middle;

static void *middle_thread(void *arg)
{
	middle *m = (middle *) arg;
	char buf[8192];
	while (m->mode != 2) {
		struct pollfd p[2];
		int k;
		if (m->mode == 1) { sleep_ms(20); continue; }
		p[0].fd = m->a; p[0].events = POLLIN; p[0].revents = 0;
		p[1].fd = m->b; p[1].events = POLLIN; p[1].revents = 0;
		if (poll(p, 2, 20) <= 0) continue;
		for (k = 0; k < 2; k++) {
			if (p[k].revents & (POLLIN | POLLHUP | POLLERR)) {
				ssize_t n = recv(p[k].fd, buf, sizeof(buf), 0), off = 0;
				if (n <= 0) { m->mode = 2; break; }
				while (off < n) {
					ssize_t w = send(k ? m->a : m->b, buf + off, (size_t) (n - off), MSG_NOSIGNAL);
					if (w <= 0) { m->mode = 2; break; }
					off += w;
				}
			}
		}
	}
	close(m->a);
	close(m->b);
	m->done = 1;
	return NULL;
}

static void middle_start(middle *m, int a, int b)
{
	pthread_t t;
	m->a = a; m->b = b; m->mode = 0; m->done = 0;
	pthread_create(&t, NULL, middle_thread, m);
	pthread_detach(t);
}

/* the Wi-Fi way: a port the joining tunnel connects to, passed on to the
 * hosting tunnel's own door */
#define MAX_WIFI 256
static middle wifi[MAX_WIFI];
static volatile int nwifi, wifi_mode, wifi_door, wifi_refuse;

static void *wifi_accept_thread(void *arg)
{
	int lfd = (int) (intptr_t) arg;
	for (;;) {
		struct sockaddr_in a;
		int fd = accept(lfd, NULL, NULL), out;
		if (fd < 0) break;
		if (wifi_refuse || nwifi >= MAX_WIFI) { close(fd); continue; }
		out = socket(AF_INET, SOCK_STREAM, 0);
		memset(&a, 0, sizeof(a));
		a.sin_family = AF_INET;
		a.sin_port = htons((unsigned short) wifi_door);
		a.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
		if (connect(out, (struct sockaddr *) &a, sizeof(a)) != 0) { close(fd); close(out); continue; }
		middle_start(&wifi[nwifi], fd, out);
		wifi[nwifi].mode = wifi_mode;
		nwifi++;
	}
	return NULL;
}

static void wifi_set(int mode)
{
	int k;
	wifi_mode = mode == 2 ? 0 : mode; /* (cut: those there now; new ones pass) */
	for (k = 0; k < nwifi; k++) if (wifi[k].mode != 2) wifi[k].mode = mode;
}

/* ---- the two games -------------------------------------------------- */

typedef struct
{
	int fd;
	uint32_t seed;
	size_t total;
	volatile size_t done;
	volatile int bad, eof, stop;
} stream;

static uint32_t next_rand(uint32_t *s)
{
	uint32_t x = *s;
	x ^= x << 13; x ^= x >> 17; x ^= x << 5;
	return *s = x;
}

static void *writer_thread(void *arg)
{
	stream *s = (stream *) arg;
	uint32_t seed = s->seed, pace = s->seed ^ 0x5bd1e995u;
	unsigned char buf[4096];
	while (s->done < s->total && !s->stop) {
		size_t n = 1 + next_rand(&pace) % sizeof(buf), k, off = 0;
		if (n > s->total - s->done) n = s->total - s->done;
		for (k = 0; k < n; k++) buf[k] = (unsigned char) (next_rand(&seed) >> 11);
		while (off < n && !s->stop) {
			ssize_t w = send(s->fd, buf + off, n - off, MSG_NOSIGNAL);
			if (w <= 0) { s->bad = 1; return NULL; }
			off += (size_t) w;
		}
		s->done += n;
		if (next_rand(&pace) % 16 == 0) sleep_ms(1);
	}
	return NULL;
}

static void *reader_thread(void *arg)
{
	stream *s = (stream *) arg;
	uint32_t seed = s->seed;
	unsigned char buf[4096];
	for (;;) {
		ssize_t n = recv(s->fd, buf, sizeof(buf), 0), k;
		if (n < 0 && errno == EINTR) continue;
		if (n <= 0) { s->eof = 1; return NULL; }
		for (k = 0; k < n; k++) {
			if (buf[k] != (unsigned char) (next_rand(&seed) >> 11) && !s->bad) {
				s->bad = 1;
				printf("  byte %zu is wrong\n", s->done + (size_t) k);
			}
		}
		s->done += (size_t) n;
	}
}

typedef struct
{
	int join, host;            /* the tunnels' numbers */
	int app_join, app_host;    /* the games' ends */
	middle bt;
	stream w[2], r[2];         /* 0: join -> host, 1: host -> join */
} pair;

static void pair_start(pair *p, size_t bytes, uint32_t seed)
{
	int local_j[2], local_h[2], bt_j[2], bt_h[2];
	s3d_tunnel_config c;
	pthread_t t;
	int k;
	memset(p, 0, sizeof(*p));
	socketpair(AF_UNIX, SOCK_STREAM, 0, local_j);
	socketpair(AF_UNIX, SOCK_STREAM, 0, local_h);
	socketpair(AF_UNIX, SOCK_STREAM, 0, bt_j);
	socketpair(AF_UNIX, SOCK_STREAM, 0, bt_h);
	middle_start(&p->bt, bt_j[1], bt_h[0]);
	memset(&c, 0, sizeof(c));
	c.log = tunnel_log;
	c.host = 1; c.local_fd = local_h[0]; c.bt_fd = bt_h[1];
	p->host = s3d_tunnel_start(&c);
	c.host = 0; c.local_fd = local_j[0]; c.bt_fd = bt_j[0]; c.token = 0x1234567800000000ull + seed;
	p->join = s3d_tunnel_start(&c);
	p->app_join = local_j[1];
	p->app_host = local_h[1];
	p->w[0].fd = p->app_join; p->r[0].fd = p->app_host;
	p->w[1].fd = p->app_host; p->r[1].fd = p->app_join;
	for (k = 0; k < 2; k++) {
		p->w[k].seed = p->r[k].seed = seed * 2654435761u + (uint32_t) k + 1;
		p->w[k].total = p->r[k].total = bytes;
		pthread_create(&t, NULL, reader_thread, &p->r[k]); pthread_detach(t);
		pthread_create(&t, NULL, writer_thread, &p->w[k]); pthread_detach(t);
	}
}

static int pair_arrived(pair *p)
{
	return p->r[0].done >= p->r[0].total && p->r[1].done >= p->r[1].total;
}

/* waits until everything has arrived (or so long); says what is wrong */
static void pair_finish(pair *p, int seconds, const char *what)
{
	unsigned int start = now_ms();
	int k;
	while (!pair_arrived(p) && (int) (now_ms() - start) < seconds * 1000) sleep_ms(20);
	for (k = 0; k < 2; k++) {
		if (p->r[k].done != p->r[k].total) FAIL("%s: %zu of %zu bytes arrived (%s)", what, p->r[k].done, p->r[k].total,
			k ? "host to join" : "join to host");
		if (p->r[k].bad || p->w[k].bad) FAIL("%s: the bytes are not the ones sent (%s)", what, k ? "host to join" : "join to host");
	}
}

static int wait_state(int id, int want, int ms)
{
	unsigned int start = now_ms();
	while ((int) (now_ms() - start) < ms) {
		if (s3d_tunnel_state(id) == want) return 1;
		sleep_ms(10);
	}
	return 0;
}

static void pair_end(pair *p)
{
	unsigned int start = now_ms();
	p->w[0].stop = p->w[1].stop = 1;
	s3d_tunnel_close(p->join);
	s3d_tunnel_close(p->host);
	while ((s3d_tunnel_state(p->join) || s3d_tunnel_state(p->host) || !p->r[0].eof || !p->r[1].eof) &&
		(int) (now_ms() - start) < 5000) sleep_ms(10);
	if (!p->r[0].eof || !p->r[1].eof) FAIL("the games' connections were not closed with the tunnels");
	p->bt.mode = 2;
	wifi_set(2);
	sleep_ms(100);
	close(p->app_join);
	close(p->app_host);
}

int main(int argc, char **argv)
{
	(void) argv;
	struct sockaddr_in a;
	socklen_t alen = sizeof(a);
	char candidates[64];
	pthread_t t;
	pair p;
	int lfd, port, k;
	unsigned int start;
	uint32_t chaos = 12345;
	verbose = argc > 1;
	setvbuf(stdout, NULL, _IOLBF, 0);

	wifi_door = s3d_tunnel_listen();
	lfd = socket(AF_INET, SOCK_STREAM, 0);
	memset(&a, 0, sizeof(a));
	a.sin_family = AF_INET;
	a.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
	if (!wifi_door || bind(lfd, (struct sockaddr *) &a, sizeof(a)) != 0 || listen(lfd, 8) != 0 ||
		getsockname(lfd, (struct sockaddr *) &a, &alen) != 0) { printf("cannot listen\n"); return 2; }
	port = ntohs(a.sin_port);
	pthread_create(&t, NULL, wifi_accept_thread, (void *) (intptr_t) lfd);
	pthread_detach(t);
	/* (the first address is one nobody listens at: the tunnel has to go on to the next) */
	snprintf(candidates, sizeof(candidates), "127.0.0.1:1 127.0.0.1:%d", port);

	printf("1 bluetooth\n");
	pair_start(&p, 3000000, 1);
	pair_finish(&p, 60, "over Bluetooth alone");
	if (s3d_tunnel_state(p.join) != 1 || s3d_tunnel_state(p.host) != 1) FAIL("not on Bluetooth: %d %d",
		s3d_tunnel_state(p.join), s3d_tunnel_state(p.host));
	pair_end(&p);

	printf("2 upgrade\n");
	pair_start(&p, 6000000, 2);
	sleep_ms(150);
	s3d_tunnel_set_info("hello from the host");
	s3d_tunnel_set_candidates(p.join, candidates);
	if (!wait_state(p.join, 3, 5000) || !wait_state(p.host, 3, 5000)) FAIL("the Wi-Fi way did not come up: %d %d",
		s3d_tunnel_state(p.join), s3d_tunnel_state(p.host));
	else printf("  on Wi-Fi after %zu of %zu bytes\n", p.r[0].done, p.r[0].total);
	pair_finish(&p, 60, "moving to Wi-Fi");
	{
		char info[128] = "";
		if (s3d_tunnel_get_info(p.join, info, sizeof(info)) < 1 || strcmp(info, "hello from the host"))
			FAIL("what the host says did not arrive: '%s'", info);
	}
	pair_end(&p);

	printf("3 chaos\n");
	pair_start(&p, 300000000, 3);
	s3d_tunnel_set_candidates(p.join, candidates);
	start = now_ms();
	k = 0;
	while (!pair_arrived(&p) && (int) (now_ms() - start) < 120000) {
		sleep_ms(20 + (int) (next_rand(&chaos) % 250));
		switch (next_rand(&chaos) % 4) {
		case 0: wifi_set(2); break;                       /* cut in the middle */
		case 1: s3d_tunnel_test_drop(p.join); break;      /* closed by the joining phone */
		case 2: s3d_tunnel_test_drop(p.host); break;      /* ... by the host */
		case 3: wifi_refuse = !wifi_refuse; break;        /* the host cannot be reached / can again */
		}
		k++;
	}
	wifi_refuse = 0;
	printf("  %d cuts in %.1f s\n", k, (now_ms() - start) / 1000.0);
	pair_finish(&p, 30, "with the Wi-Fi way cut again and again");
	if (!wait_state(p.join, 3, 5000)) FAIL("the Wi-Fi way did not come back in the end: %d", s3d_tunnel_state(p.join));
	pair_end(&p);

	printf("4 silence\n");
	pair_start(&p, 1500000, 4);
	s3d_tunnel_set_candidates(p.join, candidates);
	if (!wait_state(p.join, 3, 5000)) FAIL("the Wi-Fi way did not come up");
	wifi_set(1);
	start = now_ms();
	if (!wait_state(p.join, 1, 9000) && !wait_state(p.join, 2, 100)) FAIL("a silent Wi-Fi way was not given up: %d", s3d_tunnel_state(p.join));
	else printf("  back on Bluetooth %.1f s after the Wi-Fi way went quiet\n", (now_ms() - start) / 1000.0);
	pair_finish(&p, 60, "after the Wi-Fi way went quiet");
	wifi_set(2);
	if (!wait_state(p.join, 3, 9000) || !wait_state(p.host, 3, 3000)) FAIL("the Wi-Fi way did not come back: %d %d",
		s3d_tunnel_state(p.join), s3d_tunnel_state(p.host));
	pair_end(&p);

	printf("5 wifi alone\n");
	pair_start(&p, 30000000, 5);
	s3d_tunnel_set_candidates(p.join, candidates);
	if (!wait_state(p.join, 3, 5000)) FAIL("the Wi-Fi way did not come up");
	p.bt.mode = 2;
	if (!wait_state(p.join, 4, 3000) || !wait_state(p.host, 4, 3000)) FAIL("not on Wi-Fi alone after Bluetooth went: %d %d",
		s3d_tunnel_state(p.join), s3d_tunnel_state(p.host));
	pair_finish(&p, 60, "over Wi-Fi alone");
	wifi_refuse = 1;
	wifi_set(2);
	if (!wait_state(p.join, 0, 3000) || !wait_state(p.host, 0, 3000)) FAIL("the tunnels live on with no way left: %d %d",
		s3d_tunnel_state(p.join), s3d_tunnel_state(p.host));
	start = now_ms();
	while ((!p.r[0].eof || !p.r[1].eof) && (int) (now_ms() - start) < 3000) sleep_ms(10);
	if (!p.r[0].eof || !p.r[1].eof) FAIL("the games were not told that the connection is gone");
	wifi_refuse = 0;
	close(p.app_join);
	close(p.app_host);

	printf("6 goodbye\n");
	pair_start(&p, 2000000, 6);
	s3d_tunnel_set_candidates(p.join, candidates);
	while (p.w[0].done < p.w[0].total || p.w[1].done < p.w[1].total) sleep_ms(5);
	/* the joining game has written everything and closes at once */
	shutdown(p.app_join, SHUT_WR);
	pair_finish(&p, 30, "before a goodbye");
	start = now_ms();
	while (!p.r[0].eof && (int) (now_ms() - start) < 4000) sleep_ms(10);
	if (!p.r[0].eof) FAIL("the host's game did not see the other game's connection close");
	if (p.r[0].done != p.r[0].total) FAIL("the end came before the last bytes: %zu of %zu", p.r[0].done, p.r[0].total);
	pair_end(&p);

	s3d_tunnel_listen_stop();
	sleep_ms(200);
	printf(failures ? "%d FAILURES\n" : "ALL OK\n", failures);
	return failures ? 1 : 0;
}
