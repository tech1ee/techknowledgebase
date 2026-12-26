#include "layout_contract.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
struct Scattered { uint8_t a; double value; uint8_t b; };
struct Grouped { double value; uint8_t a,b; };
struct Three { char bytes[3]; };
struct __attribute__((packed)) Packed { uint8_t version; uint32_t count; uint16_t flags; };
static int checks;
static void check(const char *name,int value){if(!value){fprintf(stderr,"failed: %s\n",name);exit(1);}++checks;}
int main(void){
    check("native packet size",sizeof(struct LayoutPacket)==12);
    check("native packet alignment",_Alignof(struct LayoutPacket)==4);
    check("count offset",offsetof(struct LayoutPacket,count)==4);
    check("flags offset",offsetof(struct LayoutPacket,flags)==8);
    struct LayoutPacket array[2];
    check("native array stride",(char*)&array[1]-(char*)&array[0]==12);
    check("three-byte object alignment",sizeof(struct Three)==3 && _Alignof(struct Three)==1);
    check("scattered field layout",sizeof(struct Scattered)==24);
    check("grouped field layout",sizeof(struct Grouped)==16);
    check("same scattered alignment",_Alignof(struct Scattered)==_Alignof(struct Grouped));
    check("packed seven bytes",sizeof(struct Packed)==7 && _Alignof(struct Packed)==1);
    struct Packed packed={1,42,3};uint32_t aligned;
    memcpy(&aligned,(const unsigned char*)&packed+offsetof(struct Packed,count),sizeof aligned);
    check("packed member copied to aligned local",aligned==42);
    struct LayoutPacket a={1,42,3},b={1,42,3};
    /* Explicitly modify only known padding bytes, after all member stores. */
    const size_t pads[]={1,2,3,10,11};
    for(size_t i=0;i<sizeof pads/sizeof pads[0];++i){((unsigned char*)&a)[pads[i]]=0x11;((unsigned char*)&b)[pads[i]]=0xee;}
    check("field values equal",a.version==b.version && a.count==b.count && a.flags==b.flags);
    check("padding breaks byte equality",memcmp(&a,&b,sizeof a)!=0);
    uint8_t wire[9];memset(wire,0x77,sizeof wire);
    const uint8_t golden[]={1,0,0,0,42,0,3};
    check("encode status",layout_encode(&a,wire,7)==0);
    check("wire golden",memcmp(wire,golden,7)==0);
    check("output tail untouched",wire[7]==0x77 && wire[8]==0x77);
    uint8_t saved[9];memcpy(saved,wire,sizeof wire);
    check("encode short buffer",layout_encode(&a,wire,6)==1);
    check("encode failure unchanged",memcmp(saved,wire,sizeof wire)==0);
    struct LayoutPacket output={1,7,0};unsigned char before[sizeof output];memcpy(before,&output,sizeof output);
    check("short frame refused",layout_decode(golden,6,&output)==1);
    check("short frame output unchanged",memcmp(before,&output,sizeof output)==0);
    uint8_t wrong[7];memcpy(wrong,golden,7);wrong[0]=2;
    check("version refused",layout_decode(wrong,7,&output)==2);
    check("version output unchanged",memcmp(before,&output,sizeof output)==0);
    memcpy(wrong,golden,7);wrong[6]=4;
    check("reserved flags refused",layout_decode(wrong,7,&output)==3);
    check("flags output unchanged",memcmp(before,&output,sizeof output)==0);
    memcpy(wrong,golden,7);wrong[3]=3;wrong[4]=0xe9;
    check("count refused",layout_decode(wrong,7,&output)==4);
    check("count output unchanged",memcmp(before,&output,sizeof output)==0);
    check("null decode input refused",layout_decode(NULL,7,&output)==5);
    check("decode status",layout_decode(golden,7,&output)==0);
    check("decoded semantic fields",output.version==1 && output.count==42 && output.flags==3);
    printf("{\"C_checks\":%d,\"native_size\":%zu,\"native_align\":%zu,\"wire_size\":7,\"scattered_size\":%zu,\"grouped_size\":%zu}\n",checks,sizeof a,_Alignof(struct LayoutPacket),sizeof(struct Scattered),sizeof(struct Grouped));
}
