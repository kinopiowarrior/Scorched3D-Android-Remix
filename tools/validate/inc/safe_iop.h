/* minimal stand-in for external/safe-iop: true when the operation did not overflow */
#pragma once
#define safe_add(r, a, b) (!__builtin_add_overflow((a), (b), (r)))
#define safe_mul(r, a, b) (!__builtin_mul_overflow((a), (b), (r)))
#define safe_sub(r, a, b) (!__builtin_sub_overflow((a), (b), (r)))
