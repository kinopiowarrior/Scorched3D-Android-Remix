/* Counts the GLES draw calls gl4es makes (test tool): a stand-in for
 * libGLESv2 given to gl4es with LIBGL_GLES=<this library>; everything but
 * the calls counted here comes from the real library it is linked to. */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static unsigned long arrays, elements, vertices, small, binds, uniforms, programs, texsub, bufdata, total_by_bucket[8];
/* whole textures sent (glTexImage2D with data, glCompressedTexImage2D), their pixels, mipmaps asked for */
static unsigned long teximage, texpixels, mipmaps;
static void (*real_arrays)(unsigned, int, int);
static void (*real_elements)(unsigned, int, unsigned, const void *);
static void (*real_bind)(unsigned, unsigned);
static void (*real_use)(unsigned);
static void (*real_texsub)(unsigned, int, int, int, int, int, unsigned, unsigned, const void *);
static void (*real_bufdata)(unsigned, long, const void *, unsigned);
static void (*real_bufsub)(unsigned, long, long, const void *);
static void *real_lib(void)
{
	static void *lib;
	if (!lib) lib = dlopen("libGLESv2.so.2", RTLD_NOW | RTLD_GLOBAL);
	return lib;
}

static void report(void)
{
	const char *out = getenv("GLCOUNT_OUT");
	FILE *f = out ? fopen(out, "a") : stderr;
	if (!f) f = stderr;
	fprintf(f, "draws %lu (arrays %lu, elements %lu), vertices %lu, draws of <=6 vertices %lu, "
		"texture binds %lu, program changes %lu, texsubimage %lu, bufferdata/sub %lu, textures sent %lu (%lu pixels), mipmaps made %lu\n",
		arrays + elements, arrays, elements, vertices, small, binds, programs, texsub, bufdata, teximage, texpixels, mipmaps);
	fprintf(f, "by size: <=6: %lu, <=24: %lu, <=96: %lu, <=384: %lu, <=1536: %lu, more: %lu\n",
		total_by_bucket[0], total_by_bucket[1], total_by_bucket[2], total_by_bucket[3], total_by_bucket[4], total_by_bucket[5]);
	if (f != stderr) fclose(f);
}

#include <execinfo.h>
/* (stacks only after this many screenshots: GLCOUNT_STACKS_FROM_MARK) */
static int marks, from_mark = -1;
/* every 16th draw call: who made it (stacks in the format of the test
 * backend's profiler, GLCOUNT_STACKS=<file>) */
static void sample_stack(void)
{
	static unsigned long n;
	static FILE *f;
	static int tried;
	void *st[40];
	int got, i;
	if (from_mark < 0) {
		const char *from = getenv("GLCOUNT_STACKS_FROM_MARK");
		from_mark = from ? atoi(from) : 0;
	}
	if (marks < from_mark) return;
	if (++n % 16) return;
	if (!tried) {
		const char *path = getenv("GLCOUNT_STACKS");
		char line[512];
		FILE *maps;
		tried = 1;
		if (!path) return;
		f = fopen(path, "w");
		maps = fopen("/proc/self/maps", "r");
		while (f && maps && fgets(line, sizeof(line), maps)) if (strstr(line, " r-xp ")) fprintf(f, "M %s", line);
		if (maps) fclose(maps);
	}
	if (!f) return;
	got = backtrace(st, 40);
	fprintf(f, "S 0x1 0x1");
	for (i = 2; i < got; i++) fprintf(f, " %p", st[i]);
	fputc('\n', f);
}

#include <time.h>
/* GLCOUNT_SECONDS=1: a line for every second in which something was drawn
 * (the second of CLOCK_MONOTONIC, as the test backend's "[load]" lines
 * have it - tests/tools/load_report.py puts the two together) */
