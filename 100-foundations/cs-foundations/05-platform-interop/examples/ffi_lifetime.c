#include "ffi_lifetime.h"
#include <stdlib.h>
#include <string.h>
struct FfiBytes { size_t size; uint8_t *data; };
static size_t live_owners;
struct FfiBytes *ffi_bytes_create(const uint8_t *data, size_t n) {
    if (!data && n) return NULL;
    struct FfiBytes *owner = malloc(sizeof *owner);
    if (!owner) return NULL;
    owner->data = n ? malloc(n) : NULL;
    if (n && !owner->data) { free(owner); return NULL; }
    if (n) memcpy(owner->data, data, n);
    owner->size = n;
    ++live_owners;
    return owner;
}
const uint8_t *ffi_bytes_data(const struct FfiBytes *owner) {
    return owner ? owner->data : NULL;
}
size_t ffi_bytes_size(const struct FfiBytes *owner) { return owner ? owner->size : 0; }
void ffi_bytes_destroy(struct FfiBytes *owner) {
    if (owner) { free(owner->data); free(owner); --live_owners; }
}
size_t ffi_live_owners(void) { return live_owners; }
int ffi_visit(uint32_t count, FfiVisit callback, void *context) {
    if (!callback) return -1;
    for (uint32_t i=0; i<count; ++i) {
        int status = callback(context, i);
        if (status) return status;
    }
    return 0;
}
