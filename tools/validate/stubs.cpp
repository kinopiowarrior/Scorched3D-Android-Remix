// minimal liblog / misc stubs for the host build of the validator
#include <cstdarg>
#include <cstdio>
#include <cstdlib>
extern "C" {
int __android_log_print(int prio, const char *tag, const char *fmt, ...) {
	va_list ap; va_start(ap, fmt); fprintf(stderr, "[%s] ", tag ? tag : ""); vfprintf(stderr, fmt, ap); fprintf(stderr, "\n"); va_end(ap); return 0;
}
int __android_log_write(int prio, const char *tag, const char *msg) { fprintf(stderr, "[%s] %s\n", tag ? tag : "", msg); return 0; }
int __android_log_buf_write(int buf, int prio, const char *tag, const char *msg) { return __android_log_write(prio, tag, msg); }
int __android_log_vprint(int prio, const char *tag, const char *fmt, va_list ap) { fprintf(stderr, "[%s] ", tag ? tag : ""); vfprintf(stderr, fmt, ap); fprintf(stderr, "\n"); return 0; }
void __android_log_assert(const char *cond, const char *tag, const char *fmt, ...) {
	va_list ap; va_start(ap, fmt); fprintf(stderr, "ASSERT [%s] ", tag ? tag : ""); if (fmt) vfprintf(stderr, fmt, ap); fprintf(stderr, "\n"); va_end(ap); abort();
}
int __android_log_is_loggable(int prio, const char *tag, int def) { return 1; }
int __android_log_error_write(int tag, const char *subTag, int uid, const char *data, unsigned int len) { return 0; }
}
