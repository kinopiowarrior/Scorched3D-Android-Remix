/* Force-included into every C++ file of the port.
 * Scorched3D uses std::sinf & co.  libc++ (Android) provides them, older
 * libstdc++ (the Linux test build) does not; re-declaring them is harmless. */
#ifndef S3D_COMPAT_H
#define S3D_COMPAT_H
#ifdef __cplusplus
#include <cmath>
namespace std {
using ::sinf; using ::cosf; using ::tanf; using ::asinf; using ::acosf; using ::atanf;
using ::atan2f; using ::sqrtf; using ::fabsf; using ::fmaf; using ::powf; using ::floorf;
using ::ceilf; using ::fmodf; using ::logf; using ::log10f; using ::expf; using ::roundf;
using ::truncf; using ::hypotf; using ::fminf; using ::fmaxf; using ::lroundf;
}
#endif
#endif
