#define _POSIX_C_SOURCE 200809L
/* Bounded single-threaded fork stages run before any pthread creation.
 * POSIX semantics are observed;copy-on-write/page-table internals are not traced.
 */
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <signal.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

static int checks;
static int image_value=42;
static void check(int ok,const char *name){
    if(!ok){fprintf(stderr,"FAIL: %s (errno=%d)\n",name,errno);exit(2);}checks++;
}
static int write_all(int fd,const void *data,size_t n){
    const unsigned char *p=data;
    while(n){ssize_t k=write(fd,p,n);if(k<0&&errno==EINTR)continue;if(k<=0)return -1;p+=k;n-=(size_t)k;}return 0;
}
static size_t read_up_to(int fd,void *data,size_t n){
    unsigned char *p=data;size_t done=0;
    while(done<n){ssize_t k=read(fd,p+done,n-done);if(k<0&&errno==EINTR)continue;check(k>=0,"owned pipe read");if(!k)break;done+=(size_t)k;}return done;
}
static int reap(pid_t child){
    int status;pid_t found;
    do{found=waitpid(child,&status,0);}while(found<0&&errno==EINTR);
    check(found==child,"waitpid reaps exact owned child");return status;
}
static void fork_private(void){
    int report[2];check(pipe(report)==0,"fork report pipe");
    pid_t child=fork();check(child>=0,"fork succeeds");
    if(child==0){
        close(report[0]);image_value=99;
        long data[2]={(long)getpid(),image_value};
        int failed=write_all(report[1],data,sizeof(data));close(report[1]);_exit(failed?126:7);
    }
    close(report[1]);long data[2]={0};size_t got=read_up_to(report[0],data,sizeof(data));close(report[0]);
    int status=reap(child);
    check(got==sizeof(data),"complete child report");
    check(data[0]==child&&child!=getpid(),"parent fork result identifies child");
    check(data[1]==99,"child changed its private variable");
    check(image_value==42,"child change did not update parent variable");
    check(WIFEXITED(status),"normal child exit classified");
    check(WIFEXITED(status)&&WEXITSTATUS(status)==7,"normal exit value decoded after classification");
    errno=0;check(waitpid(child,&status,WNOHANG)==-1&&errno==ECHILD,"reaped status is no longer waitable by owner");
}
static void execute(const char *self,const char *missing,int succeeds){
    int output[2],errors[2];check(pipe(output)==0,"exec output pipe");check(pipe(errors)==0,"exec error pipe");
    int flags=fcntl(errors[1],F_GETFD);check(flags>=0&&fcntl(errors[1],F_SETFD,flags|FD_CLOEXEC)==0,"error writer closes on successful exec");
    char *const args[]={(char *)self,"--exec-report",NULL};
    image_value=73;
    pid_t child=fork();check(child>=0,"exec stage fork succeeds");
    if(child==0){
        close(output[0]);close(errors[0]);
        if(dup2(output[1],STDOUT_FILENO)<0){int e=errno;write_all(errors[1],&e,sizeof(e));_exit(127);}
        close(output[1]);
        execv(succeeds?self:missing,args);
        int failure=errno;write_all(errors[1],&failure,sizeof(failure));_exit(127);
    }
    close(output[1]);close(errors[1]);
    int exec_error=0;size_t error_size=read_up_to(errors[0],&exec_error,sizeof(exec_error));close(errors[0]);
    char data[128]={0};size_t n=read_up_to(output[0],data,sizeof(data)-1);close(output[0]);int status=reap(child);
    check(WIFEXITED(status),"exec example child exited normally");
    if(succeeds){
        long report_pid=0;int value=0;
        check(error_size==0,"close-on-exec pipe reports no exec error");
        check(n>0&&sscanf(data,"pid=%ld value=%d",&report_pid,&value)==2,"new image produced complete report");
        check(report_pid==child,"successful exec preserves child PID");
        check(value==42&&image_value==73,"exec initializes new image while parent retains its value");
        check(WEXITSTATUS(status)==23,"new image owns final exit status");
    }else{
        check(error_size==sizeof(exec_error)&&exec_error==ENOENT,"failed exec reports actual ENOENT");
        check(n==0,"failed exec never ran new image");
        check(WEXITSTATUS(status)==127,"failed exec follows explicit child error path");
    }
    image_value=42;
}
static void signal_exit(void){
    pid_t child=fork();check(child>=0,"signal stage fork succeeds");
    if(child==0){kill(getpid(),SIGTERM);_exit(126);}
    int status=reap(child);
    check(WIFSIGNALED(status),"signal termination differs from normal exit");
    check(WIFSIGNALED(status)&&WTERMSIG(status)==SIGTERM,"signal value decoded after classification");
}

