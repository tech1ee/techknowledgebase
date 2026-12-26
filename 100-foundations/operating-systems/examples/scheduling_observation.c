#define _POSIX_C_SOURCE 200809L
/* Read own POSIX scheduling attributes and clocks;never change scheduling policy. */
#include <errno.h>
#include <inttypes.h>
#include <pthread.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

static int checks;
static void check(int yes,const char *name){if(!yes){fprintf(stderr,"FAIL:%s errno=%d\n",name,errno);exit(2);}checks++;}
static int64_t timespec_ns(struct timespec value){return (int64_t)value.tv_sec*INT64_C(1000000000)+value.tv_nsec;}
static int64_t clock_ns(clockid_t clock){
    struct timespec value;
    if(clock_gettime(clock,&value)!=0){perror("clock_gettime");exit(3);}
    return timespec_ns(value);
}
int main(void){
    int policy;struct sched_param parameter;
    check(pthread_getschedparam(pthread_self(),&policy,&parameter)==0,"own scheduling attributes queried");
    struct timespec wall_resolution,cpu_resolution;
    check(clock_getres(CLOCK_MONOTONIC,&wall_resolution)==0,"wall clock resolution queried");
    check(clock_getres(CLOCK_THREAD_CPUTIME_ID,&cpu_resolution)==0,"own-thread CPU clock resolution queried");
    int64_t wall=clock_ns(CLOCK_MONOTONIC),cpu=clock_ns(CLOCK_THREAD_CPUTIME_ID);
    struct timespec request={.tv_sec=0,.tv_nsec=20000000},left;int result;
    while((result=nanosleep(&request,&left))<0&&errno==EINTR)request=left;
    check(result==0,"bounded sleep completed");
    int64_t sleep_cpu=clock_ns(CLOCK_THREAD_CPUTIME_ID)-cpu;
    int64_t sleep_wall=clock_ns(CLOCK_MONOTONIC)-wall;
    check(sleep_cpu>=0&&sleep_wall>=0,"sleep clock deltas nonnegative");
    wall=clock_ns(CLOCK_MONOTONIC);cpu=clock_ns(CLOCK_THREAD_CPUTIME_ID);
    volatile uint64_t value=1;unsigned int batches=0;
    do{
        for(unsigned int i=0;i<1024;i++)value=value*UINT64_C(6364136223846793005)+1;
        batches++;
    }while(clock_ns(CLOCK_THREAD_CPUTIME_ID)-cpu<5000000&&clock_ns(CLOCK_MONOTONIC)-wall<100000000);
    int64_t compute_cpu=clock_ns(CLOCK_THREAD_CPUTIME_ID)-cpu;
    int64_t compute_wall=clock_ns(CLOCK_MONOTONIC)-wall;
    check(batches>0,"bounded synthetic compute executed");
    check(compute_cpu>=0&&compute_wall>=0,"compute clock deltas nonnegative");
    const char *name=policy==SCHED_OTHER?"SCHED_OTHER":policy==SCHED_FIFO?"SCHED_FIFO":policy==SCHED_RR?"SCHED_RR":"other platform policy";
    printf("{\"checks\":%d,\"policy\":%d,\"policy_name\":\"%s\",\"priority\":%d,\"wall_resolution_ns\":%" PRId64 ",\"thread_cpu_resolution_ns\":%" PRId64 ",\"sleep_wall_ns\":%" PRId64 ",\"sleep_thread_cpu_ns\":%" PRId64 ",\"compute_wall_ns\":%" PRId64 ",\"compute_thread_cpu_ns\":%" PRId64 "}\n",checks,policy,name,parameter.sched_priority,timespec_ns(wall_resolution),timespec_ns(cpu_resolution),sleep_wall,sleep_cpu,compute_wall,compute_cpu);
    return 0;
}
