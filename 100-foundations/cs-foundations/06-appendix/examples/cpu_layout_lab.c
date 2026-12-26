#include <stddef.h>
#include <stdio.h>

typedef struct { float x, y, vx, vy; } Particle;

void scale_nonoverlap(const float * restrict input, float * restrict output, size_t count) {
    for (size_t i = 0; i < count; ++i) output[i] = input[i] * 2.0f + 1.0f;
}

int main(void) {
    int matrix[4][4];
    for (int row = 0; row < 4; ++row)
        for (int column = 0; column < 4; ++column) matrix[row][column] = row * 4 + column;
    int row_sum = 0, column_sum = 0;
    for (int row = 0; row < 4; ++row)
        for (int column = 0; column < 4; ++column) row_sum += matrix[row][column];
    for (int column = 0; column < 4; ++column)
        for (int row = 0; row < 4; ++row) column_sum += matrix[row][column];
    if (row_sum != 120) return 1;
    if (column_sum != 120) return 2;
    float input[128], guarded_output[130];
    for (int i = 0; i < 128; ++i) input[i] = (float)i;
    for (int i = 0; i < 130; ++i) guarded_output[i] = -777.0f;
    scale_nonoverlap(input, guarded_output + 1, 128);
    for (int i = 0; i < 128; ++i)
        if (guarded_output[i + 1] != (float)(2 * i + 1)) return 3;
    if (guarded_output[0] != -777.0f) return 4;
    if (guarded_output[129] != -777.0f) return 5;
    printf("{\"checks\":5,\"row_sum\":%d,\"column_sum\":%d,"
           "\"sizeof_int\":%zu,\"sizeof_float\":%zu,\"particle_size\":%zu,"
           "\"particle_alignment\":%zu,\"x_offset\":%zu,\"vx_offset\":%zu}\n",
           row_sum, column_sum, sizeof(int), sizeof(float), sizeof(Particle),
           _Alignof(Particle), offsetof(Particle, x), offsetof(Particle, vx));
    return 0;
}
