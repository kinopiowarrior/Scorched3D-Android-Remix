/* The tiny subset of FFTW3 (single precision, 2-D complex-to-real) used by
 * Scorched3D's ocean wave generator, implemented with a small radix-2 FFT so
 * the port does not have to cross-compile FFTW. */
#ifndef S3D_FFTW3_SHIM_H
#define S3D_FFTW3_SHIM_H
#ifdef __cplusplus
extern "C" {
#endif

typedef float fftwf_complex[2];
typedef struct s3d_fftwf_plan_s *fftwf_plan;

#define FFTW_ESTIMATE (1U << 6)
#define FFTW_MEASURE 0U

fftwf_plan fftwf_plan_dft_c2r_2d(int n0, int n1, fftwf_complex *in, float *out, unsigned flags);
void fftwf_execute(const fftwf_plan plan);
void fftwf_destroy_plan(fftwf_plan plan);

#ifdef __cplusplus
}
#endif
#endif
