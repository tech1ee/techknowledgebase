"""Half-open decompositions, explicit order/duplicate contracts, exact geometry."""
from bisect import bisect_left
import random

def merge_sort(values,key=lambda x:x):
    a=list(values);scratch=[None]*len(a)
    def visit(l,r):
        if r-l<=1:return 0
        m=l+(r-l)//2;inversions=visit(l,m)+visit(m,r);i,j,k=l,m,l
        while i<m and j<r:
            if key(a[i])<=key(a[j]):scratch[k]=a[i];i+=1
            else:scratch[k]=a[j];j+=1;inversions+=m-i
            k+=1
        while i<m:scratch[k]=a[i];i+=1;k+=1
        while j<r:scratch[k]=a[j];j+=1;k+=1
        for k in range(l,r):a[k]=scratch[k]
        return inversions
    count=visit(0,len(a));return a,count

def lower_bound(values,target,left=0,right=None):
    if right is None:right=len(values)
    if type(left)is not int or type(right)is not int or not 0<=left<=right<=len(values):raise ValueError('invalid interval')
    while left<right:
        middle=left+(right-left)//2
        if values[middle]<target:left=middle+1
        else:right=middle
    return left

def partition3(a,left,right,pivot):
    if not 0<=left<right<=len(a)or not any(a[i]==pivot for i in range(left,right)):raise ValueError('pivot must occur inside a nonempty interval')
    low=i=left;high=right
    while i<high:
        if a[i]<pivot:a[low],a[i]=a[i],a[low];low+=1;i+=1
        elif a[i]>pivot:high-=1;a[i],a[high]=a[high],a[i]
        else:i+=1
    return low,high

def quick_sort(values,seed=0):
    a=list(values);rng=random.Random(seed);stats={'partitions':0,'max_active':0}
    def visit(left,right,depth):
        stats['max_active']=max(stats['max_active'],depth)
        while right-left>1:
            pivot=a[rng.randrange(left,right)];lo,hi=partition3(a,left,right,pivot);stats['partitions']+=1
            if lo-left<right-hi:visit(left,lo,depth+1);left=hi
            else:visit(hi,right,depth+1);right=lo
    visit(0,len(a),1);return a,stats

def karatsuba(x,y):
    if type(x)is not int or type(y)is not int:raise ValueError('exact integer inputs required')
    sign=-1 if (x<0)!=(y<0)else 1
    def multiply(a,b):
        n=max(a.bit_length(),b.bit_length())
        if min(a.bit_length(),b.bit_length())<=32:return a*b
        half=n//2;mask=(1<<half)-1;ah,al=a>>half,a&mask;bh,bl=b>>half,b&mask
        high=multiply(ah,bh);low=multiply(al,bl);cross=multiply(ah+al,bh+bl)-high-low
        return (high<<(2*half))+(cross<<half)+low
    return sign*multiply(abs(x),abs(y))

def closest_squared(points):
    points=tuple(points)
    if any(not isinstance(p,(list,tuple))or len(p)!=2 or any(type(v)is not int for v in p)for p in points):raise ValueError('exact integer coordinate pairs required')
    ordered=sorted((x,y,i)for i,(x,y)in enumerate(points));stats={'merge_visits':0,'strip_comparisons':0}
    def dist(a,b):return (a[0]-b[0])**2+(a[1]-b[1])**2
    def visit(start,end):
        if end-start<=3:
            a=ordered[start:end];best=min((dist(a[i],a[j])for i in range(len(a))for j in range(i+1,len(a))),default=None)
            return best,sorted(a,key=lambda p:(p[1],p[0],p[2]))
        middle=start+(end-start)//2;split=ordered[middle][0];dl,left=visit(start,middle);dr,right=visit(middle,end);best=min(dl,dr)
        merged=[];i=j=0
        while i<len(left)and j<len(right):
            if (left[i][1],left[i][0],left[i][2])<=(right[j][1],right[j][0],right[j][2]):merged.append(left[i]);i+=1
            else:merged.append(right[j]);j+=1
        merged.extend(left[i:]);merged.extend(right[j:]);stats['merge_visits']+=len(merged)
        if best==0:return 0,merged
        strip=[p for p in merged if (p[0]-split)**2<best]
        for i,p in enumerate(strip):
            for q in strip[i+1:i+8]:
                if (q[1]-p[1])**2>=best:break
                stats['strip_comparisons']+=1;best=min(best,dist(p,q))
        return best,merged
    result,_=visit(0,len(ordered));return result,stats

class MergeSortTree:
    def __init__(self,values):
        self.values=tuple(values);self.n=len(values);self.rows={}
        def build(l,r):
            if l==r:return []
            if r-l==1:result=[self.values[l]]
            else:
                m=l+(r-l)//2;a=build(l,m);b=build(m,r);result=[];i=j=0
                while i<len(a)and j<len(b):
                    if a[i]<=b[j]:result.append(a[i]);i+=1
                    else:result.append(b[j]);j+=1
                result.extend(a[i:]);result.extend(b[j:])
            self.rows[l,r]=result;return result
        build(0,self.n)
    def count_less(self,left,right,value):
        if type(left)is not int or type(right)is not int or not 0<=left<=right<=self.n:raise ValueError('invalid interval')
        def visit(l,r):
            if left>=r or right<=l:return 0
            if left<=l and r<=right:return bisect_left(self.rows[l,r],value)
            m=l+(r-l)//2;return visit(l,m)+visit(m,r)
        return 0 if left==right else visit(0,self.n)

if __name__=='__main__':
    assert merge_sort([3,1,2,1])==([1,1,2,3],4)
    assert lower_bound([1,2,2,3],2)==1
    assert quick_sort([3,1,2,1])[0]==[1,1,2,3]
    assert karatsuba(-(2**150+7),2**130+3)==-(2**150+7)*(2**130+3)
    assert closest_squared([(0,0),(3,4),(1,0)])[0]==1
    assert MergeSortTree([3,1,2,1]).count_less(0,4,2)==2
    print('6 divide-model assertions passed')
