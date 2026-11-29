/* RIFF/WAVE PCM loader replacing freealut's alutLoadWAVFile. */
#include "alut.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

static uint32_t rd32(const unsigned char *p) { return p[0] | (p[1] << 8) | (p[2] << 16) | ((uint32_t) p[3] << 24); }
static uint16_t rd16(const unsigned char *p) { return (uint16_t) (p[0] | (p[1] << 8)); }

void alutLoadWAVFile(ALbyte *fileName, ALenum *format, ALvoid **data, ALsizei *size,
	ALsizei *frequency, ALboolean *loop)
{
	FILE *f;
	long len;
	unsigned char *buf = NULL;
	size_t pos;
	int channels = 0, bits = 0, rate = 0, fmt_tag = 0;
	const unsigned char *pcm = NULL;
	uint32_t pcm_len = 0;

	*data = NULL; *size = 0; *frequency = 0; *format = AL_FORMAT_MONO16;
	if (loop) *loop = AL_FALSE;

	f = fopen((const char *) fileName, "rb");
	if (!f) return;
	fseek(f, 0, SEEK_END);
	len = ftell(f);
	fseek(f, 0, SEEK_SET);
	if (len < 12) { fclose(f); return; }
	buf = (unsigned char *) malloc((size_t) len);
	if (!buf || fread(buf, 1, (size_t) len, f) != (size_t) len) { fclose(f); free(buf); return; }
	fclose(f);
	if (memcmp(buf, "RIFF", 4) || memcmp(buf + 8, "WAVE", 4)) { free(buf); return; }

	for (pos = 12; pos + 8 <= (size_t) len;) {
		uint32_t csize = rd32(buf + pos + 4);
		const unsigned char *c = buf + pos + 8;
		if (pos + 8 + csize > (size_t) len) csize = (uint32_t) (len - pos - 8);
		if (!memcmp(buf + pos, "fmt ", 4) && csize >= 16) {
			fmt_tag = rd16(c);
			channels = rd16(c + 2);
			rate = (int) rd32(c + 4);
			bits = rd16(c + 14);
		} else if (!memcmp(buf + pos, "data", 4)) {
			pcm = c;
			pcm_len = csize;
		}
		pos += 8 + csize + (csize & 1);
	}
	if (fmt_tag != 1 || !pcm || (bits != 8 && bits != 16) || channels < 1 || channels > 2) {
		free(buf);
		return;
	}
	*data = malloc(pcm_len ? pcm_len : 1);
	if (!*data) { free(buf); return; }
	memcpy(*data, pcm, pcm_len);
	*size = (ALsizei) pcm_len;
	*frequency = rate;
	if (channels == 1) *format = bits == 8 ? AL_FORMAT_MONO8 : AL_FORMAT_MONO16;
	else *format = bits == 8 ? AL_FORMAT_STEREO8 : AL_FORMAT_STEREO16;
	free(buf);
}

void alutUnloadWAV(ALenum format, ALvoid *data, ALsizei size, ALsizei frequency)
{
	free(data);
}
