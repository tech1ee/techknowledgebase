"""Exact arithmetic, explicit nonunits and compatible congruence classes."""
from dataclasses import dataclass

def integer(value):
    if type(value)is not int:raise ValueError('integer required')
    return value

def modulus(value,minimum=1):
    integer(value)
    if value<minimum:raise ValueError('invalid modulus')
    return value

def gcd(a,b):
    a,b=abs(integer(a)),abs(integer(b))
    while b:a,b=b,a%b
    return a

def lcm(a,b):
    integer(a);integer(b)
    return 0 if a==0 or b==0 else abs((a//gcd(a,b))*b)

@dataclass(frozen=True)
class Bezout:
    gcd:int
    x:int
    y:int

def extended_gcd(a,b):
    integer(a);integer(b);old_r,r=abs(a),abs(b);old_x,x=1,0;old_y,y=0,1
    while r:
        q=old_r//r;old_r,r=r,old_r-q*r;old_x,x=x,old_x-q*x;old_y,y=y,old_y-q*y
    return Bezout(old_r,old_x if a>=0 else -old_x,old_y if b>=0 else -old_y)

def canonical(a,m):return integer(a)%modulus(m)
def mod_mul(a,b,m):return integer(a)*integer(b)%modulus(m)
def mod_pow(a,e,m):
    integer(a);integer(e);modulus(m)
    if e<0:raise ValueError('nonnegative exponent required')
    result=1%m;base=a%m
    while e:
        if e&1:result=result*base%m
        e>>=1
        if e:base=base*base%m
    return result

def inverse(a,m):
    modulus(m,2);result=extended_gcd(a,m)
    if result.gcd!=1:raise ValueError('inverse does not exist')
    return result.x%m

def mod_divide(a,b,m):return mod_mul(a,inverse(b,m),m)

@dataclass(frozen=True)
class Congruence:
    residue:int
    period:int
    def __post_init__(self):
        integer(self.residue);modulus(self.period)
        if not 0<=self.residue<self.period:raise ValueError('canonical residue required')
    def contains(self,value):return (integer(value)-self.residue)%self.period==0

def linear_congruence(a,b,m):
    """Solve b*x == a (mod m). Return all solutions as one residue class or None."""
    integer(a);integer(b);modulus(m);g=gcd(b,m)
    if a%g:return None
    period=m//g
    residue=0 if period==1 else (a//g)*inverse(b//g,period)%period
    return Congruence(residue,period)

def crt(equations):
    """Each input is (residue, positive modulus). Empty system is all integers."""
    r,M=0,1
    for equation in equations:
        if len(equation)!=2:raise ValueError('residue/modulus pair required')
        a,m=equation;integer(a);modulus(m);a%=m;g=gcd(M,m);difference=a-r
        if difference%g:return None
        reduced=m//g
        k=0 if reduced==1 else(difference//g)*inverse(M//g,reduced)%reduced
        period=M*reduced;r=(r+M*k)%period;M=period
    return Congruence(r,M)

def trial_prime(n):
    integer(n)
    if n<2:return False
    if n%2==0:return n==2
    d=3
    while d<=n//d:
        if n%d==0:return False
        d+=2
    return True

def prime64(n):
    """Deterministic first twelve prime witnesses; only unsigned64 input domain."""
    integer(n)
    if not 0<=n<2**64:raise ValueError('unsigned64 domain required')
    bases=(2,3,5,7,11,13,17,19,23,29,31,37)
    if n<2:return False
    for p in bases:
        if n%p==0:return n==p
    d=n-1;s=0
    while d%2==0:d//=2;s+=1
    for a in bases:
        x=mod_pow(a,d,n)
        if x in(1,n-1):continue
        for _ in range(s-1):
            x=x*x%n
            if x==n-1:break
        else:return False
    return True

def sieve(limit):
    integer(limit)
    if limit<0:raise ValueError('nonnegative limit required')
    flags=bytearray(b'\1')*(limit+1);flags[0]=0
    if limit>=1:flags[1]=0
    p=2
    while p<=limit//p:
        if flags[p]:
            for multiple in range(p*p,limit+1,p):flags[multiple]=0
        p+=1
    return tuple(i for i in range(2,limit+1)if flags[i])

def factorize(n):
    integer(n)
    if n<1:raise ValueError('positive factorization input required')
    factors=[];d=2
    while d<=n//d:
        exponent=0
        while n%d==0:n//=d;exponent+=1
        if exponent:factors.append((d,exponent))
        d=3 if d==2 else d+2
    if n>1:factors.append((n,1))
    return tuple(factors)

def totient(n):
    integer(n)
    if n<1:raise ValueError('positive totient input required')
    result=n
    for p,_ in factorize(n):result-=result//p
    return result

@dataclass(frozen=True,init=False)
class PrimeBinomial:
    limit:int
    prime:int
    factorial:tuple
    inverse_factorial:tuple
    def __init__(self,limit,prime):
        integer(limit);integer(prime)
        if limit<0 or not prime64(prime)or limit>=prime:raise ValueError('prime modulus and 0<=limit<prime required')
        fact=[1]*(limit+1)
        for i in range(1,limit+1):fact[i]=fact[i-1]*i%prime
        inv=[1]*(limit+1);inv[limit]=mod_pow(fact[limit],prime-2,prime)
        for i in range(limit,0,-1):inv[i-1]=inv[i]*i%prime
        for key,value in [('limit',limit),('prime',prime),('factorial',tuple(fact)),('inverse_factorial',tuple(inv))]:object.__setattr__(self,key,value)
    def _query(self,n,r):
        integer(n);integer(r)
        if not 0<=n<=self.limit:raise ValueError('n outside precomputed range')
        return 0<=r<=n
    def choose(self,n,r):
        if not self._query(n,r):return 0
        return self.factorial[n]*self.inverse_factorial[r]*self.inverse_factorial[n-r]%self.prime
    def permutations(self,n,r):
        if not self._query(n,r):return 0
        return self.factorial[n]*self.inverse_factorial[n-r]%self.prime
    def lucas(self,n,r):
        integer(n);integer(r)
        if n<0 or r<0:raise ValueError('nonnegative Lucas inputs required')
        if self.limit!=self.prime-1:raise ValueError('Lucas requires every digit factorial through prime-1')
        if r>n:return 0
        result=1
        while n or r:
            ni,ri=n%self.prime,r%self.prime
            if ri>ni:return 0
            result=result*self.choose(ni,ri)%self.prime;n//=self.prime;r//=self.prime
        return result

if __name__=='__main__':
    z=extended_gcd(48,18)
    assert (z.gcd,48*z.x+18*z.y)==(6,6)
    assert mod_pow(3,13,1000)==323
    assert inverse(3,10)==7
    assert crt([(2,3),(3,5),(2,7)])==Congruence(23,105)
    assert PrimeBinomial(6,7).lucas(10,3)==1
    assert prime64(18446744073709551557)
    print('6 number-model assertions passed')
