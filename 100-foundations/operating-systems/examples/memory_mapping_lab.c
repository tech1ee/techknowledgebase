#define _DEFAULT_SOURCE 1
#define _DARWIN_C_SOURCE 1
#define _POSIX_C_SOURCE 200809L
/* Small owned mappings only. No pressure generation,cache dropping or policy tuning. */
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

static int checks;
static void check(int yes,const char *name){if(!yes){fprintf(stderr,"FAIL:%s errno=%d\n",name,errno);exit(2);}checks++;}
int main(int argc,char **argv){
    if(argc!=2){fprintf(stderr,"pass a new file path in an owned directory\n");return 2;}
    long configured=sysconf(_SC_PAGESIZE);check(configured>0,"runtime page size obtained");
    size_t page=(size_t)configured;check((page&(page-1))==0,"observed page size is a power of two");
    check(page<=1024*1024,"fixture's page size budget");size_t length=page*3;
    int fd=open(argv[1],O_RDWR|O_CREAT|O_EXCL,0600);check(fd>=0,"exclusive owned file created");
    check(ftruncate(fd,(off_t)length)==0,"small backing file sized");
    unsigned char *a=mmap(NULL,length,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);check(a!=MAP_FAILED,"first shared view mapped");
    unsigned char *b=mmap(NULL,length,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);check(b!=MAP_FAILED,"second shared view mapped");
    unsigned char *private=mmap(NULL,length,PROT_READ|PROT_WRITE,MAP_PRIVATE,fd,0);check(private!=MAP_FAILED,"private view mapped");
    check(a!=b&&a!=private&&b!=private,"views occupy distinct virtual addresses");
    a[0]='A';check(b[0]=='A',"shared alias sees shared update");
    unsigned char value=0;check(pread(fd,&value,1,0)==1&&value=='A',"file interface sees cached shared update");
    private[0]='P';check(private[0]=='P',"private modification visible in its own view");
    check(a[0]=='A'&&b[0]=='A',"private modification does not update shared views");
    check(pread(fd,&value,1,0)==1&&value=='A',"private modification does not update backing file");
    check(msync(a,length,MS_SYNC)==0,"owned shared mapping synchronization completed");
    check(fsync(fd)==0,"owned file synchronization completed");
    check(mprotect(b,page,PROT_NONE)==0,"one view's first page protected");
    check(a[0]=='A',"other view of same object remains readable");
    pid_t child=fork();check(child>=0,"owned protection child created");
    if(child==0){
        struct rlimit no_core={0,0};if(setrlimit(RLIMIT_CORE,&no_core)!=0)_exit(125);
        struct sigaction action={0};action.sa_handler=SIG_DFL;sigemptyset(&action.sa_mask);
        if(sigaction(SIGSEGV,&action,NULL)!=0||sigaction(SIGBUS,&action,NULL)!=0)_exit(126);
        volatile unsigned char *protected_address=b;
        unsigned char forbidden=*protected_address;_exit(forbidden==0?0:1);
    }
    int status;pid_t found;do{found=waitpid(child,&status,0);}while(found<0&&errno==EINTR);
    check(found==child,"exact protection child reaped");
    check(WIFSIGNALED(status),"protected child access terminated by signal");
    int fault_signal=WIFSIGNALED(status)?WTERMSIG(status):0;
    check(fault_signal==SIGSEGV||fault_signal==SIGBUS,"observed protection exception is SIGSEGV or SIGBUS");
    check(mprotect(b,page,PROT_READ|PROT_WRITE)==0,"owned view permissions restored");
    check(b[0]=='A',"restored view still reads shared content");
    check(munmap(private,length)==0,"private view unmapped");
    check(munmap(a,length)==0,"first shared view unmapped");
    check(munmap(b,length)==0,"second shared view unmapped");
    check(close(fd)==0,"owned backing descriptor closed");

    struct rusage before,after;check(getrusage(RUSAGE_SELF,&before)==0,"self resource counters read before");
    unsigned char *anonymous=mmap(NULL,page*4,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    check(anonymous!=MAP_FAILED,"small anonymous mapping created");
    for(size_t i=0;i<4;i++)anonymous[i*page]=(unsigned char)(i+1);
    check(anonymous[0]==1&&anonymous[page]==2&&anonymous[2*page]==3&&anonymous[3*page]==4,"written anonymous offsets retain values");
    check(getrusage(RUSAGE_SELF,&after)==0,"self resource counters read after");
    check(munmap(anonymous,page*4)==0,"anonymous mapping unmapped");
    printf("{\"checks\":%d,\"page_size\":%zu,\"shared_private_bytes_per_view\":%zu,\"anonymous_bytes\":%zu,\"protection_signal\":%d,\"minor_fault_delta\":%ld,\"major_fault_delta\":%ld}\n",checks,page,length,page*4,fault_signal,after.ru_minflt-before.ru_minflt,after.ru_majflt-before.ru_majflt);
    return 0;
}