static pthread_mutex_t gate=PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t ready=PTHREAD_COND_INITIALIZER;
static pthread_mutex_t counter_lock=PTHREAD_MUTEX_INITIALIZER;
static int arrived,locked_count;
static atomic_int count;
struct argument{int id,mode;pid_t process;};
static void pthread_ok(int error){if(error){fprintf(stderr,"pthread error=%d\n",error);exit(3);}}
static void *worker(void *input){
    struct argument *arg=input;arg->process=getpid();
    if(arg->mode==0){
        int old=atomic_load_explicit(&count,memory_order_relaxed);
        pthread_ok(pthread_mutex_lock(&gate));arrived++;
        if(arrived==2)pthread_ok(pthread_cond_broadcast(&ready));
        while(arrived<2)pthread_ok(pthread_cond_wait(&ready,&gate));
        pthread_ok(pthread_mutex_unlock(&gate));
        atomic_store_explicit(&count,old+1,memory_order_relaxed);
    }else if(arg->mode==1){atomic_fetch_add_explicit(&count,1,memory_order_relaxed);}
    else{
        for(int i=0;i<1000;i++){
            pthread_ok(pthread_mutex_lock(&counter_lock));locked_count++;
            pthread_ok(pthread_mutex_unlock(&counter_lock));
        }
    }
    return arg;
}
static void threads(int mode){
    /* These main-stack arguments remain alive until both joins complete. */
    struct argument args[2]={{.id=0,.mode=mode},{.id=1,.mode=mode}};
    pthread_t handles[2];int created=0,error=0;
    atomic_store(&count,0);arrived=0;locked_count=0;
    for(int i=0;i<2;i++){error=pthread_create(&handles[i],NULL,worker,&args[i]);if(error)break;created++;}
    if(error){
        /* A partial two-party gate cannot progress;release its created worker. */
        pthread_ok(pthread_mutex_lock(&gate));arrived=2;pthread_ok(pthread_cond_broadcast(&ready));pthread_ok(pthread_mutex_unlock(&gate));
    }
    if(created==2)check(!pthread_equal(handles[0],handles[1]),"joinable pthread handles identify distinct threads");
    for(int i=0;i<created;i++){
        void *result=NULL;int joined=pthread_join(handles[i],&result);
        check(joined==0,"pthread_join succeeds");
        check(result==&args[i]&&args[i].id==i,"stable per-worker argument survives until join");
        check(args[i].process==getpid(),"worker shares parent process identity");
    }
    check(error==0&&created==2,"two worker creations succeeded");
    if(mode==0)check(atomic_load(&count)==1,"atomic load/store pair can lose an intended increment without a C data race");
    if(mode==1)check(atomic_load(&count)==2,"atomic read-modify-write preserves both increments");
    if(mode==2)check(locked_count==2000,"mutex protects complete shared increment operation");
}
int main(int argc,char **argv){
    if(argc==2&&!strcmp(argv[1],"--exec-report")){printf("pid=%ld value=%d\n",(long)getpid(),image_value);return 23;}
    if(argc!=2){fprintf(stderr,"pass an owned nonexistent executable path\n");return 2;}
    /* Own CLI process only;ensure the self-signal child gets default SIGTERM. */
    struct sigaction action={0};action.sa_handler=SIG_DFL;sigemptyset(&action.sa_mask);
    check(sigaction(SIGTERM,&action,NULL)==0,"owned process uses default SIGTERM disposition");
    fork_private();execute(argv[0],argv[1],1);execute(argv[0],argv[1],0);signal_exit();
    threads(0);threads(1);threads(2);
    pthread_ok(pthread_cond_destroy(&ready));pthread_ok(pthread_mutex_destroy(&gate));pthread_ok(pthread_mutex_destroy(&counter_lock));
    printf("{\"checks\":%d,\"result\":\"OK\",\"compound_atomic_counter\":1,\"atomic_rmw_counter\":2,\"mutex_counter\":2000}\n",checks);
    return 0;
}
