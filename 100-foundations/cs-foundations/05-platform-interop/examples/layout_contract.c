#include "layout_contract.h"
size_t layout_size(void){return sizeof(struct LayoutPacket);}
size_t layout_align(void){return _Alignof(struct LayoutPacket);}
size_t layout_count_offset(void){return offsetof(struct LayoutPacket,count);}
static int valid(const struct LayoutPacket *p) {
    if(p->version!=1)return 2;
    if(p->flags&~3u)return 3;
    if(p->count>1000)return 4;
    return 0;
}
int layout_encode(const struct LayoutPacket *p,uint8_t *out,size_t capacity) {
    if(!p || !out)return 5;
    if(capacity<7)return 1;
    int status=valid(p);if(status)return status;
    out[0]=p->version;
    out[1]=(uint8_t)(p->count>>24);out[2]=(uint8_t)(p->count>>16);
    out[3]=(uint8_t)(p->count>>8);out[4]=(uint8_t)p->count;
    out[5]=(uint8_t)(p->flags>>8);out[6]=(uint8_t)p->flags;
    return 0;
}
int layout_decode(const uint8_t *in,size_t length,struct LayoutPacket *out) {
    if(!in || !out)return 5;
    if(length!=7)return 1;
    struct LayoutPacket candidate={in[0],
        (uint32_t)in[1]<<24 | (uint32_t)in[2]<<16 | (uint32_t)in[3]<<8 | in[4],
        (uint16_t)((uint16_t)in[5]<<8 | in[6])};
    int status=valid(&candidate);if(status)return status;
    *out=candidate;
    return 0;
}
