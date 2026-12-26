#ifndef FFI_LIFETIME_H
#define FFI_LIFETIME_H
#include <stddef.h>
#include <stdint.h>
struct FfiBytes;
/* Copies n bytes; NULL data is valid only for n == 0. No source retained. */
struct FfiBytes *ffi_bytes_create(const uint8_t *data, size_t n);
/* Returned pointer is borrowed until this owner is destroyed; NULL for empty. */
const uint8_t *ffi_bytes_data(const struct FfiBytes *owner);
size_t ffi_bytes_size(const struct FfiBytes *owner);
void ffi_bytes_destroy(struct FfiBytes *owner);
/* Test-only counter; this fixture is single-threaded. */
size_t ffi_live_owners(void);
typedef int (*FfiVisit)(void *context, uint32_t value);
/* Synchronous, no pointers retained; first nonzero callback result stops visit. */
int ffi_visit(uint32_t count, FfiVisit callback, void *context);
#endif
