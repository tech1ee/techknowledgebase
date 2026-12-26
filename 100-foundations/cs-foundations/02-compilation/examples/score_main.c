#include <stdio.h>
#include "score.h"
int main(void) {
    /* Bounded inputs avoid signed-overflow questions in this demonstration. */
    const int inputs[] = {-3, 0, 5};
    for (unsigned i = 0; i < sizeof(inputs) / sizeof(inputs[0]); ++i)
        printf("%d:%d\n", inputs[i], score(inputs[i]));
    printf("constant:%d\n", constant_score());
    return 0;
}
