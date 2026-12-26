"""Declared textbook BM25 convention and fixed-ranking pagination,not Lucene parity."""
from collections import Counter
import math,re

def analyze(text):
    return re.findall(r'[a-z0-9]+',text.lower()) # Deliberately ASCII, no stemming/synonyms.

def term_score(tf,df,n,length,average,*,k1=1.2,b=.75):
    if any(type(x) is not int or x<0 for x in [tf,df,n,length]) or n==0 or df>n or tf>length or (tf>0 and df==0):raise ValueError('invalid counts')
    if any(type(x) not in (int,float) or not math.isfinite(x) for x in [average,k1,b]) or average<=0 or k1<=0 or not 0<=b<=1:raise ValueError('invalid parameters')
    if tf==0:return 0.0
    return math.log(1+(n-df+.5)/(df+.5))*tf*(k1+1)/(tf+k1*(1-b+b*length/average))

def rank(documents,query,eligible=None):
    tokens={key:analyze(text) for key,text in documents.items()}
    if not tokens:return []
    average=sum(map(len,tokens.values()))/len(tokens)
    if average==0:return []
    terms=set(analyze(query));scores=[]
    for key,values in tokens.items():
        if eligible is not None and key not in eligible:continue
        counts=Counter(values);score=sum(term_score(counts[t],sum(t in v for v in tokens.values()),len(tokens),len(values),average) for t in terms)
        if score>0:scores.append((key,score))
    return sorted(scores,key=lambda x:(-x[1],x[0]))

def page(ranking,size,after=None):
    """A cursor in an immutable supplied ranking,not an authenticated network cursor."""
    if type(size) is not int or size<=0:raise ValueError('positive page size required')
    if len({row[0] for row in ranking})!=len(ranking):raise ValueError('duplicate identity')
    if after is None:start=0
    else:
        if after not in ranking:raise ValueError('cursor does not belong to this ranking')
        start=ranking.index(after)+1
    selected=ranking[start:start+size]
    return selected,(selected[-1] if selected and start+size<len(ranking) else None)

def ndcg(retrieved,grades,k):
    if type(k) is not int or k<=0 or len(set(retrieved))!=len(retrieved):raise ValueError('invalid ranking')
    if any(type(v) is not int or not 0<=v<=5 for v in grades.values()):raise ValueError('grades0..5 required')
    def dcg(values):return sum((2**v-1)/math.log2(i+2) for i,v in enumerate(values))
    ideal=dcg(sorted(grades.values(),reverse=True)[:k])
    if ideal==0:raise ValueError('no positive reference grade; report separately')
    return dcg([grades.get(doc,0) for doc in retrieved[:k]])/ideal
