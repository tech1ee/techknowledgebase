#include "bridge_api.h"
#include <stdint.h>
#include <limits.h>
_Static_assert(INT_MAX==2147483647 && INT_MIN==(-2147483647-1),"32-bit int ABI required");
int bridge_api_version(void){return 1;}
int bridge_scale(int value,int factor,int *output) {
    if(!output)return 2;
    int64_t result=(int64_t)value*factor;
    if(result>INT_MAX || result<INT_MIN)return 1;
    *output=(int)result;
    return 0;
}
