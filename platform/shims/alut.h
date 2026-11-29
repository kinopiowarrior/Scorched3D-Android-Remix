/* The two (long deprecated) freealut calls Scorched3D uses, implemented
 * locally so the port does not need freealut. */
#ifndef S3D_ALUT_SHIM_H
#define S3D_ALUT_SHIM_H
#include <AL/al.h>
#ifdef __cplusplus
extern "C" {
#endif
void alutLoadWAVFile(ALbyte *fileName, ALenum *format, ALvoid **data, ALsizei *size,
	ALsizei *frequency, ALboolean *loop);
void alutUnloadWAV(ALenum format, ALvoid *data, ALsizei size, ALsizei frequency);
#ifdef __cplusplus
}
#endif
#endif
