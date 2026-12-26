"""Exact counting first; optional reduction never introduces an invalid division."""
from number_models import integer,modulus,lcm,gcd,prime64,inverse

def natural(n):
    integer(n)
    if n<0:raise ValueError('nonnegative integer required')
    return n

def reduced(value,mod=None):return value if mod is None else value%modulus(mod)

def choose(n,k,mod=None):
    natural(n);integer(k)
    if mod is not None:modulus(mod)
    if not 0<=k<=n:return 0
    k=min(k,n-k);result=1
    for i in range(1,k+1):result=result*(n-k+i)//i
    return reduced(result,mod)

def permutations(n,k,mod=None):
    natural(n);integer(k)
    if mod is not None:modulus(mod)
    if not 0<=k<=n:return 0
    result=reduced(1,mod)
    for i in range(k):result=reduced(result*(n-i),mod)
    return result

def pascal_row(n,mod=None):
    natural(n);row=[0]*(n+1);row[0]=reduced(1,mod)
    for i in range(1,n+1):
        for j in range(i,0,-1):row[j]=reduced(row[j]+row[j-1],mod)
    return tuple(row)

def multiset(types,items,mod=None):
    natural(types);natural(items)
    if types==0:return reduced(int(items==0),mod)
    return choose(types+items-1,items,mod)

def distributions(items,boxes,*,positive=False,mod=None):
    natural(items);natural(boxes)
    if type(positive)is not bool:raise ValueError('Boolean positive policy required')
    if boxes==0:return reduced(int(items==0),mod)
    if positive:return choose(items-1,boxes-1,mod)if items>=boxes else reduced(0,mod)
    return choose(items+boxes-1,boxes-1,mod)

def multinomial(counts,mod=None):
    saved=tuple(natural(c)for c in counts);total=0;result=reduced(1,mod)
    for count in saved:result=reduced(result*choose(total+count,count),mod);total+=count
    return result

def catalan(n,mod=None):
    natural(n);return reduced(choose(2*n,n)-choose(2*n,n+1),mod)

def catalan_table(limit,mod=None):
    natural(limit);values=[0]*(limit+1);values[0]=reduced(1,mod)
    for n in range(1,limit+1):values[n]=reduced(sum(values[i]*values[n-1-i]for i in range(n)),mod)
    return tuple(values)

def derangements(limit,mod=None):
    natural(limit);values=[0]*(limit+1);values[0]=reduced(1,mod)
    for n in range(2,limit+1):values[n]=reduced((n-1)*(values[n-1]+values[n-2]),mod)
    return tuple(values)

def fixed_points(n,k,mod=None):
    natural(n);integer(k)
    if mod is not None:modulus(mod)
    if not 0<=k<=n:return 0
    return reduced(choose(n,k)*derangements(n-k,mod)[-1],mod)

def stirling_row(n,kind=2,mod=None):
    natural(n)
    if type(kind)is not int or kind not in(1,2):raise ValueError('unsigned kind1 or kind2 required')
    row=[0]*(n+1);row[0]=reduced(1,mod)
    for i in range(1,n+1):
        for k in range(i,0,-1):row[k]=reduced((k if kind==2 else i-1)*row[k]+row[k-1],mod)
        row[0]=0
    return tuple(row)

def bell(n,mod=None):return reduced(sum(stirling_row(n,2,mod)),mod)

def inclusion_exclusion(size,intersection_size):
    """Callback takes arbitrary-precision subset mask; true empty intersections prune supersets."""
    natural(size);result=0;stack=[(0,0,1)]
    while stack:
        start,mask,sign=stack.pop()
        for i in range(start,size):
            selected=mask|(1<<i);value=intersection_size(selected);natural(value)
            result+=sign*value
            if value:stack.append((i+1,selected,-sign))
    return result

def union_count(sets):
    saved=tuple(dict.fromkeys(frozenset(s)for s in sets))
    def intersection(mask):
        current=None
        for i,s in enumerate(saved):
            if mask>>i&1:current=s if current is None else current&s
        return len(current)
    return inclusion_exclusion(len(saved),intersection)

def count_divisible(limit,divisors):
    natural(limit);saved=[]
    for d in sorted(set(integer(d)for d in divisors)):
        if d<=0:raise ValueError('positive divisors required')
        if d<=limit and not any(d%p==0 for p in saved):saved.append(d)
    result=0;stack=[(0,1,1)]
    while stack:
        start,period,sign=stack.pop()
        for i in range(start,len(saved)):
            shared=lcm(period,saved[i])
            if shared<=limit:result+=sign*(limit//shared);stack.append((i+1,shared,-sign))
    return result

def rotation_necklaces(length,colors,mod=None):
    natural(length);natural(colors)
    if length==0:return reduced(1,mod)
    total=sum(colors**gcd(length,r)for r in range(length));count,remainder=divmod(total,length)
    assert remainder==0
    return reduced(count,mod)

def choose_prime_small_k(n,k,prime):
    natural(n);integer(k);integer(prime)
    if not prime64(prime)or n>=prime:raise ValueError('prime modulus and n<prime required')
    if not 0<=k<=n:return 0
    k=min(k,n-k);numerator=denominator=1
    for i in range(1,k+1):numerator=numerator*(n-k+i)%prime;denominator=denominator*i%prime
    return numerator*inverse(denominator,prime)%prime

if __name__=='__main__':
    assert choose(30,5)==142506
    assert multiset(3,5)==21
    assert catalan(3)==5
    assert count_divisible(100,[2,3,5])==74
    assert fixed_points(4,1)==8
    assert rotation_necklaces(4,2)==6
    print('6 counting-model assertions passed')

