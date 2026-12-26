#include "abi_record.h"
size_t tech_record_size(void) { return sizeof(TechRecord); }
size_t tech_record_alignment(void) { return _Alignof(TechRecord); }
size_t tech_record_value_offset(void) { return offsetof(TechRecord, value); }
size_t tech_record_count_offset(void) { return offsetof(TechRecord, count); }
int tech_transform(const TechRecord *input, TechRecord *output) {
    if (input == NULL || output == NULL) return -1;
    *output = *input;
    output->value *= 2.0;
    output->count += 1;
    return 0;
}
