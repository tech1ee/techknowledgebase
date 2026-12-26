"""Owned POSIX observations:short reads,shared offsets,buffering and execution.

Run with CPython on macOS/Linux. Observed timings are not benchmarks. No shared
process is inspected/signalled,settings changed or persistent files retained.
"""
import io
import json
import os
from pathlib import Path
import platform
import queue
import subprocess
import sys
import tempfile
import threading
import time


class CountingRaw(io.RawIOBase):
    def __init__(self,fd):self.fd=fd;self.read_calls=0;super().__init__()
    def readable(self):return True
    def readinto(self,buffer):
        self.read_calls+=1
        data=os.read(self.fd,len(buffer));buffer[:len(data)]=data
        return len(data)
    def close(self):
        if not self.closed:os.close(self.fd)
        super().close()


def run():
    checks=[];observations={}
    def check(name,value):
        if not value:raise AssertionError(name)
        checks.append(name)
    with tempfile.TemporaryDirectory(prefix='tech-os-boundary-') as owned:
        path=Path(owned)/'owned.bin';payload=bytes(range(64));path.write_bytes(payload)
        fd=os.open(path,os.O_RDONLY);alias=None
        try:
            alias=os.dup(fd)
            check('dup returns a distinct descriptor',alias!=fd)
            check('first read returns first bytes',os.read(fd,2)==payload[:2])
            check('duplicate shares current offset',os.read(alias,3)==payload[2:5])
            check('original sees offset advanced by duplicate',os.lseek(fd,0,os.SEEK_CUR)==5)
            os.lseek(alias,0,os.SEEK_SET)
            check('seek through duplicate affects original',os.read(fd,1)==payload[:1])
        finally:
            if alias is not None:os.close(alias)
            os.close(fd)
        reader,writer=os.pipe()
        try:
            check('owned pipe writes three bytes',os.write(writer,b'abc')==3)
            os.close(writer);writer=None
            check('read can return less than requested',os.read(reader,4096)==b'abc')
            check('pipe EOF follows last writer close',os.read(reader,4096)==b'')
        finally:
            os.close(reader)
            if writer is not None:os.close(writer)
        with CountingRaw(os.open(path,os.O_RDONLY)) as raw:
            unbuffered=bytearray()
            while True:
                buf=bytearray(1);n=raw.readinto(buf)
                if n==0:break
                unbuffered.extend(buf[:n])
            unbuffered_calls=raw.read_calls
        raw=CountingRaw(os.open(path,os.O_RDONLY))
        with io.BufferedReader(raw,buffer_size=8) as buffered:
            result=bytearray()
            while True:
                b=buffered.read(1)
                if not b:break
                result.extend(b)
            buffered_calls=raw.read_calls
        check('buffering preserves all bytes',bytes(unbuffered)==bytes(result)==payload)
        check('buffering reduces our os.read invocations',buffered_calls<unbuffered_calls)
        observations['buffering']={'application_one_byte_reads':len(payload)+1,
            'unbuffered_os_read_calls':unbuffered_calls,'buffered_os_read_calls':buffered_calls,
            'scope':'instrumented wrapper invokes os.read;no kernel trace or timing/speedup claim'}
        target=Path(owned)/'written.bin'
        with open(target,'wb') as output:
            output.write(payload);output.flush();os.fsync(output.fileno())
            check('flush then fsync completed on owned file',target.read_bytes()==payload)
        worker_code='import json,os,time; c=time.process_time(); w=time.monotonic(); time.sleep(0.05); print(json.dumps({"pid":os.getpid(),"parent":os.getppid(),"wall":time.monotonic()-w,"cpu":time.process_time()-c}))'
        child=subprocess.Popen([sys.executable,'-c',worker_code],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        try:
            output,errors=child.communicate(timeout=5)
            check('owned child exits successfully',child.returncode==0 and not errors)
            value=json.loads(output)
            check('child has a different PID',value['pid']!=os.getpid())
            check('parent relationship matches owner',value['parent']==os.getpid())
            check('child elapsed clocks are nonnegative',value['wall']>=0 and value['cpu']>=0)
            observations['owned_child']=value
        finally:
            if child.poll() is None:
                child.terminate()
                try:child.communicate(timeout=2)
                except subprocess.TimeoutExpired:child.kill();child.communicate(timeout=2)
        release=threading.Event();ready=threading.Barrier(3);ids=queue.Queue();workers=[]
        def worker():
            ids.put((os.getpid(),threading.get_native_id()))
            try:ready.wait(timeout=3);release.wait(timeout=3)
            except threading.BrokenBarrierError:pass
        try:
            for _ in range(2):
                thread=threading.Thread(target=worker);workers.append(thread);thread.start()
            ready.wait(timeout=3)
            observed=[ids.get(timeout=1),ids.get(timeout=1)]
            check('live threads share owner PID',all(x[0]==os.getpid() for x in observed))
            check('simultaneously live native thread IDs differ',len({x[1] for x in observed})==2)
            check('worker thread IDs differ from main',all(x[1]!=threading.get_native_id() for x in observed))
            observations['live_thread_identifiers']=observed
        finally:
            release.set()
            for thread in workers:thread.join(timeout=4)
        check('owned workers joined',all(not x.is_alive() for x in workers))
    check('owned fixture directory removed',not Path(owned).exists())
    return {'runtime':sys.version,'platform':platform.platform(),'checks':len(checks),'passed':checks,
            'observations':observations,'cleanup':'Owned child reaped,threads joined,descriptors closed and temporary directory removed. No other processes/settings/services touched.',
            'limits':'Native POSIX/CPython observations,not Linux internals,hardware counters,scheduler fairness,crash durability or a performance benchmark.'}

if __name__=='__main__':print(json.dumps(run(),indent=2))
