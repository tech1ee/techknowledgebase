"""Code-point suffix indexing, output-linked dictionary matching, radii and SAM queries."""
from collections import deque
from dataclasses import dataclass
from types import MappingProxyType

def suffix_array(text):
    n=len(text)
    if not n:return ()
    alphabet={c:i for i,c in enumerate(sorted(set(text)))};rank=[alphabet[c]for c in text];sa=list(range(n));width=1
    def counting(order,key,classes):
        count=[0]*(classes+1)
        for i in order:count[key(i)]+=1
        total=0
        for i,c in enumerate(count):count[i]=total;total+=c
        out=[0]*n
        for i in order:k=key(i);out[count[k]]=i;count[k]+=1
        return out
    while width<n:
        classes=max(rank)+1
        second=lambda i:rank[i+width]+1 if i+width<n else 0
        first=lambda i:rank[i]+1
        sa=counting(counting(sa,second,classes),first,classes)
        fresh=[0]*n
        for j in range(1,n):
            u,v=sa[j-1],sa[j];fresh[v]=fresh[u]+((rank[u],second(u))!=(rank[v],second(v)))
        rank=fresh
        if rank[sa[-1]]==n-1:break
        width*=2
    return tuple(sa)

def _kasai(text,sa):
    n=len(text);rank=[0]*n
    for r,i in enumerate(sa):rank[i]=r
    lcp=[0]*n;height=0
    for i in range(n):
        r=rank[i]
        if r==0:height=0;continue
        j=sa[r-1]
        while i+height<n and j+height<n and text[i+height]==text[j+height]:height+=1
        lcp[r]=height
        if height:height-=1
    return tuple(lcp),tuple(rank)

@dataclass(frozen=True,init=False)
class SuffixIndex:
    text:str
    sa:tuple
    lcp:tuple
    rank:tuple
    def __init__(self,text):
        if not isinstance(text,str):raise ValueError('string required')
        sa=suffix_array(text);lcp,rank=_kasai(text,sa)
        for k,v in [('text',text),('sa',sa),('lcp',lcp),('rank',rank)]:object.__setattr__(self,k,v)
    def interval(self,pattern):
        def compare(start):
            for j,c in enumerate(pattern):
                if start+j==len(self.text):return -1
                if self.text[start+j]!=c:return -1 if self.text[start+j]<c else 1
            return 0
        bounds=[]
        for upper in (False,True):
            lo,hi=0,len(self.sa)
            while lo<hi:
                mid=(lo+hi)//2;c=compare(self.sa[mid])
                if c<0 or upper and c==0:lo=mid+1
                else:hi=mid
            bounds.append(lo)
        return tuple(bounds)
    def find_all(self,pattern,*,text_order=False):
        if type(text_order)is not bool:raise ValueError('Boolean output policy required')
        if not pattern:return tuple(range(len(self.text)+1))
        lo,hi=self.interval(pattern);positions=self.sa[lo:hi]
        return tuple(sorted(positions))if text_order else positions
    def distinct_count(self):return len(self.text)*(len(self.text)+1)//2-sum(self.lcp)
    def lcp_suffixes(self,i,j):
        n=len(self.text)
        if any(type(v)is not int or not 0<=v<=n for v in(i,j)):raise ValueError('suffix boundary required')
        if i==j:return n-i
        if i==n or j==n:return 0
        a,b=sorted((self.rank[i],self.rank[j]));return min(self.lcp[a+1:b+1])
    def longest_repeated(self):
        length=max(self.lcp,default=0)
        if not length:return ''
        rank=self.lcp.index(length);return self.text[self.sa[rank]:self.sa[rank]+length]

@dataclass(frozen=True,order=True)
class Match:
    end:int
    pattern_id:int
    start:int

@dataclass(frozen=True,init=False,eq=False)
class AhoCorasick:
    """Immutable dense transitions over compressed pattern alphabet; local outputs only."""
    def __init__(self,patterns):
        patterns=tuple(patterns)
        if any(not isinstance(p,str)for p in patterns):raise ValueError('string patterns required')
        alphabet={c:i for i,c in enumerate(sorted({c for p in patterns for c in p}))}
        rows=[[-1]*len(alphabet)];outputs=[[]]
        for pid,p in enumerate(patterns):
            u=0
            for c in p:
                a=alphabet[c]
                if rows[u][a]<0:rows[u][a]=len(rows);rows.append([-1]*len(alphabet));outputs.append([])
                u=rows[u][a]
            outputs[u].append(pid)
        fail=[0]*len(rows);exit_link=[-1]*len(rows);queue=deque()
        for a,v in enumerate(rows[0]):
            if v<0:rows[0][a]=0
            else:queue.append(v);exit_link[v]=0 if outputs[0]else -1
        while queue:
            u=queue.popleft()
            for a,v in enumerate(rows[u]):
                if v<0:rows[u][a]=rows[fail[u]][a]
                else:
                    fail[v]=rows[fail[u]][a];f=fail[v];exit_link[v]=f if outputs[f]else exit_link[f];queue.append(v)
        for key,value in [('patterns',patterns),('alphabet',MappingProxyType(alphabet)),('transitions',tuple(map(tuple,rows))),('outputs',tuple(map(tuple,outputs))),('fail',tuple(fail)),('exit_link',tuple(exit_link))]:object.__setattr__(self,key,value)
    def matcher(self):return AhoMatcher(self)
    def search(self,text):return self.matcher().feed(text)

