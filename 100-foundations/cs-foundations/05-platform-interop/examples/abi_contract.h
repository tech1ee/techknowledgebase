#ifndef ABI_CONTRACT_H
#define ABI_CONTRACT_H
#include <stdint.h>
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
struct AbiQuad { float a, b, c, d; };
struct AbiPair { uint64_t number; double fraction; };
struct AbiBig { uint64_t a, b, c; };
double abi_mix(uint64_t a, double b, uint64_t c, double d);
struct AbiQuad abi_quad(float base);
struct AbiPair abi_pair(uint64_t number, double fraction);
struct AbiBig abi_big(uint64_t seed);
uint32_t abi_long_bytes(void);
size_t abi_pair_size(void);
size_t abi_pair_fraction_offset(void);
/* version 1: output points to writable storage of at least sizeof(AbiPair).
   Nonzero status leaves all output bytes unchanged. No storage is retained. */
int abi_read_v1(uint32_t version, size_t output_size, struct AbiPair *output);
int abi_add_int(int a, int b);
double abi_add_double(double a, double b);
#ifdef __cplusplus
}
#endif
#endif
