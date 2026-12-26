"""Closed-set operations and half-open resource contracts use different predicates."""
import heapq


def check_rows(rows, *, canonical=False, positive=False, mutable=False):
    if not isinstance(rows,(list,tuple)) or (mutable and type(rows) is not list):
        raise TypeError('resident interval collection required')
    previous_end=None
    for row in rows:
        if not isinstance(row,(list,tuple)) or len(row)!=2:
            raise ValueError('each interval requires exactly two endpoints')
        if mutable and type(row) is not list:
            raise TypeError('owned mutable rows required')
        start,end=row
        if type(start)is not int or type(end)is not int:
            raise TypeError('integer coordinates required')
        if start>end or (positive and start==end):
            raise ValueError('invalid endpoint order or empty activity')
        if canonical and previous_end is not None and previous_end>=start:
            raise ValueError('canonical closed rows must be sorted and strictly separated')
        previous_end=end


def overlaps(a,b, *, closed=True):
    check_rows([a,b])
    left,right=max(a[0],b[0]),min(a[1],b[1])
    return left<=right if closed else left<right


def merge_closed(rows):
    check_rows(rows)
    ordered=sorted((a,b)for a,b in rows)
    result=[]
    for start,end in ordered:
        if result and start<=result[-1][1]:
            result[-1][1]=max(result[-1][1],end)
        else:
            result.append([start,end])
    return result


def merge_half_open(rows, *, coalesce_touch=True):
    check_rows(rows)
    ordered=sorted((a,b)for a,b in rows if a<b)
    result=[]
    for start,end in ordered:
        join=result and (start<=result[-1][1] if coalesce_touch else start<result[-1][1])
        if join:result[-1][1]=max(result[-1][1],end)
        else:result.append([start,end])
    return result


def merge_in_place_owned(rows):
    """Consumes ordering/endpoints and returns row aliases; not a read-only adapter."""
    check_rows(rows,mutable=True)
    rows.sort(key=lambda row:row[0])
    result=[]
    for row in rows:
        if result and row[0]<=result[-1][1]:
            result[-1][1]=max(result[-1][1],row[1])
        else:result.append(row)
    return result


def insert_closed(rows,new):
    check_rows(rows,canonical=True)
    check_rows([new])
    start,end=new
    result=[];i=0
    while i<len(rows) and rows[i][1]<start:
        result.append(list(rows[i]));i+=1
    while i<len(rows) and rows[i][0]<=end:
        start=min(start,rows[i][0]);end=max(end,rows[i][1]);i+=1
    result.append([start,end])
    while i<len(rows):
        result.append(list(rows[i]));i+=1
    return result


def intervalIntersection(firstList,secondList):
    check_rows(firstList,canonical=True);check_rows(secondList,canonical=True)
    result=[];i=j=0
    while i<len(firstList) and j<len(secondList):
        a,b=firstList[i],secondList[j]
        start,end=max(a[0],b[0]),min(a[1],b[1])
        if start<=end:result.append([start,end])
        if a[1]<b[1]:i+=1
        else:j+=1
    return result


def allocate_rooms(rows, *, closed=False):
    """One immutable end per allocated room, including rooms currently idle.
    Empty half-open bookings get assignment -1. Closed singletons need a room.
    """
    check_rows(rows)
    ordered=sorted((a,b,i)for i,(a,b)in enumerate(rows)if closed or a<b)
    heap=[];assignments=[-1]*len(rows);count=0
    for start,end,identity in ordered:
        available=heap and (heap[0][0]<start if closed else heap[0][0]<=start)
        if available:_,room=heapq.heappop(heap)
        else:room=count;count+=1
        assignments[identity]=room
        heapq.heappush(heap,(end,room))
    return count,assignments


def minMeetingRooms(rows):
    return allocate_rooms(rows)[0]


def active_rooms(rows):
    check_rows(rows)
    heap=[];peak=0
    for start,end in sorted((a,b)for a,b in rows if a<b):
        while heap and heap[0]<=start:heapq.heappop(heap)
        heapq.heappush(heap,end);peak=max(peak,len(heap))
    return peak


def sweep_trace(rows, *, closed=False):
    check_rows(rows)
    events=[]
    for start,end in rows:
        if not closed and start==end:continue
        events.extend(((start,1),(end,-1)))
    events.sort(key=lambda e:(e[0],-e[1]if closed else e[1]))
    active=peak=0;trace=[]
    for time,delta in events:
        active+=delta;peak=max(peak,active);trace.append((time,delta,active))
    return peak,trace


def minMeetingRoomsSweep(rows):
    return sweep_trace(rows)[0]


def select_activities(rows):
    """Maximum-cardinality positive-duration half-open compatible subset."""
    check_rows(rows,positive=True)
    chosen=[];last_end=None
    for end,start,identity in sorted((b,a,i)for i,(a,b)in enumerate(rows)):
        if last_end is None or start>=last_end:
            chosen.append(identity);last_end=end
    return chosen


def remove_covered(rows):
    """Retain maximal closed spans; identical copies retain earliest input identity."""
    check_rows(rows)
    indices=sorted(range(len(rows)),key=lambda i:(rows[i][0],-rows[i][1],i))
    kept=[];furthest=None
    for i in indices:
        if furthest is None or rows[i][1]>furthest:
            kept.append(i);furthest=rows[i][1]
    return kept


def covered_length(rows):
    """Real-line length, not integer cardinality or sum of original durations."""
    return sum(end-start for start,end in merge_closed(rows))


if __name__=='__main__':
    assert merge_closed([[1,3],[2,6],[8,10],[15,18]])==[[1,6],[8,10],[15,18]]
    assert merge_closed([[1,10],[2,3],[4,5]])==[[1,10]]
    assert insert_closed([[1,2],[3,5],[6,7],[8,10],[12,16]],[4,8])==[[1,2],[3,10],[12,16]]
    assert intervalIntersection([[0,2],[5,10],[13,23]],[[1,5],[8,12],[15,24]])==[[1,2],[5,5],[8,10],[15,23]]
    assert minMeetingRooms([[0,30],[5,10],[15,20]])==2
    assert active_rooms([[0,10],[1,2],[11,12]])==minMeetingRoomsSweep([[0,10],[1,2],[11,12]])==2
    assert allocate_rooms([[1,2],[2,3],[2,2]])==(1,[0,0,-1])
    assert len(select_activities([[1,4],[2,3],[3,5],[4,6]]))==2
    print('8 interval model assertions passed')
