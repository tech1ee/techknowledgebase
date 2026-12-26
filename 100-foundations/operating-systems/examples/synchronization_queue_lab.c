#define _POSIX_C_SOURCE 200809L
/* Instrumented teaching queue:bounded size,cooperative close,no forced cancellation.
 * Native checks are controlled examples,not a proof of all interleavings.
 */
#include <errno.h>
#include <pthread.h>
#include <sched.h>
#include <stdatomic.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

static int checks;
static void ensure(int yes,const char *message){if(!yes){fprintf(stderr,"FAIL:%s\n",message);exit(2);}}
/* Only main calls check;worker-side guards never mutate this counter. */
static void check(int yes,const char *message){ensure(yes,message);checks++;}
static void api(int error){if(error){fprintf(stderr,"pthread error=%d\n",error);exit(3);}}
struct queue{
    pthread_mutex_t mutex;
    pthread_cond_t not_empty,not_full,observed;
    int values[2];size_t capacity,head,tail,count,next_sequence;
    unsigned pop_waits,push_waits;bool closed;
};
static void initialize(struct queue *q,size_t capacity){
    ensure(capacity>0&&capacity<=2,"lab capacity1..2");memset(q,0,sizeof(*q));q->capacity=capacity;
    api(pthread_mutex_init(&q->mutex,NULL));api(pthread_cond_init(&q->not_empty,NULL));
    api(pthread_cond_init(&q->not_full,NULL));api(pthread_cond_init(&q->observed,NULL));
}
static bool push(struct queue *q,int value){
    api(pthread_mutex_lock(&q->mutex));
    while(q->count==q->capacity&&!q->closed){
        q->push_waits++;api(pthread_cond_broadcast(&q->observed));api(pthread_cond_wait(&q->not_full,&q->mutex));
    }
    if(q->closed){api(pthread_mutex_unlock(&q->mutex));return false;}
    q->values[q->tail]=value;q->tail=(q->tail+1)%q->capacity;q->count++;
    api(pthread_cond_signal(&q->not_empty));api(pthread_mutex_unlock(&q->mutex));return true;
}
static bool pop(struct queue *q,int *value,size_t *sequence){
    api(pthread_mutex_lock(&q->mutex));
    while(q->count==0&&!q->closed){
        q->pop_waits++;api(pthread_cond_broadcast(&q->observed));api(pthread_cond_wait(&q->not_empty,&q->mutex));
    }
    if(q->count==0){api(pthread_mutex_unlock(&q->mutex));return false;}
    *value=q->values[q->head];*sequence=q->next_sequence++;q->head=(q->head+1)%q->capacity;q->count--;
    api(pthread_cond_signal(&q->not_full));api(pthread_mutex_unlock(&q->mutex));return true;
}
static bool close_queue(struct queue *q){
    api(pthread_mutex_lock(&q->mutex));bool changed=!q->closed;q->closed=true;
    api(pthread_cond_broadcast(&q->not_empty));api(pthread_cond_broadcast(&q->not_full));api(pthread_cond_broadcast(&q->observed));
    api(pthread_mutex_unlock(&q->mutex));return changed;
}
static void destroy(struct queue *q){
    /* Called only after all workers are joined. Close does not destroy the object. */
    api(pthread_cond_destroy(&q->observed));api(pthread_cond_destroy(&q->not_empty));
    api(pthread_cond_destroy(&q->not_full));api(pthread_mutex_destroy(&q->mutex));
}
static void await_waits(struct queue *q,unsigned pop_count,unsigned push_count){
    api(pthread_mutex_lock(&q->mutex));
    while(q->pop_waits<pop_count||q->push_waits<push_count)api(pthread_cond_wait(&q->observed,&q->mutex));
    api(pthread_mutex_unlock(&q->mutex));
}
struct result{int value;size_t sequence;};
struct worker{struct queue *q;bool producer,all,accepted;int input;struct result results[16];size_t used;atomic_bool done;};
static void *work(void *input){
    struct worker *w=input;
    /* This lab's lifecycle is cooperative close;pthread_cancel is not its API. */
    api(pthread_setcancelstate(PTHREAD_CANCEL_DISABLE,NULL));
    if(w->producer)w->accepted=push(w->q,w->input);
    else{
        int value;size_t sequence;
        while(pop(w->q,&value,&sequence)){
            ensure(w->used<16,"bounded result storage");w->results[w->used++]=(struct result){value,sequence};
            w->accepted=true;if(!w->all)break;
        }
    }
    atomic_store_explicit(&w->done,true,memory_order_release);return w;
}
static void start(pthread_t *thread,struct worker *w){atomic_init(&w->done,false);api(pthread_create(thread,NULL,work,w));}
static void join(pthread_t thread,struct worker *w){void *result=NULL;api(pthread_join(thread,&result));check(result==w&&atomic_load(&w->done),"owned worker joined with completion record");}
static void wake_without_change(void){
    struct queue q;initialize(&q,2);struct worker w={.q=&q};pthread_t thread;start(&thread,&w);
    await_waits(&q,1,0);
    api(pthread_mutex_lock(&q.mutex));api(pthread_cond_broadcast(&q.not_empty));api(pthread_mutex_unlock(&q.mutex));
    await_waits(&q,2,0);check(!atomic_load(&w.done),"notification without data did not complete pop");
    check(push(&q,41),"push after false notification accepted");join(thread,&w);
    check(w.accepted&&w.used==1&&w.results[0].value==41,"consumer received real item after predicate change");
    close_queue(&q);destroy(&q);
}
static void stored_predicate(void){
    struct queue q;initialize(&q,1);check(push(&q,21),"item exists before consumer begins");
    struct worker w={.q=&q};pthread_t thread;start(&thread,&w);join(thread,&w);
    check(w.accepted&&w.results[0].value==21,"consumer sees stored data without an outstanding notification");
    check(q.pop_waits==0,"true predicate did not require waiting");close_queue(&q);destroy(&q);
}
static void close_empty_consumer(void){
    struct queue q;initialize(&q,1);struct worker w={.q=&q};pthread_t thread;start(&thread,&w);await_waits(&q,1,0);
    check(close_queue(&q),"first close changes state");join(thread,&w);
    check(!w.accepted&&w.used==0,"blocked empty consumer exits on close");
    check(!push(&q,3),"closed empty queue rejects new work");check(!close_queue(&q),"close is idempotent");destroy(&q);
}
static void close_full_producer(void){
    struct queue q;initialize(&q,1);check(push(&q,7),"queue filled before producer starts");
    struct worker w={.q=&q,.producer=true,.input=8};pthread_t thread;start(&thread,&w);await_waits(&q,0,1);
    close_queue(&q);join(thread,&w);check(!w.accepted,"blocked producer rejected after close");
    int value;size_t sequence;check(pop(&q,&value,&sequence)&&value==7&&sequence==0,"accepted data remains drainable after close");
    check(!pop(&q,&value,&sequence),"closed queue completes after drain");destroy(&q);
}
static void finite_flow(void){
    struct queue q;initialize(&q,2);struct worker workers[2]={{.q=&q,.all=true},{.q=&q,.all=true}};pthread_t threads[2];int created=0,error=0;
    for(int i=0;i<2;i++){
        atomic_init(&workers[i].done,false);error=pthread_create(&threads[i],NULL,work,&workers[i]);if(error)break;created++;
    }
    if(error){close_queue(&q);for(int i=0;i<created;i++)join(threads[i],&workers[i]);destroy(&q);api(error);}
    for(int i=0;i<10;i++)check(push(&q,i),"finite producer item admitted");
    close_queue(&q);for(int i=0;i<created;i++)join(threads[i],&workers[i]);
    bool seen[10]={0};int ordered[10]={0};size_t total=0;
    for(int i=0;i<2;i++)for(size_t k=0;k<workers[i].used;k++){
        struct result r=workers[i].results[k];ensure(r.sequence<10&&!seen[r.sequence],"unique dequeue sequence");seen[r.sequence]=true;ordered[r.sequence]=r.value;total++;
    }
    bool fifo=true;for(int i=0;i<10;i++)if(!seen[i]||ordered[i]!=i)fifo=false;
    check(total==10,"all finite items consumed exactly once");check(fifo,"FIFO dequeue order independent of consumer completion order");destroy(&q);
}
struct publication{atomic_bool ready,aborted;int values[3];bool received;};
static int64_t monotonic_ns(void){struct timespec now;ensure(clock_gettime(CLOCK_MONOTONIC,&now)==0,"clock query");return (int64_t)now.tv_sec*INT64_C(1000000000)+now.tv_nsec;}
static void *publish(void *input){struct publication *p=input;p->values[0]=7;p->values[1]=11;p->values[2]=18;atomic_store_explicit(&p->ready,true,memory_order_release);return p;}
static void *receive(void *input){
    struct publication *p=input;int64_t stop=monotonic_ns()+INT64_C(2000000000);
    while(!atomic_load_explicit(&p->ready,memory_order_acquire)){
        if(atomic_load_explicit(&p->aborted,memory_order_acquire)||monotonic_ns()>=stop)return p;
        sched_yield(); /* Scheduling hint,not a fairness guarantee. */
    }
    p->received=p->values[0]==7&&p->values[1]==11&&p->values[2]==18;return p;
}
static void publication(void){
    struct publication p={.values={0},.received=false};atomic_init(&p.ready,false);atomic_init(&p.aborted,false);
    pthread_t consumer,producer;api(pthread_create(&consumer,NULL,receive,&p));
    int error=pthread_create(&producer,NULL,publish,&p);
    if(error){atomic_store_explicit(&p.aborted,true,memory_order_release);api(pthread_join(consumer,NULL));api(error);}
    api(pthread_join(consumer,NULL));api(pthread_join(producer,NULL));
    check(p.received,"acquire-observed release publishes initialized non-atomic payload");
}
int main(void){
    wake_without_change();stored_predicate();close_empty_consumer();close_full_producer();finite_flow();publication();
    printf("{\"checks\":%d,\"result\":\"OK\",\"finite_items\":10,\"publication\":\"release/acquire\"}\n",checks);return 0;
}
