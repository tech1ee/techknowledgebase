#define _POSIX_C_SOURCE 200809L
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>

struct point { int x, y; };
static int checks;
static _Thread_local int per_thread = 5;
static void check(int condition, const char *message) {
    if (!condition) { fprintf(stderr, "FAIL: %s\n", message); exit(2); }
    checks++;
}
static int persistent_counter(void) { static int count; return ++count; }
static struct point make_point(void) { struct point value = {3, 4}; return value; }
static void move_copy(struct point value) { value.x = 99; (void)value; }
static void move_borrow(struct point *value) { value->x = 9; }
static int sum(const int *values, size_t count) {
    int result = 0; for (size_t i = 0; i < count; i++) result += values[i]; return result;
}
static int *make_values(void) {
    int *values = malloc(3 * sizeof(*values));
    if (values) { values[0] = 7; values[1] = 8; values[2] = 9; }
    return values;
}
struct worker_argument { int *borrowed; int observed_tls, updated_tls; };
static void *worker(void *input) {
    struct worker_argument *argument = input;
    argument->observed_tls = per_thread;
    per_thread += 1; argument->updated_tls = per_thread;
    *argument->borrowed += 2; return input;
}
int main(void) {
    check(persistent_counter() == 1 && persistent_counter() == 2, "static local persists between calls");
    struct point point = make_point();
    check(point.x == 3 && point.y == 4, "return by value preserves a valid result");
    move_copy(point); check(point.x == 3, "parameter copy does not alias original struct");
    move_borrow(&point); check(point.x == 9, "borrow of live caller object can mutate it");
    int automatic_values[] = {1, 2, 3};
    check(sum(automatic_values, 3) == 6, "live automatic array can be borrowed by another function");
    int *values = make_values(); check(values != NULL, "owned dynamic allocation succeeds in fixture");
    check(sum(values, 3) == 24, "allocated object survives allocating function return");
    int *alias = values; alias[1] = 10;
    check(values[1] == 10, "two pointers can alias one live object");
    /* No alias is used after release; reassignment does not revive a dead object. */
    free(values); values = NULL; alias = NULL;
    int *zeroed = calloc(3, sizeof(*zeroed)); check(zeroed != NULL, "owned calloc succeeds");
    check(sum(zeroed, 3) == 0, "calloc initializes integer storage to zero in fixture"); free(zeroed);
    int caller_owned = 10;
    struct worker_argument argument = {.borrowed = &caller_owned}; pthread_t thread;
    int error = pthread_create(&thread, NULL, worker, &argument);
    check(error == 0, "worker borrows live main-owned object");
    void *result = NULL; error = pthread_join(thread, &result);
    check(error == 0 && result == &argument, "worker completes before argument lifetime ends");
    check(caller_owned == 12, "automatic storage is accessible across threads with valid lifetime and ordering");
    check(argument.observed_tls == 5 && argument.updated_tls == 6 && per_thread == 5,
          "thread storage has distinct per-thread instances");
    printf("{\"checks\":%d,\"pointer_bytes\":%zu,\"point_bytes\":%zu,\"result\":\"OK\"}\n",
           checks, sizeof(void *), sizeof(struct point));
    return 0;
}
