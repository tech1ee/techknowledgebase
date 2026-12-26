#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
/* Intentionally invalid examples for an isolated AddressSanitizer child only.
 * Never used in the valid lab. No native output is treated as defined C behavior.
 */
static volatile int *escaped;
/* Volatile indirect calls retain the attempted releases in this diagnostic
 * fixture; an optimizer may otherwise eliminate a malloc/free/free fragment. */
static void (*volatile release_function)(void *) = free;
__attribute__((noinline)) static void escape_local(void) { int local = 42; escaped = &local; }
int main(int count, char **arguments) {
    struct rlimit no_core = {0, 0};
    if (setrlimit(RLIMIT_CORE, &no_core) != 0 || count != 2) return 3;
    if (!strcmp(arguments[1], "heap")) {
        volatile int *value = malloc(sizeof(*value)); if (!value) return 4;
        *value = 7; free((void *)value); printf("%d\n", *value);
    } else if (!strcmp(arguments[1], "return")) {
        escape_local(); printf("%d\n", *escaped);
    } else if (!strcmp(arguments[1], "double")) {
        void *value = malloc(16); if (!value) return 4;
        release_function(value); release_function(value);
    } else return 5;
    return 0;
}
