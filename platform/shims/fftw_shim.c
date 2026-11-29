/* 2-D complex-to-real inverse DFT with FFTW semantics (unnormalised,
 * exponent sign +1, input n0 x (n1/2+1) row-major, output n0 x n1). */
#include "fftw3.h"
#include <math.h>
#include <stdlib.h>
#include <string.h>

struct s3d_fftwf_plan_s {
	int n0, n1;
	fftwf_complex *in;
	float *out;
	double *re, *im;   /* scratch, length max(n0, n1) */
	double *tre, *tim; /* intermediate n0 x (n1/2+1) */
};

static int is_pow2(int n) { return n > 0 && (n & (n - 1)) == 0; }

/* in-place inverse complex DFT (sign +1) of length n */
static void idft(double *re, double *im, int n, double *sr, double *si)
{
	int i, j, k, len;
	if (!is_pow2(n)) {
		for (k = 0; k < n; k++) {
			double ar = 0, ai = 0;
			for (j = 0; j < n; j++) {
				double a = 2.0 * M_PI * (double) j * (double) k / (double) n;
				double c = cos(a), s = sin(a);
				ar += re[j] * c - im[j] * s;
				ai += re[j] * s + im[j] * c;
			}
			sr[k] = ar; si[k] = ai;
		}
		memcpy(re, sr, sizeof(double) * n);
		memcpy(im, si, sizeof(double) * n);
		return;
	}
	for (i = 1, j = 0; i < n; i++) { /* bit reversal */
		int bit = n >> 1;
		for (; j & bit; bit >>= 1) j ^= bit;
		j ^= bit;
		if (i < j) {
			double t = re[i]; re[i] = re[j]; re[j] = t;
			t = im[i]; im[i] = im[j]; im[j] = t;
		}
	}
	for (len = 2; len <= n; len <<= 1) {
		double ang = 2.0 * M_PI / (double) len;
		double wr = cos(ang), wi = sin(ang);
		for (i = 0; i < n; i += len) {
			double cr = 1.0, ci = 0.0;
			for (k = 0; k < len / 2; k++) {
				int a = i + k, b = i + k + len / 2;
				double xr = re[b] * cr - im[b] * ci;
				double xi = re[b] * ci + im[b] * cr;
				re[b] = re[a] - xr; im[b] = im[a] - xi;
				re[a] += xr; im[a] += xi;
				{ double t = cr * wr - ci * wi; ci = cr * wi + ci * wr; cr = t; }
			}
		}
	}
}

fftwf_plan fftwf_plan_dft_c2r_2d(int n0, int n1, fftwf_complex *in, float *out, unsigned flags)
{
	int m = n0 > n1 ? n0 : n1;
	struct s3d_fftwf_plan_s *p = (struct s3d_fftwf_plan_s *) calloc(1, sizeof(*p));
	if (!p) return NULL;
	p->n0 = n0; p->n1 = n1; p->in = in; p->out = out;
	p->re = (double *) malloc(sizeof(double) * (size_t) m * 4);
	p->im = p->re + m;
	p->tre = (double *) malloc(sizeof(double) * (size_t) n0 * (size_t) (n1 / 2 + 1) * 2);
	p->tim = p->tre + (size_t) n0 * (size_t) (n1 / 2 + 1);
	return p;
}

void fftwf_execute(const fftwf_plan p)
{
	int n0 = p->n0, n1 = p->n1, h = n1 / 2 + 1, m = n0 > n1 ? n0 : n1;
	int j0, j1, k0, k1;
	double *re = p->re, *im = p->im, *sr = p->re + 2 * m, *si = p->re + 3 * m;

	/* 1) inverse transform along dimension 0 for every k1 in 0..n1/2 */
	for (k1 = 0; k1 < h; k1++) {
		for (k0 = 0; k0 < n0; k0++) {
			re[k0] = p->in[k0 * h + k1][0];
			im[k0] = p->in[k0 * h + k1][1];
		}
		idft(re, im, n0, sr, si);
		for (j0 = 0; j0 < n0; j0++) {
			p->tre[j0 * h + k1] = re[j0];
			p->tim[j0 * h + k1] = im[j0];
		}
	}
	/* 2) complex-to-real along dimension 1 (rows are Hermitian) */
	for (j0 = 0; j0 < n0; j0++) {
		for (k1 = 0; k1 < h; k1++) {
			re[k1] = p->tre[j0 * h + k1];
			im[k1] = p->tim[j0 * h + k1];
		}
		for (k1 = h; k1 < n1; k1++) {
			re[k1] = p->tre[j0 * h + (n1 - k1)];
			im[k1] = -p->tim[j0 * h + (n1 - k1)];
		}
		idft(re, im, n1, sr, si);
		for (j1 = 0; j1 < n1; j1++) p->out[j0 * n1 + j1] = (float) re[j1];
	}
}

void fftwf_destroy_plan(fftwf_plan p)
{
	if (!p) return;
	free(p->re);
	free(p->tre);
	free(p);
}
