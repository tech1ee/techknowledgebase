#ifndef TECH_ABI_RECORD_H
#define TECH_ABI_RECORD_H
#include <stddef.h>
#include <stdint.h>
typedef struct { uint32_t kind; double value; size_t count; } TechRecord;
size_t tech_record_size(void);
size_t tech_record_alignment(void);
size_t tech_record_value_offset(void);
size_t tech_record_count_offset(void);
int tech_transform(const TechRecord *input, TechRecord *output);
#endif