static void second(void)
{
	static int on = -1;
	static long last_sec;
	static unsigned long last[8];
	struct timespec t;
	if (on < 0) on = getenv("GLCOUNT_SECONDS") ? 1 : 0;
	if (!on) return;
	clock_gettime(CLOCK_MONOTONIC_COARSE, &t);
	if (t.tv_sec == last_sec) return;
	if (last_sec) {
		unsigned long now[8] = { arrays + elements, vertices, binds, programs, texsub, bufdata, teximage, texpixels };
		const char *out = getenv("GLCOUNT_OUT");
		FILE *fp = out ? fopen(out, "a") : stderr;
		if (fp) {
			fprintf(fp, "SEC %ld draws %lu vertices %lu binds %lu programs %lu texsub %lu bufdata %lu teximage %lu texpixels %lu\n",
				last_sec, now[0] - last[0], now[1] - last[1], now[2] - last[2], now[3] - last[3], now[4] - last[4],
				now[5] - last[5], now[6] - last[6], now[7] - last[7]);
			if (fp != stderr) fclose(fp);
		}
		memcpy(last, now, sizeof(last));
	}
	last_sec = t.tv_sec;
}

/* GLCOUNT_VSTACKS=<file>: who sends the corners - for every 2000 corners
 * of a draw call one line with its stack (so that the profile report's
 * "samples" are corners in thousands, times two) */
static void vertex_stack(int n)
{
	static FILE *f;
	static int tried;
	static long carry;
	void *st[40];
	int got, i;
	long lines;
	if (!tried) {
		const char *path = getenv("GLCOUNT_VSTACKS");
		char line[512];
		FILE *maps;
		tried = 1;
		if (!path) return;
		if (from_mark < 0) {
			const char *from = getenv("GLCOUNT_STACKS_FROM_MARK");
			from_mark = from ? atoi(from) : 0;
		}
		f = fopen(path, "w");
		maps = fopen("/proc/self/maps", "r");
		while (f && maps && fgets(line, sizeof(line), maps)) if (strstr(line, " r-xp ")) fprintf(f, "M %s", line);
		if (maps) fclose(maps);
	}
	if (!f || marks < from_mark) return;
	carry += n;
	lines = carry / 2000;
	carry -= lines * 2000;
	if (lines <= 0) return;
	got = backtrace(st, 40);
	while (lines-- > 0) {
		fprintf(f, "S 0x1 0x1");
		for (i = 2; i < got; i++) fprintf(f, " %p", st[i]);
		fputc('\n', f);
	}
}

static void count(int n)
{
	second();
	sample_stack();
	vertex_stack(n);
	static int registered;
	int b = n <= 6 ? 0 : n <= 24 ? 1 : n <= 96 ? 2 : n <= 384 ? 3 : n <= 1536 ? 4 : 5;
	if (!registered) { registered = 1; atexit(report); }
	total_by_bucket[b]++;
	vertices += (unsigned long) n;
	if (n <= 6) small++;
}

void glDrawArrays(unsigned mode, int first, int n)
{
	if (!real_arrays) real_arrays = dlsym(real_lib(), "glDrawArrays");
	arrays++; count(n);
	real_arrays(mode, first, n);
}

void glDrawElements(unsigned mode, int n, unsigned type, const void *indices)
{
	if (!real_elements) real_elements = dlsym(real_lib(), "glDrawElements");
	elements++; count(n);
	real_elements(mode, n, type, indices);
}

void glBindTexture(unsigned target, unsigned tex)
{
	if (!real_bind) real_bind = dlsym(real_lib(), "glBindTexture");
	binds++;
	real_bind(target, tex);
}

void glUseProgram(unsigned p)
{
	if (!real_use) real_use = dlsym(real_lib(), "glUseProgram");
	programs++;
	real_use(p);
}

/* GLCOUNT_TSTACKS=<file>: who sends whole textures - a line with the stack
 * for every glTexImage2D with data (only the first level of a texture with
 * GLCOUNT_TSTACKS_LEVEL0=1); GLCOUNT_SSTACKS=<file>: the same for every
 * glTexSubImage2D */
