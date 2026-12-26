"""Search boundaries and feasible answers under explicit monotonicity contracts."""
def bounds(n,left,right):
    if type(left)is not int or type(right)is not int or not 0<=left<=right<=n:raise ValueError('invalid half-open range')
def lower_bound(a,target,left=0,right=None):
    right=len(a)if right is None else right;bounds(len(a),left,right)
    while left<right:
        middle=left+(right-left)//2
        if a[middle]<target:left=middle+1
        else:right=middle
    return left

def upper_bound(a,target,left=0,right=None):
    right=len(a)if right is None else right;bounds(len(a),left,right)
    while left<right:
        middle=left+(right-left)//2
        if a[middle]<=target:left=middle+1
        else:right=middle
    return left

def linear_first(a,target):return next((i for i,value in enumerate(a)if value==target),-1)
def sorted_linear_first(a,target):
    for i,value in enumerate(a):
        if value==target:return i
        if value>target:return -1
    return -1

def binary_any(a,target):
    left,right=0,len(a)-1
    while left<=right:
        middle=left+(right-left)//2
        if a[middle]==target:return middle
        if a[middle]<target:left=middle+1
        else:right=middle-1
    return -1

def recursive_any(a,target):
    def visit(left,right):
        if left==right:return -1
        middle=left+(right-left)//2
        if a[middle]==target:return middle
        return visit(middle+1,right)if a[middle]<target else visit(left,middle)
    return visit(0,len(a))

def first_match(a,target):
    p=lower_bound(a,target);return p if p<len(a)and a[p]==target else -1

def last_match(a,target):
    p=upper_bound(a,target)-1;return p if p>=0 and a[p]==target else -1

def first_true_index(length,predicate):
    if type(length)is not int or length<0:raise ValueError('nonnegative length required')
    left,right=0,length
    while left<right:
        middle=left+(right-left)//2
        if predicate(middle):right=middle
        else:left=middle+1
    return left

def first_true(low,high,predicate):
    if type(low)is not int or type(high)is not int or low>high:raise ValueError('nonempty integer domain required')
    if not predicate(high):return None
    while low<high:
        middle=low+(high-low)//2
        if predicate(middle):high=middle
        else:low=middle+1
    return low

def last_true(low,high,predicate):
    if type(low)is not int or type(high)is not int or low>high:raise ValueError('nonempty integer domain required')
    if not predicate(low):return None
    while low<high:
        middle=low+(high-low+1)//2
        if predicate(middle):low=middle
        else:high=middle-1
    return low

def min_rate(piles,hours):
    if type(hours)is not int or hours<0 or any(type(p)is not int or p<=0 for p in piles):raise ValueError('positive integer piles and nonnegative hours required')
    if not piles:return 0
    if hours<len(piles):return None
    def feasible(rate):
        used=0
        for pile in piles:
            used+=pile//rate+(pile%rate!=0)
            if used>hours:return False
        return True
    return first_true(1,max(piles),feasible)

def min_capacity(weights,days):
    if type(days)is not int or days<0 or any(type(w)is not int or w<=0 for w in weights):raise ValueError('positive integer weights and nonnegative days required')
    if not weights:return 0
    if days==0:return None
    def feasible(capacity):
        used=1;load=0
        for weight in weights:
            if weight>capacity:return False
            if load+weight>capacity:used+=1;load=0
            load+=weight
        return used<=days
    return first_true(max(weights),sum(weights),feasible)

def exponential_lower_bound(a,target):
    n=len(a)
    if not n or a[0]>=target:return 0
    bound=1;left=1
    while bound<n and a[bound]<target:left=bound+1;bound*=2
    return lower_bound(a,target,left,min(bound+1,n))

def interpolation_any(a,target):
    left,right=0,len(a)-1
    while left<=right and a[left]<=target<=a[right]:
        if a[left]==a[right]:return left
        middle=left+(target-a[left])*(right-left)//(a[right]-a[left])
        if a[middle]==target:return middle
        if a[middle]<target:left=middle+1
        else:right=middle-1
    return -1

def rotated_any(a,target,allow_duplicates=False):
    left,right=0,len(a)-1
    while left<=right:
        middle=left+(right-left)//2
        if a[middle]==target:return middle
        if allow_duplicates and a[left]==a[middle]==a[right]:left+=1;right-=1;continue
        if a[left]<=a[middle]:
            if a[left]<=target<a[middle]:right=middle-1
            else:left=middle+1
        else:
            if a[middle]<target<=a[right]:left=middle+1
            else:right=middle-1
    return -1

def rotated_min(a):
    if not a:return None
    left,right=0,len(a)-1
    while left<right:
        middle=left+(right-left)//2
        if a[middle]>a[right]:left=middle+1
        elif a[middle]<a[right]:right=middle
        else:right-=1
    return a[left]

def weak_peak(a):
    if not a:return None
    left,right=0,len(a)-1
    while left<right:
        middle=left+(right-left)//2
        if a[middle]<a[middle+1]:left=middle+1
        else:right=middle
    return left

class MatrixIndex:
    def __init__(self,matrix):
        self.rows=tuple(tuple(row)for row in matrix);self.n=len(self.rows);self.m=len(self.rows[0])if self.n else 0
        if any(len(row)!=self.m for row in self.rows):raise ValueError('rectangular matrix required')
        previous=None;present=False
        for row in self.rows:
            for value in row:
                if present and value<previous:raise ValueError('global row-major order required')
                previous=value;present=True
    def contains(self,target):
        length=self.n*self.m
        position=first_true_index(length,lambda i:self.rows[i//self.m][i%self.m]>=target)
        return position<length and self.rows[position//self.m][position%self.m]==target

if __name__=='__main__':
    assert (lower_bound([1,2,2,4],2),upper_bound([1,2,2,4],2))==(1,3)
    assert first_true(0,100,lambda x:x>=37)==37
    assert first_true(0,10,lambda _:False)is None
    assert min_rate([3,6,7,11],8)==4
    assert min_capacity([3,4],1)==7
    assert MatrixIndex([[1,3],[5,7]]).contains(5)
    print('6 searching-model assertions passed')
