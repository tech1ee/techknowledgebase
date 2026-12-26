"""Declared address/replacement models,not live MMU or Linux reclaim emulators."""
from collections import OrderedDict,deque


def integer(value,name):
    if type(value) is not int or value<0:raise ValueError(name+' must be a nonnegative integer')
    return value


def page_size(value):
    integer(value,'page size')
    if value==0 or value&(value-1):raise ValueError('power-of-two page size required')
    return value


def split(address,size):
    return divmod(integer(address,'address'),page_size(size))


class MissingMapping(Exception):pass
class ProtectionFault(Exception):pass


class AddressSpace:
    """Finite declared mappings,read/write permission checks;no faults serviced."""
    def __init__(self,size):self.size=page_size(size);self.entries={}
    def map(self,vpn,frame,*,writable=False):
        integer(vpn,'virtual page');integer(frame,'frame')
        if type(writable) is not bool:raise ValueError('boolean writable required')
        if vpn in self.entries:raise ValueError('explicit unmap required before replacement')
        self.entries[vpn]=(frame,writable)
    def translate(self,address,*,write=False):
        if type(write) is not bool:raise ValueError('boolean write required')
        vpn,offset=split(address,self.size)
        if vpn not in self.entries:raise MissingMapping(vpn)
        frame,writable=self.entries[vpn]
        if write and not writable:raise ProtectionFault(vpn)
        return frame*self.size+offset


def radix_table_pages(vpns,*,levels=4,index_bits=9):
    """One allocated root plus needed lower tables,all leaves same modeled size.

    Default resembles a four-level512-way tree,not actual kernel allocation.
    No huge-leaf mixtures,kernel mappings,sharing,canonical addresses or TLB.
    """
    if type(levels) is not int or not 1<=levels<=5:raise ValueError('1..5 levels required')
    if type(index_bits) is not int or not 1<=index_bits<=12:raise ValueError('1..12 index bits required')
    pages=set(vpns)
    for vpn in pages:
        integer(vpn,'virtual page')
        if vpn>=1<<(levels*index_bits):raise ValueError('virtual page outside declared tree')
    return 1+sum(len({v>>((levels-depth)*index_bits) for v in pages}) for depth in range(1,levels))


def faults(references,capacity,policy):
    """Unit-sized page reference trace with initially empty cache.

    OPT knows the entire future trace;FIFO/LRU are textbook policies. This is
    not LinuxMGLRU,swap or a CPU TLB model. No latency is assigned to a miss.
    """
    if type(capacity) is not int or capacity<1:raise ValueError('positive integer capacity required')
    if policy not in ('FIFO','LRU','OPT'):raise ValueError('FIFO/LRU/OPT required')
    trace=tuple(references)
    for value in trace:integer(value,'reference')
    resident=OrderedDict();queue=deque();misses=0
    for i,value in enumerate(trace):
        if value in resident:
            if policy=='LRU':resident.move_to_end(value)
            continue
        misses+=1
        if len(resident)==capacity:
            if policy=='FIFO':victim=queue.popleft()
            elif policy=='LRU':victim=next(iter(resident))
            else:
                future=trace[i+1:]
                victim=max(resident,key=lambda p:future.index(p) if p in future else float('inf'))
            del resident[victim]
        resident[value]=None
        if policy=='FIFO':queue.append(value)
    return misses


def working_set(references,window):
    """Last window references,not a time-based OS working-set measurement."""
    if type(window) is not int or window<1:raise ValueError('positive reference window required')
    trace=tuple(references)
    for value in trace:integer(value,'reference')
    return frozenset(trace[-window:])
