"""Actual data/stream/lease checks on an owned Unix-socket-only Redis server.

Persistence is deliberately disabled: no durability/failover claim. Imports the
existing bounded RESP2 fixture client rather than using ambient localhost access.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'architecture/examples'))
from redis_rate_contract import Client


def main(server):
    passed=[]
    def check(name,truth):
        assert truth,name
        passed.append(name);print('PASS',name)
    with tempfile.TemporaryDirectory(prefix='redis-data-lab-') as folder:
        root=Path(folder);sock=root/'owned.sock'
        with (root/'log').open('w') as log:
            proc=subprocess.Popen([server,'--port','0','--unixsocket',str(sock),'--unixsocketperm','700','--save','','--appendonly','no','--dir',str(root),'--loglevel','warning'],stdout=log,stderr=subprocess.STDOUT)
            try:
                end=time.monotonic()+10
                while True:
                    if proc.poll() is not None:raise RuntimeError((root/'log').read_text())
                    if sock.exists():
                        try:
                            with Client(sock) as c:
                                if c.call('PING')=='PONG':break
                        except (ConnectionRefusedError,FileNotFoundError):pass
                    if time.monotonic()>end:raise TimeoutError('owned Redis startup')
                    time.sleep(.01)
                with Client(sock) as c:
                    info=c.call('INFO','server');version=next(x.split(':',1)[1] for x in info.splitlines() if x.startswith('redis_version:'))
                    c.call('SET','text','0');check('falsey-looking stored value is distinct from missing key',c.call('GET','text')=='0' and c.call('GET','missing') is None)
                    c.call('HSET','person','name','Alice','age','30');check('hash integer increment changes selected field',c.call('HINCRBY','person','age',1)==31 and c.call('HGET','person','name')=='Alice')
                    c.call('LPUSH','queue','one','two');check('left-push and right-pop form FIFO for these values',c.call('RPOP','queue')=='one' and c.call('RPOP','queue')=='two')
                    c.call('SADD','tags','a','a','b');check('set deduplicates members',c.call('SCARD','tags')==2)
                    c.call('ZADD','scores',10,'first',5,'second');rank=c.call('ZREVRANK','scores','first')
                    check('top descending rank zero is a present rank',rank==0 and (rank+1 if rank is not None else None)==1)
                    check('missing sorted-set rank is null',c.call('ZREVRANK','scores','unknown') is None)
                    check('lease acquired with NX and expiry in one command',c.call('SET','lease','old-owner','NX','PX',500)=='OK')
                    check('second owner cannot acquire live lease',c.call('SET','lease','other','NX','PX',10000) is None)
                    deadline=time.monotonic()+2
                    while c.call('GET','lease') is not None:
                        if time.monotonic()>deadline:raise TimeoutError('lease did not expire')
                        time.sleep(.001)
                    check('expired lease permits new owner',c.call('SET','lease','new-owner','NX','PX',10000)=='OK')
                    release="if redis.call('GET',KEYS[1])==ARGV[1] then return redis.call('DEL',KEYS[1]) else return 0 end"
                    check('old owner cannot delete replacement lease',c.call('EVAL',release,1,'lease','old-owner')==0 and c.call('GET','lease')=='new-owner')
                    check('current owner can release its lease',c.call('EVAL',release,1,'lease','new-owner')==1)
                    check('publication without subscribers has zero current recipients',c.call('PUBLISH','updates','lost-before-subscribe')==0)
                    with Client(sock) as subscriber:
                        check('subscriber receives subscription acknowledgement',subscriber.call('SUBSCRIBE','updates')==['subscribe','updates',1])
                        check('live publication reaches current subscriber',c.call('PUBLISH','updates','live')==1 and subscriber.read()==['message','updates','live'])
                    eid=c.call('XADD','orders','1-0','operation','reserve-1');c.call('XGROUP','CREATE','orders','workers','0')
                    delivery=c.call('XREADGROUP','GROUP','workers','A','COUNT',1,'STREAMS','orders','>')
                    check('group delivery adds an unacknowledged pending entry',delivery[0][1][0][0]==eid and c.call('XPENDING','orders','workers')[0]==1)
                    c.call('INCR','effects')  # Simulate effect performed before lost acknowledgement.
                    claimed=c.call('XAUTOCLAIM','orders','workers','B',0,'0-0','COUNT',1)
                    check('another consumer can reclaim same unacknowledged entry',claimed[1][0][0]==eid)
                    c.call('INCR','effects')
                    check('redelivery can duplicate effect without business receipt',c.call('GET','effects')=='2')
                    check('acknowledgement removes pending delivery after processing',c.call('XACK','orders','workers',eid)==1 and c.call('XPENDING','orders','workers')[0]==0)
                    check('acknowledgement does not delete stream history',c.call('XLEN','orders')==1)
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    try:proc.wait(timeout=5)
                    except subprocess.TimeoutExpired:proc.kill();proc.wait(timeout=5)
    print(json.dumps({'checks':len(passed),'passed':passed,'Redis':version,'scope':'Owned Redis-only build, Unix socket, persistence disabled. Actual data structures, real lease expiry/token-checked release, PubSub and stream pending/reclaim/ack; simulated effect counter demonstrates duplicate execution. No distributed fencing, broker durability, HA, external business transaction or performance claim.'},indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--redis-server',required=True);args=parser.parse_args();main(args.redis_server)