class AhoMatcher:
    def __init__(self,index):self.index=index;self.state=0;self.offset=0;self.started=False
    def feed(self,chunk):
        out=[];index=self.index
        if not self.started:
            out.extend(Match(0,pid,0)for pid in index.outputs[0]);self.started=True
        for c in chunk:
            a=index.alphabet.get(c);self.state=0 if a is None else index.transitions[self.state][a];self.offset+=1
            u=self.state
            while u>=0:
                for pid in index.outputs[u]:out.append(Match(self.offset,pid,self.offset-len(index.patterns[pid])))
                u=index.exit_link[u]
        return tuple(out)

@dataclass(frozen=True)
class Palindromes:
    odd:tuple
    even:tuple
    longest:tuple
    count:int

def manacher(text):
    n=len(text);odd=[0]*n;even=[0]*n;left=0;right=-1
    for i in range(n):
        radius=1 if i>right else min(odd[left+right-i],right-i+1)
        while i-radius>=0 and i+radius<n and text[i-radius]==text[i+radius]:radius+=1
        odd[i]=radius
        if i+radius-1>right:left,right=i-radius+1,i+radius-1
    left=0;right=-1
    for i in range(n):
        radius=0 if i>right else min(even[left+right-i+1],right-i+1)
        while i-radius-1>=0 and i+radius<n and text[i-radius-1]==text[i+radius]:radius+=1
        even[i]=radius
        if i+radius-1>right:left,right=i-radius,i+radius-1
    candidates=[(i-r+1,2*r-1)for i,r in enumerate(odd)]+[(i-r,2*r)for i,r in enumerate(even)]
    start,length=min(candidates,key=lambda p:(-p[1],p[0]))if candidates else(0,0)
    return Palindromes(tuple(odd),tuple(even),(start,length),sum(odd)+sum(even))

@dataclass(frozen=True,init=False,eq=False)
class SuffixAutomaton:
    """Built once; occurrence aggregation is local/final, never reapplied to stored seeds."""
    def __init__(self,text):
        if not isinstance(text,str):raise ValueError('string required')
        transitions=[{}];length=[0];link=[-1];seeds=[0];last=0;clones=0
        for c in text:
            cur=len(length);length.append(length[last]+1);link.append(0);transitions.append({});seeds.append(1);p=last
            while p>=0 and c not in transitions[p]:transitions[p][c]=cur;p=link[p]
            if p>=0:
                q=transitions[p][c]
                if length[p]+1==length[q]:link[cur]=q
                else:
                    clone=len(length);clones+=1;length.append(length[p]+1);link.append(link[q]);transitions.append(transitions[q].copy());seeds.append(0)
                    while p>=0 and transitions[p].get(c)==q:transitions[p][c]=clone;p=link[p]
                    link[q]=link[cur]=clone
            last=cur
        # Counting sort by length avoids an n log n propagation order.
        counts=[0]*(len(text)+1)
        for value in length:counts[value]+=1
        for i in range(1,len(counts)):counts[i]+=counts[i-1]
        order=[0]*len(length)
        for state in reversed(range(len(length))):counts[length[state]]-=1;order[counts[length[state]]]=state
        occurrences=seeds.copy()
        for state in reversed(order[1:]):occurrences[link[state]]+=occurrences[state]
        terminals=set();p=last
        while p>=0:terminals.add(p);p=link[p]
        for key,value in [('text',text),('length',tuple(length)),('link',tuple(link)),('transitions',tuple(MappingProxyType(t)for t in transitions)),('occurrences',tuple(occurrences)),('terminals',frozenset(terminals)),('clones',clones)]:object.__setattr__(self,key,value)
    def _state(self,pattern):
        state=0
        for c in pattern:
            state=self.transitions[state].get(c)
            if state is None:return None
        return state
    def contains(self,pattern):return self._state(pattern)is not None
    def is_suffix(self,pattern):return self._state(pattern)in self.terminals
    def count_occurrences(self,pattern):
        if not pattern:return len(self.text)+1
        state=self._state(pattern);return 0 if state is None else self.occurrences[state]
    def distinct_count(self):return sum(self.length[v]-self.length[self.link[v]]for v in range(1,len(self.length)))
    def longest_common_substring(self,other):
        state=matched=best=end=0
        for i,c in enumerate(other):
            while state and c not in self.transitions[state]:state=self.link[state];matched=self.length[state]
            if c in self.transitions[state]:state=self.transitions[state][c];matched+=1
            else:state=matched=0
            if matched>best:best=matched;end=i+1
        return other[end-best:end]

if __name__=='__main__':
    index=SuffixIndex('banana')
    assert index.sa==(5,3,1,0,4,2)
    assert index.distinct_count()==15
    assert len(AhoCorasick(['he','she','hers']).search('ushers'))==3
    assert manacher('abba').longest==(0,4)
    assert SuffixAutomaton('ababa').count_occurrences('aba')==2
    assert len(SuffixAutomaton('banana').longest_common_substring('ananas'))==5
    print('6 string-index assertions passed')
