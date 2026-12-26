"""Actual Redis-only contract on an owned temporary Unix socket, no TCP.

Usage: python3 redis_rate_contract.py --redis-server /path/to/redis-server
RESP2 fixture client deliberately has no authentication/TLS or production pool.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import socket
import subprocess
import tempfile
import time


class RedisError(Exception):pass


class Client:
    def __init__(self,path):
        self.sock=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
        self.sock.settimeout(4);self.sock.connect(str(path));self.stream=self.sock.makefile('rb')
    def close(self):self.stream.close();self.sock.close()
    def __enter__(self):return self
    def __exit__(self,*exc):self.close()
    def call(self,*args):
        data=[str(x).encode() for x in args]
        self.sock.sendall(b'*'+str(len(data)).encode()+b'\r\n'+b''.join(b'$'+str(len(x)).encode()+b'\r\n'+x+b'\r\n' for x in data))
        return self.read()
    def read(self):
        line=self.stream.readline()
        if not line:raise EOFError('Redis disconnected')
        kind,payload=line[:1],line[1:-2]
        if kind==b'+':return payload.decode()
        if kind==b'-':raise RedisError(payload.decode())
        if kind==b':':return int(payload)
        if kind==b'$':
            size=int(payload)
            if size==-1:return None
            data=self.stream.read(size);assert self.stream.read(2)==b'\r\n';return data.decode()
        if kind==b'*':return [self.read() for _ in range(int(payload))]
        raise ValueError('unsupported fixture RESP2 type')


def main(server):
    script=Path(__file__).with_name('token_bucket.lua').read_text();passed=[]
    def verify(name,condition):
        if not condition:raise AssertionError(name)
        passed.append(name);print('PASS',name)
    with tempfile.TemporaryDirectory(prefix='tech-redis-rate-') as directory:
        root=Path(directory);path=root/'redis.sock'
        with (root/'server.log').open('w') as output:
            process=subprocess.Popen([server,'--port','0','--unixsocket',str(path),'--unixsocketperm','700',
                '--save','','--appendonly','no','--dir',str(root),'--loglevel','warning'],stdout=output,stderr=subprocess.STDOUT)
            try:
                end=time.monotonic()+10
                while True:
                    if process.poll() is not None:raise RuntimeError((root/'server.log').read_text())
                    try:
                        with Client(path) as c:
                            if c.call('PING')=='PONG':break
                    except (FileNotFoundError,ConnectionRefusedError):pass
                    if time.monotonic()>end:raise TimeoutError('owned Redis startup')
                    time.sleep(.01)
                with Client(path) as c:
                    info=c.call('INFO','server');version=next(x.split(':',1)[1] for x in info.splitlines() if x.startswith('redis_version:'))
                    def bucket(key,rate,capacity,cost):return c.call('EVAL',script,1,key,rate,capacity,cost)
                    a=bucket('fraction',.25,2,1);b=bucket('fraction',.25,2,1);d=bucket('fraction',.25,2,1)
                    verify('bucket admits burst then denies',a[0]==b[0]==1 and d[0]==0)
                    verify('RESP2 decimal strings retain fractional wait',isinstance(d[2],str) and 3<float(d[2])<=4)
                    verify('RESP2 bare Lua numbers truncate fractions',c.call('EVAL','return {0.5, 1.75}',0)==[0,1])
                    verify('idle expiry covers full refill horizon',c.call('PTTL','fraction')>7000)
                    try:bucket('invalid',1,2,3)
                    except RedisError:pass
                    else:raise AssertionError('invalid cost accepted')
                    verify('impossible cost rejects before creating state',c.call('EXISTS','invalid')==0)
                    try:bucket('notfinite','nan',2,1)
                    except RedisError:pass
                    else:raise AssertionError('NaN accepted')
                    verify('nonfinite policy rejects before creating state',c.call('EXISTS','notfinite')==0)
                    verify('weighted cost consumes several units',bucket('weighted',1,10,6)[0]==1 and bucket('weighted',1,10,6)[0]==0)
                    try:bucket('weighted',2,10,1)
                    except RedisError:pass
                    else:raise AssertionError('silent policy change')
                    verify('stored policy change is rejected',c.call('HGET','weighted','rate')=='1')
                    c.call('HSET','corrupt','tokens','bad','last','0','rate','1','capacity','2')
                    try:bucket('corrupt',1,2,1)
                    except RedisError:pass
                    else:raise AssertionError('corrupt state accepted')
                    verify('corrupt existing state is not reset to full',c.call('HGET','corrupt','tokens')=='bad')
                    # Store future last-time to simulate a backwards clock relative to state.
                    stamp=c.call('TIME');future=int(stamp[0])+60
                    c.call('HSET','clock','tokens','0','last',future,'rate','1','capacity','2')
                    frozen=bucket('clock',1,2,1)
                    verify('backwards time freezes refill without negative tokens',frozen[0]==0 and float(frozen[1])==0)
                    def concurrent(_):
                        with Client(path) as own:return own.call('EVAL',script,1,'concurrent',.001,25,1)[0]
                    with ThreadPoolExecutor(max_workers=16) as pool:admitted=list(pool.map(concurrent,range(80)))
                    verify('atomic concurrent admission preserves finite burst',sum(admitted)==25)
                    c.call('SET','racy',0)
                    with Client(path) as c2:
                        first=c.call('GET','racy');second=c2.call('GET','racy')
                        granted=int(first)<1 and int(second)<1
                        c.call('SET','racy',int(first)+1);c2.call('SET','racy',int(second)+1)
                    verify('separate read/check/write loses an admission',granted and c.call('GET','racy')=='1')
                    try:c.call('EVAL',"redis.call('SET',KEYS[1],'written'); return redis.call('NOT_A_COMMAND')",1,'partial')
                    except RedisError:pass
                    else:raise AssertionError('script should error')
                    verify('script error does not roll back earlier writes',c.call('GET','partial')=='written')
                    bucket('repeat',.001,5,1);bucket('repeat',.001,5,1)
                    verify('repeating an admission consumes again without a receipt',float(c.call('HGET','repeat','tokens'))<3.1)
                    bucket('evicted',.001,2,2);c.call('DEL','evicted')
                    verify('lost state restores burst and weakens historical accounting',bucket('evicted',.001,2,2)[0]==1)
                    bucket('expiry',20,1,1)
                    end=time.monotonic()+3
                    while c.call('EXISTS','expiry'):
                        if time.monotonic()>end:raise TimeoutError('idle expiry')
                        time.sleep(.02)
                    verify('idle expired key can safely start full after refill time',bucket('expiry',20,1,1)[0]==1)
                    c.call('SHUTDOWN','NOSAVE')
            except EOFError:
                # SHUTDOWN closes its connection without a RESP reply.
                if len(passed)!=16:raise
            finally:
                if process.poll() is None:
                    process.terminate()
                try:process.wait(timeout=5)
                except subprocess.TimeoutExpired:process.kill();process.wait(timeout=5)
    print(json.dumps({'Redis':version,'checks':len(passed),'passed':passed,'cleanup':'owned Unix-socket-only process stopped and temporary directory removed'},indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--redis-server',required=True)
    main(parser.parse_args().redis_server)
