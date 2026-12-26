#ifndef LAYOUT_CONTRACT_H
#define LAYOUT_CONTRACT_H
#include <stdint.h>
#include <stddef.h>
struct LayoutPacket { uint8_t version; uint32_t count; uint16_t flags; };
size_t layout_size(void);
size_t layout_align(void);
size_t layout_count_offset(void);
/* Valid domain: version1, count<=1000, only flag bits0and1.
   On any failure output storage is unchanged. No pointers retained.
   Caller guarantees valid, nonoverlapping input/output storage of declared lengths. */
int layout_encode(const struct LayoutPacket *input,uint8_t *output,size_t capacity);
int layout_decode(const uint8_t *input,size_t length,struct LayoutPacket *output);
#endif