static void tex_stack(int kind, int level)
{
	static FILE *f[2];
	static int tried[2], level0;
	void *st[40];
	int got, i;
	if (!tried[kind]) {
		const char *path = getenv(kind ? "GLCOUNT_SSTACKS" : "GLCOUNT_TSTACKS");
		char line[512];
		FILE *maps;
		tried[kind] = 1;
		if (!path) return;
		level0 = getenv("GLCOUNT_TSTACKS_LEVEL0") ? 1 : 0;
		if (from_mark < 0) {
			const char *from = getenv("GLCOUNT_STACKS_FROM_MARK");
			from_mark = from ? atoi(from) : 0;
		}
		f[kind] = fopen(path, "w");
		maps = fopen("/proc/self/maps", "r");
		while (f[kind] && maps && fgets(line, sizeof(line), maps)) if (strstr(line, " r-xp ")) fprintf(f[kind], "M %s", line);
		if (maps) fclose(maps);
	}
	if (!f[kind] || marks < from_mark || (!kind && level0 && level > 0)) return;
	got = backtrace(st, 40);
	fprintf(f[kind], "S 0x1 0x1");
	for (i = 2; i < got; i++) fprintf(f[kind], " %p", st[i]);
	fputc('\n', f[kind]);
}

void glTexSubImage2D(unsigned t, int l, int x, int y, int w, int h, unsigned f, unsigned ty, const void *d)
{
	if (!real_texsub) real_texsub = dlsym(real_lib(), "glTexSubImage2D");
	texsub++;
	tex_stack(1, l);
	real_texsub(t, l, x, y, w, h, f, ty, d);
}

void glTexImage2D(unsigned t, int l, int inf, int w, int h, int b, unsigned f, unsigned ty, const void *d)
{
	static void (*real)(unsigned, int, int, int, int, int, unsigned, unsigned, const void *);
	if (!real) real = dlsym(real_lib(), "glTexImage2D");
	if (d) { teximage++; texpixels += (unsigned long) w * (unsigned long) h; tex_stack(0, l); }
	real(t, l, inf, w, h, b, f, ty, d);
}

void glCompressedTexImage2D(unsigned t, int l, unsigned inf, int w, int h, int b, int size, const void *d)
{
	static void (*real)(unsigned, int, unsigned, int, int, int, int, const void *);
	if (!real) real = dlsym(real_lib(), "glCompressedTexImage2D");
	if (d) { teximage++; texpixels += (unsigned long) w * (unsigned long) h; }
	real(t, l, inf, w, h, b, size, d);
}

void glGenerateMipmap(unsigned t)
{
	static void (*real)(unsigned);
	if (!real) real = dlsym(real_lib(), "glGenerateMipmap");
	mipmaps++;
	real(t);
}

void glBufferData(unsigned t, long size, const void *d, unsigned u)
{
	if (!real_bufdata) real_bufdata = dlsym(real_lib(), "glBufferData");
	bufdata++;
	real_bufdata(t, size, d, u);
}

void glBufferSubData(unsigned t, long off, long size, const void *d)
{
	if (!real_bufsub) real_bufsub = dlsym(real_lib(), "glBufferSubData");
	bufdata++;
	real_bufsub(t, off, size, d);
}

/* a screenshot of the test backend ("shot"): the counts since the last one */
void glReadPixels(int x, int y, int w, int h, unsigned f, unsigned t, void *d)
{
	static void (*real)(int, int, int, int, unsigned, unsigned, void *);
	static unsigned long last[8];
	unsigned long now[8] = { arrays + elements, vertices, small, binds, programs, texsub, bufdata, elements };
	const char *out = getenv("GLCOUNT_OUT");
	FILE *fp = out ? fopen(out, "a") : stderr;
	if (!real) real = dlsym(real_lib(), "glReadPixels");
	marks++;
	if (fp) {
		fprintf(fp, "MARK draws %lu (indexed %lu) vertices %lu small %lu binds %lu programs %lu texsub %lu bufdata %lu\n",
			now[0] - last[0], now[7] - last[7], now[1] - last[1], now[2] - last[2], now[3] - last[3],
			now[4] - last[4], now[5] - last[5], now[6] - last[6]);
		if (fp != stderr) fclose(fp);
	}
	memcpy(last, now, sizeof(last));
	real(x, y, w, h, f, t, d);
}
