"""Actual Redis caching boundaries; owned Unix socket only, no TCP or persistence."""
import argparse,json,subprocess,tempfile,time
from pathlib import Path
from redis_rate_contract import Client as RESPClient,RedisError

class Client(RESPClient):
    def read(self):
        # RESP2 null arrays (aborted EXEC) differ from empty successful arrays.
        if self.stream.peek(1)[:1] == b'*':
            size=int(self.stream.readline()[1:-2])
            return None if size == -1 else [self.read() for _ in range(size)]
        return super().read()

PUBLISH="""if redis.call('GET',KEYS[1]) ~= ARGV[1] then return 0 end
redis.call('SET',KEYS[2],ARGV[2],'PX',ARGV[3]); return 1"""
RELEASE="""if redis.call('GET',KEYS[1]) == ARGV[1] then return redis.call('DEL',KEYS[1]) end;return 0"""

def main(server):
    checks=[]
    def check(name,condition):
        if not condition:raise AssertionError(name)
        checks.append(name)
    def wait_missing(client,key):
        end=time.monotonic()+2
        while client.call('EXISTS',key):
            if time.monotonic()>end:raise TimeoutError('fixture key did not expire')
            time.sleep(.005)
    with tempfile.TemporaryDirectory(prefix='tech-cache-redis-') as directory:
        root=Path(directory);sock=root/'redis.sock'
        with (root/'server.log').open('w') as log:
            process=subprocess.Popen([server,'--port','0','--unixsocket',str(sock),'--unixsocketperm','700','--save','','--appendonly','no','--dir',str(root),'--loglevel','warning'],stdout=log,stderr=subprocess.STDOUT)
            try:
                deadline=time.monotonic()+8
                while True:
                    if process.poll() is not None:raise RuntimeError((root/'server.log').read_text())
                    try:
                        with Client(sock) as c:
                            if c.call('PING')=='PONG':break
                    except (FileNotFoundError,ConnectionRefusedError):pass
                    if time.monotonic()>deadline:raise TimeoutError('Redis startup')
                    time.sleep(.01)
                with Client(sock) as c,Client(sock) as other:
                    c.call('SET','zero','0');c.call('SET','negative','null')
                    check('missing differs from serialized zero and null',c.call('GET','missing') is None and c.call('GET','zero')=='0' and c.call('GET','negative')=='null')
                    c.call('SET','ttl','a','PX',60000);c.call('SET','ttl','b');check('plain SET overwrite removes prior expiry',c.call('PTTL','ttl')==-1)
                    c.call('SET','ttl','a','PX',60000);c.call('SET','ttl','b','KEEPTTL');check('KEEPTTL preserves a finite remaining lifetime',0<c.call('PTTL','ttl')<=60000)
                    c.call('SET','expire-zero','value');c.call('EXPIRE','expire-zero',0);check('EXPIRE zero deletes rather than means eternal',c.call('GET','expire-zero') is None)
                    c.call('SET','short','a','PX',40);wait_missing(c,'short');check('expired value is not returned',c.call('GET','short') is None)
                    c.call('SET','revision','1');c.call('WATCH','revision');c.call('GET','revision');other.call('SET','revision','2');c.call('MULTI');c.call('SET','revision','old');reply=c.call('EXEC')
                    check('WATCH rejects transaction after concurrent watched change',reply is None and c.call('GET','revision')=='2')
                    c.call('SET','{doc}:epoch','new');c.call('DEL','{doc}:value')
                    check('atomic generation check refuses old cache fill',c.call('EVAL',PUBLISH,2,'{doc}:epoch','{doc}:value','old','stale',60000)==0 and c.call('GET','{doc}:value') is None)
                    c.call('DEL','{doc}:epoch')
                    check('missing generation marker fails closed',c.call('EVAL',PUBLISH,2,'{doc}:epoch','{doc}:value','old','stale',60000)==0)
                    # Two requests sent in one network write; a pipeline is not rollback semantics.
                    c.call('SET','bad','not-a-number')
                    c.sock.sendall(b'*2\r\n$4\r\nINCR\r\n$3\r\nbad\r\n*3\r\n$3\r\nSET\r\n$5\r\nafter\r\n$3\r\nyes\r\n')
                    error=False
                    try:c.read()
                    except RedisError:error=True
                    following=c.read();check('pipeline command error does not undo a later command',error and following=='OK' and c.call('GET','after')=='yes')
                    c.call('SET','lease','owner-a','NX','PX',40);wait_missing(c,'lease');other.call('SET','lease','owner-b','NX','PX',60000)
                    c.call('SET','unfenced-value','old-owner-write')
                    check('expired lease does not fence owner at another write key',c.call('GET','unfenced-value')=='old-owner-write' and c.call('GET','lease')=='owner-b')
                    check('compare-and-delete release preserves new owner',c.call('EVAL',RELEASE,1,'lease','owner-a')==0 and c.call('GET','lease')=='owner-b')
                    c.call('HSET','object','name','Alice','count','2');c.call('HINCRBY','object','count',1)
                    check('hash field mutation preserves other fields',c.call('HGET','object','name')=='Alice' and c.call('HGET','object','count')=='3')
                    def stats():return dict(line.split(':',1) for line in c.call('INFO','stats').splitlines() if ':' in line and not line.startswith('#'))
                    before=stats();c.call('GET','zero');c.call('GET','definitely-absent');after=stats()
                    check('INFO hit/miss deltas reflect these owned lookups',int(after['keyspace_hits'])-int(before['keyspace_hits'])==1 and int(after['keyspace_misses'])-int(before['keyspace_misses'])==1)
                    version=next(line.split(':',1)[1] for line in c.call('INFO','server').splitlines() if line.startswith('redis_version:'))
            finally:
                if process.poll() is None:process.terminate()
                process.wait(timeout=5)
    print(json.dumps({'checks':len(checks),'passed':checks,'redis':version,'scope':'Actual private Redis Unix-socket server,TCP and persistence disabled,data removed. Protocol/pipeline,expiry,WATCH,Lua publication/release and lease counterexamples only;no Redis Cluster,replication,HA,TLS,production pool,distributed database fencing or benchmark.'},indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--redis-server',required=True);main(p.parse_args().redis_server)
