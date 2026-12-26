#include "abi_contract.h"
// This lab calls only bounded values, so signed int addition cannot overflow.
int add(int a, int b) { return a+b; }
double add(double a, double b) { return a+b; }
extern "C" int abi_add_int(int a, int b) { return add(a,b); }
extern "C" double abi_add_double(double a, double b) { return add(a,b); }
