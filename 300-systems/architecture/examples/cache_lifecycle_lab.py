"""Bounded single-event-loop cache. No distributed lock or cross-store consistency."""
import asyncio,math,json
from collections import OrderedDict
from dataclasses import dataclass

class Busy(Exception):pass
class Superseded(Exception):pass

@dataclass(frozen=True)
class Entry:
    value: object
    fresh_until: float
    stale_until: float
    generation: int

def nonnegative(value):
    if type(value) not in (int,float) or not math.isfinite(value) or value<0:raise ValueError('finite nonnegative duration required')
    return value

class Cache:
    def __init__(self,clock,*,max_loads=2,load_timeout=5):
        if type(max_loads) is not int or max_loads<=0:raise ValueError('positive load limit required')
        if nonnegative(load_timeout)==0:raise ValueError('positive timeout required')
        self.clock=clock;self.max_loads=max_loads;self.load_timeout=load_timeout
        self.entries={};self.generations={};self.tasks={};self.failures=[];self.closed=False
    def invalidate(self,key):
        self.generations[key]=self.generations.get(key,0)+1;self.entries.pop(key,None)
    async def _load(self,key,generation,loader,ttl,stale):
        async with asyncio.timeout(self.load_timeout):value=await loader()
        if self.generations.get(key,0)!=generation:raise Superseded('invalidated while loading')
        now=self.clock();self.entries[key]=Entry(value,now+ttl,now+ttl+stale,generation)
        return value
    def _start(self,key,loader,ttl,stale):
        generation=self.generations.get(key,0);identity=(key,generation)
        if identity in self.tasks:return self.tasks[identity]
        if len(self.tasks)>=self.max_loads:raise Busy('origin load budget exhausted')
        task=asyncio.create_task(self._load(key,generation,loader,ttl,stale));self.tasks[identity]=task
        def completed(done):
            if self.tasks.get(identity) is done:self.tasks.pop(identity)
            if not done.cancelled():
                error=done.exception() # Observe background exceptions; no secret-bearing message logging.
                if error is not None:self.failures.append(type(error).__name__)
        task.add_done_callback(completed);return task
    async def get(self,key,loader,*,ttl,stale=0,allow_stale=True):
        if self.closed:raise RuntimeError('cache closed')
        ttl=nonnegative(ttl);stale=nonnegative(stale);now=self.clock();entry=self.entries.get(key)
        if entry is not None and now<entry.fresh_until:return entry.value
        if entry is not None and allow_stale and now<entry.stale_until:
            try:self._start(key,loader,ttl,stale)
            except Busy:pass # Valid stale response stays bounded by the original hard deadline.
            return entry.value
        return await asyncio.shield(self._start(key,loader,ttl,stale))
    async def close(self):
        self.closed=True;tasks=list(self.tasks.values())
        for task in tasks:task.cancel()
        await asyncio.gather(*tasks,return_exceptions=True)

def scoped_key(tenant,principal,resource,locale,permission_epoch,representation):
    return json.dumps([tenant,principal,resource,locale,permission_epoch,representation],separators=(',',':'))

def bounded_jitter(base,fraction,sample):
    base=nonnegative(base);fraction=nonnegative(fraction);sample=nonnegative(sample)
    if base==0 or fraction>=1 or sample>1:raise ValueError('positive base, fraction<1, sample<=1 required')
    return base*(1-fraction*sample) # Never exceeds the chosen maximum freshness interval.

def misses(trace,capacity,policy):
    if type(capacity) is not int or capacity<=0 or policy not in ('lru','fifo'):raise ValueError('valid capacity/policy required')
    order=OrderedDict();count=0
    for item in trace:
        if item in order:
            if policy=='lru':order.move_to_end(item)
        else:
            count+=1
            if len(order)==capacity:order.popitem(last=False)
            order[item]=None
    return count
