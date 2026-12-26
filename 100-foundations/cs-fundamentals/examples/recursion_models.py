"""Recursion mechanisms, exact scalar models and owned filesystem traversal."""
from pathlib import Path
import os

def natural(n):
    if type(n)is not int or n<0:raise ValueError('expected a nonnegative integer')

def sum_to_n(n):
    natural(n)
    def visit(k):return 0 if k==0 else k+visit(k-1)
    return visit(n)

def sum_trace(n):
    natural(n);events=[]
    def visit(k):
        events.append(('call',k))
        if k==0:answer=0
        else:answer=k+visit(k-1)
        events.append(('return',k,answer));return answer
    return visit(n),events

def factorial(n):
    natural(n)
    def visit(k):return 1 if k==0 else k*visit(k-1)
    return visit(n)

def sum_sequence(values):
    values=tuple(values)
    if any(type(v)is not int for v in values):raise ValueError('integer elements required')
    def visit(i):return 0 if i==len(values)else values[i]+visit(i+1)
    return visit(0)

def power(base,exponent):
    if type(base)is not int:raise ValueError('integer base required')
    natural(exponent)
    def visit(k):
        if k==0:return 1
        half=visit(k//2);answer=half*half
        return answer*base if k%2 else answer
    return visit(exponent)

def fibonacci_naive(n):
    natural(n)
    if n>25:raise ValueError('naive demonstration limited to n<=25')
    calls=0;maximum=0
    def visit(k,depth):
        nonlocal calls,maximum
        calls+=1;maximum=max(maximum,depth)
        return k if k<2 else visit(k-1,depth+1)+visit(k-2,depth+1)
    return visit(n,1),calls,maximum

def fibonacci_memo(n):
    natural(n);cache={};entries=0;misses=0;maximum=0
    def visit(k,depth):
        nonlocal entries,misses,maximum
        entries+=1;maximum=max(maximum,depth)
        if k in cache:return cache[k]
        misses+=1;result=k if k<2 else visit(k-1,depth+1)+visit(k-2,depth+1)
        cache[k]=result;return result
    value=visit(n,1)
    return value,{'entries':entries,'misses':misses,'cached_states':len(cache),'max_active_calls':maximum}

def fibonacci_iterative(n):
    natural(n);a,b=0,1
    for _ in range(n):a,b=b,a+b
    return a

def nested_total(value):
    """Only exact int leaves and lists; repeated aliases count per occurrence."""
    active=set()
    def visit(item):
        if type(item)is int:return item
        if type(item)is not list:raise ValueError('only integers and lists are supported')
        key=id(item)
        if key in active:raise ValueError('cycle in active path')
        active.add(key)
        try:return sum(visit(child)for child in item)
        finally:active.remove(key)
    return visit(value)

def nested_total_iterative(value):
    # Iterator frames keep the pending child position, not every frontier child.
    total=0;active=set();stack=[(None,iter((value,)))]
    while stack:
        key,iterator=stack[-1]
        try:item=next(iterator)
        except StopIteration:
            stack.pop()
            if key is not None:active.remove(key)
            continue
        if type(item)is int:total+=item
        elif type(item)is list:
            key=id(item)
            if key in active:raise ValueError('cycle in active path')
            active.add(key);stack.append((key,iter(item)))
        else:raise ValueError('only integers and lists are supported')
    return total

def find_txt_files(root):
    root=Path(root)
    if root.is_symlink()or not root.is_dir():raise ValueError('root must be a real directory, not a symlink')
    result=[]
    def visit(folder):
        # Close scandir before descending; no descriptors accumulate per level.
        with os.scandir(folder)as scan:entries=sorted(scan,key=lambda entry:entry.name)
        for entry in entries:
            if entry.is_symlink():continue
            if entry.is_dir(follow_symlinks=False):visit(Path(entry.path))
            elif entry.is_file(follow_symlinks=False)and entry.name.endswith('.txt'):result.append(Path(entry.path))
    visit(root);return sorted(result)

def find_txt_files_iterative(root):
    root=Path(root)
    if root.is_symlink()or not root.is_dir():raise ValueError('root must be a real directory, not a symlink')
    result=[];pending=[root]
    while pending:
        folder=pending.pop()
        with os.scandir(folder)as scan:entries=sorted(scan,key=lambda entry:entry.name)
        # Sorted result is the output contract; frontier traversal order is private.
        for entry in reversed(entries):
            if entry.is_symlink():continue
            if entry.is_dir(follow_symlinks=False):pending.append(Path(entry.path))
            elif entry.is_file(follow_symlinks=False)and entry.name.endswith('.txt'):result.append(Path(entry.path))
    return sorted(result)

if __name__=='__main__':
    assert sum_to_n(4)==10
    assert factorial(0)==1 and factorial(6)==720
    assert power(-3,5)==-243
    assert fibonacci_naive(10)[1]==177
    assert fibonacci_memo(10)[0]==fibonacci_iterative(10)==55
    assert nested_total([1,[2,[],[3]],4])==nested_total_iterative([1,[2,[],[3]],4])==10
    print('6 recursion-model assertions passed')
