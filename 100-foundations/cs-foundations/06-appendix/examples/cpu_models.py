"""Declared read-cache, two-bit predictor and rational cost models, not hardware."""
from fractions import Fraction


def positive_integer(value):
    return type(value) is int and value > 0


class ReadCache:
    def __init__(self, sets, ways, line_bytes):
        if not all(positive_integer(x)for x in (sets,ways,line_bytes)):
            raise ValueError('positive integer cache parameters required')
        if sets & (sets-1) or line_bytes & (line_bytes-1):
            raise ValueError('sets and line size must be powers of two in this model')
        self.sets,self.ways,self.line_bytes=sets,ways,line_bytes
        self.lines=[[]for _ in range(sets)] # Oldest to most recently accessed.
        self.hits=self.misses=0

    def access(self, address):
        if type(address) is not int or address < 0:
            raise ValueError('nonnegative abstract byte address required')
        block=address//self.line_bytes
        selected=self.lines[block%self.sets]
        hit=block in selected
        if hit:
            selected.remove(block);self.hits+=1
        else:
            self.misses+=1
            if len(selected)==self.ways:selected.pop(0)
        selected.append(block)
        return hit


def trace_cache(addresses, sets=2, ways=1, line_bytes=16):
    cache=ReadCache(sets,ways,line_bytes)
    for address in addresses:cache.access(address)
    return {'accesses':cache.hits+cache.misses,'hits':cache.hits,'misses':cache.misses}


def matrix_addresses(rows, columns, order='row'):
    if not positive_integer(rows)or not positive_integer(columns)or order not in ('row','column'):
        raise ValueError('positive dimensions and declared row/column order required')
    # C-like packed row-major 4-byte elements; each modeled access uses element start.
    indices=((r,c)for r in range(rows)for c in range(columns)) if order=='row' else ((r,c)for c in range(columns)for r in range(rows))
    return [4*(r*columns+c)for r,c in indices]


class TwoBitPredictor:
    def __init__(self, state=1):
        if type(state)is not int or not 0<=state<=3:raise ValueError('state must be integer0..3')
        self.state=state

    def step(self, taken):
        if type(taken)is not bool:raise ValueError('boolean outcome required')
        prediction=self.state>=2
        self.state=min(3,self.state+1)if taken else max(0,self.state-1)
        return prediction,taken,self.state


def rational(value):
    if type(value)is bool or not isinstance(value,(int,Fraction)):
        raise ValueError('integer or Fraction required')
    return Fraction(value)


def amat(l1_cost, l1_miss_rate, additional_l2_cost, conditional_l2_miss_rate, additional_memory_cost):
    first,second,third=(rational(x)for x in (l1_cost,additional_l2_cost,additional_memory_cost))
    miss1,miss2=(rational(x)for x in (l1_miss_rate,conditional_l2_miss_rate))
    if min(first,second,third)<0 or not 0<=miss1<=1 or not 0<=miss2<=1:
        raise ValueError('nonnegative incremental costs and probabilities0..1 required')
    return first+miss1*(second+miss2*third)


def amdahl(parallel_fraction, workers):
    fraction=rational(parallel_fraction)
    if not 0<=fraction<=1 or not positive_integer(workers):raise ValueError('valid fraction and worker count required')
    return 1/((1-fraction)+fraction/workers)
