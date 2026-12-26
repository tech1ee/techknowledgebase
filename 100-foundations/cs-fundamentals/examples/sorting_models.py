"""Sorting contracts: tagged stability, explicit numeric spans and real fallback."""
import math

def insertion_sort(values,key=lambda x:x):
    a=list(values)
    for i in range(1,len(a)):
        value=a[i];j=i
        while j>0 and key(a[j-1])>key(value):a[j]=a[j-1];j-=1
        a[j]=value
    return a

def bubble_sort(values,key=lambda x:x):
    a=list(values)
    for end in range(len(a)-1,0,-1):
        changed=False
        for i in range(end):
            if key(a[i])>key(a[i+1]):a[i],a[i+1]=a[i+1],a[i];changed=True
        if not changed:break
    return a

def selection_sort(values,key=lambda x:x):
    a=list(values)
    for i in range(len(a)):
        smallest=i
        for j in range(i+1,len(a)):
            if key(a[j])<key(a[smallest]):smallest=j
        a[i],a[smallest]=a[smallest],a[i]
    return a

def heap_range(a,left,right,key=lambda x:x):
    if not 0<=left<=right<=len(a):raise ValueError('invalid half-open range')
    n=right-left
    def sift(start,size):
        i=start
        while i<size//2:
            child=2*i+1
            if child+1<size and key(a[left+child])<key(a[left+child+1]):child+=1
            if key(a[left+i])>=key(a[left+child]):break
            a[left+i],a[left+child]=a[left+child],a[left+i];i=child
        # An odd size has a final parent at floor(size/2)-1 as above.
    for i in range(n//2-1,-1,-1):sift(i,n)
    for end in range(n-1,0,-1):a[left],a[left+end]=a[left+end],a[left];sift(0,end)

def heap_sort(values,key=lambda x:x):
    a=list(values);heap_range(a,0,len(a),key);return a

def counting_sort(values,key=lambda x:x,max_span=1000000):
    a=list(values)
    if type(max_span)is not int or max_span<1:raise ValueError('positive span budget required')
    if not a:return []
    keys=[key(v)for v in a]
    if any(type(v)is not int for v in keys):raise ValueError('integer keys required')
    low,high=min(keys),max(keys);span=high-low+1
    if span>max_span:raise ValueError('key span exceeds the explicit allocation budget')
    counts=[0]*span
    for k in keys:counts[k-low]+=1
    for i in range(1,span):counts[i]+=counts[i-1]
    out=[None]*len(a)
    for i in range(len(a)-1,-1,-1):k=keys[i]-low;counts[k]-=1;out[counts[k]]=a[i]
    return out

def radix_int32(values,key=lambda x:x):
    a=list(values);keys=[key(v)for v in a]
    if any(type(v)is not int or not -(1<<31)<=v<(1<<31)for v in keys):raise ValueError('signed32 keys required')
    pairs=list(zip(a,keys))
    for shift in (0,8,16,24):
        count=[0]*256
        for _,k in pairs:count[(((k&0xffffffff)^0x80000000)>>shift)&255]+=1
        for i in range(1,256):count[i]+=count[i-1]
        out=[None]*len(pairs)
        for value,k in reversed(pairs):digit=(((k&0xffffffff)^0x80000000)>>shift)&255;count[digit]-=1;out[count[digit]]=(value,k)
        pairs=out
    return [value for value,_ in pairs]

def bucket_unit(values,buckets=16):
    if type(buckets)is not int or buckets<1:raise ValueError('positive bucket count required')
    groups=[[]for _ in range(buckets)]
    for value in values:
        if type(value)not in (int,float)or not math.isfinite(value)or not 0<=value<1:raise ValueError('finite values in [0,1) required')
        groups[int(value*buckets)].append(value)
    return [value for group in groups for value in insertion_sort(group)]

def natural_merge_sort(values,key=lambda x:x):
    """Real run detection; balanced pairwise merging, not Timsort/Powersort."""
    a=list(values);runs=[];i=0
    while i<len(a):
        j=i+1
        if j<len(a)and key(a[j])<key(a[i]):
            while j<len(a)and key(a[j])<key(a[j-1]):j+=1
            run=list(reversed(a[i:j]))
        else:
            while j<len(a)and key(a[j])>=key(a[j-1]):j+=1
            run=a[i:j]
        runs.append(run);i=j
    while len(runs)>1:
        next_runs=[]
        for i in range(0,len(runs),2):
            if i+1==len(runs):next_runs.append(runs[i]);continue
            left,right=runs[i],runs[i+1];merged=[];x=y=0
            while x<len(left)and y<len(right):
                if key(left[x])<=key(right[y]):merged.append(left[x]);x+=1
                else:merged.append(right[y]);y+=1
            merged.extend(left[x:]);merged.extend(right[y:]);next_runs.append(merged)
        runs=next_runs
    return runs[0]if runs else []

def intro_sort(values,depth_limit=None,cutoff=16):
    a=list(values)
    if type(cutoff)is not int or cutoff<1:raise ValueError('positive cutoff required')
    if depth_limit is None:depth_limit=2*(len(a).bit_length()-1)if a else 0
    if type(depth_limit)is not int or depth_limit<0:raise ValueError('nonnegative depth budget required')
    stats={'heap_fallbacks':0,'partitions':0}
    def visit(left,right,budget):
        while right-left>cutoff:
            if budget==0:heap_range(a,left,right);stats['heap_fallbacks']+=1;return
            budget-=1;stats['partitions']+=1;pivot=a[left];low=i=left;high=right
            while i<high:
                if a[i]<pivot:a[low],a[i]=a[i],a[low];low+=1;i+=1
                elif a[i]>pivot:high-=1;a[i],a[high]=a[high],a[i]
                else:i+=1
            if low-left<right-high:visit(left,low,budget);left=high
            else:visit(high,right,budget);right=low
        for i in range(left+1,right):
            value=a[i];j=i
            while j>left and a[j-1]>value:a[j]=a[j-1];j-=1
            a[j]=value
    visit(0,len(a),depth_limit);return a,stats

if __name__=='__main__':
    assert insertion_sort([3,1,2])==[1,2,3]
    assert heap_sort([3,1,2])==[1,2,3]
    assert counting_sort([-2,1,-2])==[-2,-2,1]
    assert radix_int32([-(1<<31),(1<<31)-1,0,-1])==[-(1<<31),-1,0,(1<<31)-1]
    assert natural_merge_sort([3,2,1,1,4])==[1,1,2,3,4]
    assert intro_sort(list(range(100)),depth_limit=0)[1]['heap_fallbacks']==1
    print('6 sorting-model assertions passed')
