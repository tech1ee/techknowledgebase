#include "abi_contract.h"
double abi_mix(uint64_t a, double b, uint64_t c, double d) {
    return (double)a + 2.0*b + 4.0*(double)c + 8.0*d;
}
struct AbiQuad abi_quad(float base) {
    return (struct AbiQuad){base, base+1, base+2, base+3};
}
struct AbiPair abi_pair(uint64_t number, double fraction) {
    return (struct AbiPair){number, fraction};
}
struct AbiBig abi_big(uint64_t seed) {
    return (struct AbiBig){seed, seed+UINT64_C(1), seed+UINT64_C(2)};
}
uint32_t abi_long_bytes(void) { return sizeof(long); }
size_t abi_pair_size(void) { return sizeof(struct AbiPair); }
size_t abi_pair_fraction_offset(void) { return offsetof(struct AbiPair, fraction); }
int abi_read_v1(uint32_t version, size_t output_size, struct AbiPair *output) {
    if (version != 1) return 1;
    if (output_size < sizeof(struct AbiPair)) return 2;
    if (!output) return 3;
    *output = (struct AbiPair){42, 0.5};
    return 0;
}
