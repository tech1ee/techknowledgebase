"""Code-point exact matching with explicit empties, overlap and verified hash candidates."""
from dataclasses import dataclass

def prefix_function(s):
    pi=[0]*len(s)
    for i in range(1,len(s)):
        j=pi[i-1]
        while j>0 and s[i]!=s[j]:j=pi[j-1]
        if s[i]==s[j]:j+=1
        pi[i]=j
    return tuple(pi)

def z_function(s):
    n=len(s);z=[0]*n
    if n:z[0]=n
    left=right=0
    for i in range(1,n):
        if i<right:z[i]=min(right-i,z[i-left])
        while i+z[i]<n and s[z[i]]==s[i+z[i]]:z[i]+=1
        if i+z[i]>right:left,right=i,i+z[i]
    return tuple(z)

@dataclass(frozen=True)
class Search:
    positions:tuple
    comparisons:int

class KMPMatcher:
    """One nonempty pattern; feed consumes code points and returns global starts."""
    def __init__(self,pattern):
        if not isinstance(pattern,str)or not pattern:raise ValueError('nonempty string pattern required')
        self.pattern=pattern;self.pi=prefix_function(pattern);self.matched=0;self.offset=0;self.comparisons=0
    def feed(self,chunk):
        if not isinstance(chunk,str):raise ValueError('string chunk required')
        hits=[]
        for c in chunk:
            while True:
                self.comparisons+=1
                if c==self.pattern[self.matched]:self.matched+=1;break
                if self.matched==0:break
                self.matched=self.pi[self.matched-1]
            self.offset+=1
            if self.matched==len(self.pattern):
                hits.append(self.offset-len(self.pattern));self.matched=self.pi[self.matched-1]
        return tuple(hits)

def naive_search(text,pattern):
    positions=[];comparisons=0
    for i in range(len(text)-len(pattern)+1):
        for j,c in enumerate(pattern):
            comparisons+=1
            if text[i+j]!=c:break
        else:positions.append(i)
    return Search(tuple(positions),comparisons)

def kmp_search(text,pattern):
    if not pattern:return Search(tuple(range(len(text)+1)),0)
    matcher=KMPMatcher(pattern);positions=matcher.feed(text)
    return Search(positions,matcher.comparisons)

def z_search(text,pattern):
    if not pattern:return tuple(range(len(text)+1))
    # No Python string code point can equal this private object token.
    combined=list(pattern)+[object()]+list(text);z=z_function(combined);m=len(pattern)
    return tuple(i-m-1 for i in range(m+1,len(combined))if z[i]>=m)

def _parameters(base,modulus):
    if type(base)is not int or type(modulus)is not int or modulus<2 or not 0<base<modulus:raise ValueError('integer 0<base<modulus and modulus>=2 required')

def polynomial_hash(text,base=31,modulus=1_000_000_007):
    _parameters(base,modulus);value=0
    for c in text:value=(value*base+ord(c)+1)%modulus
    return value

def window_hashes(text,width,base=31,modulus=1_000_000_007):
    _parameters(base,modulus)
    if type(width)is not int or width<0:raise ValueError('nonnegative integer width required')
    if width>len(text):return
    if width==0:
        for i in range(len(text)+1):yield i,0
        return
    power=pow(base,width-1,modulus);value=polynomial_hash(text[:width],base,modulus)
    yield 0,value
    for i in range(1,len(text)-width+1):
        value=((value-(ord(text[i-1])+1)*power)*base+ord(text[i+width-1])+1)%modulus
        yield i,value

@dataclass(frozen=True)
class HashSearch:
    positions:tuple
    candidates:int
    comparisons:int

def _matches(text,pattern,start):
    count=0
    for j,c in enumerate(pattern):
        count+=1
        if text[start+j]!=c:return False,count
    return True,count

def rabin_karp(text,pattern,base=31,modulus=1_000_000_007):
    target=polynomial_hash(pattern,base,modulus);positions=[];candidates=comparisons=0
    for i,value in window_hashes(text,len(pattern),base,modulus):
        if value==target:
            candidates+=1;equal,count=_matches(text,pattern,i);comparisons+=count
            if equal:positions.append(i)
    return HashSearch(tuple(positions),candidates,comparisons)

def multi_rabin_karp(text,patterns,base=31,modulus=1_000_000_007):
    """Distinct patterns are dictionary keys; one text-window scan per length."""
    _parameters(base,modulus);result={p:[]for p in patterns};groups={}
    for p in result:groups.setdefault(len(p),{}).setdefault(polynomial_hash(p,base,modulus),[]).append(p)
    for width,buckets in groups.items():
        for i,value in window_hashes(text,width,base,modulus):
            for p in buckets.get(value,()):
                if _matches(text,p,i)[0]:result[p].append(i)
    return {p:tuple(hits)for p,hits in result.items()}

def borders(text):
    if not text:return ()
    pi=prefix_function(text);j=pi[-1];result=[]
    while j:result.append(j);j=pi[j-1]
    return tuple(reversed(result))

def repetition_period(text):
    """Shortest exact repeating block; empty text has period zero by contract."""
    if not text:return 0
    candidate=len(text)-prefix_function(text)[-1]
    return candidate if len(text)%candidate==0 else len(text)

if __name__=='__main__':
    assert prefix_function('AABAAAB')==(0,1,0,1,2,2,3)
    assert kmp_search('AAAAA','AAA').positions==(0,1,2)
    assert z_search('#\0$#','#')==(0,3)
    assert rabin_karp('aba','ab',1,2).positions==(0,)
    assert multi_rabin_karp('aaa',['a','a','aa',''])=={'a':(0,1,2),'aa':(0,1),'':(0,1,2,3)}
    assert repetition_period('ababa')==5
    print('6 string-model assertions passed')
