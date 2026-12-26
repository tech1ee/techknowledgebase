"""CPU-only single-server scheduling and a declared priority-inversion fixture.

Integer time units,known bursts,no I/O/switch cost/no kernel or EEVDF emulation.
"""
from collections import deque
from dataclasses import dataclass


@dataclass(frozen=True)
class Job:
    name:str
    arrival:int
    burst:int


def nonnegative(value,label):
    if type(value) is not int or value<0:raise ValueError(label+' must be a nonnegative integer')
    return value


def simulate(jobs,policy,*,quantum=None):
    if policy not in ('FCFS','SJF','RR'):raise ValueError('FCFS/SJF/RR required')
    if policy=='RR':
        if type(quantum) is not int or quantum<=0:raise ValueError('positive integer quantum required')
    elif quantum is not None:raise ValueError('quantum applies only to RR')
    items=list(jobs);names=set()
    for job in items:
        if not isinstance(job,Job)or not isinstance(job.name,str)or not job.name:raise ValueError('named Job required')
        nonnegative(job.arrival,'arrival');nonnegative(job.burst,'burst')
        if job.burst==0 or job.name in names:raise ValueError('positive bursts and unique names required')
        names.add(job.name)
    pending=deque(sorted(enumerate(items),key=lambda pair:(pair[1].arrival,pair[0])))
    ready=[];remaining={j.name:j.burst for j in items};first={};complete={};segments=[];now=0
    def admit():
        while pending and pending[0][1].arrival<=now:ready.append(pending.popleft())
    while pending or ready:
        if not ready:now=max(now,pending[0][1].arrival)
        admit()
        index=min(range(len(ready)),key=lambda i:(ready[i][1].burst,ready[i][1].arrival,ready[i][0]))if policy=='SJF'else 0
        original_index,job=ready.pop(index);first.setdefault(job.name,now)
        duration=min(quantum,remaining[job.name])if policy=='RR'else remaining[job.name]
        segments.append((job.name,now,now+duration));now+=duration;remaining[job.name]-=duration
        # Explicit boundary rule:arrivals at slice end precede the preempted job.
        admit()
        if remaining[job.name]:ready.append((original_index,job))
        else:complete[job.name]=now
    metrics={j.name:{'first':first[j.name],'completion':complete[j.name],
        'response':first[j.name]-j.arrival,'turnaround':complete[j.name]-j.arrival,
        'waiting':complete[j.name]-j.arrival-j.burst}for j in items}
    return {'segments':segments,'metrics':metrics,'finish':now,
            'busy':sum(j.burst for j in items),
            'mean_waiting':sum(x['waiting']for x in metrics.values())/len(items)if items else 0}


def inversion(*,inherit=False,medium_work=3):
    """Low already holds the lock;High blocks at0,Medium is runnable.

    Low needs1CPUunit to release,High needs1after acquiring,Medium has caller's
    finite workload. Strict priorities High3/Medium2/Low1,no other interference.
    One lock/no chains/deadlines/OSPI APIs. Inheritance affects only runnable Low.
    """
    if type(inherit)is not bool:raise ValueError('boolean inheritance required')
    nonnegative(medium_work,'medium work')
    remaining={'Low':1,'Medium':medium_work,'High':1};base={'Low':1,'Medium':2,'High':3}
    lock_held=True;now=0;segments=[];released=None;high_started=None
    while any(remaining.values()):
        ready=[name for name in remaining if remaining[name]and(name!='High'or not lock_held)]
        effective=dict(base)
        if inherit and lock_held:effective['Low']=base['High']
        selected=max(ready,key=effective.get);duration=remaining[selected]
        if selected=='High':high_started=now
        segments.append((selected,now,now+duration));now+=duration;remaining[selected]=0
        if selected=='Low':lock_held=False;released=now
    return {'segments':segments,'release':released,'high_wait':high_started,'finish':now}


if __name__=='__main__':
    import json
    jobs=[Job('A',0,24),Job('B',0,3),Job('C',0,3)]
    print(json.dumps({p:simulate(jobs,p,**({'quantum':4}if p=='RR'else{}))for p in ('FCFS','SJF','RR')},indent=2))
