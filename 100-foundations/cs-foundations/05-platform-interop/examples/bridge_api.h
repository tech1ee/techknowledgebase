#ifndef BRIDGE_API_H
#define BRIDGE_API_H
/* This teaching ABI requires 32-bit int. Output is borrowed for this call only.
   Status0success,1overflow,2nulloutput. Failure never changes output. */
int bridge_scale(int value,int factor,int *output);
int bridge_api_version(void);
#endif
