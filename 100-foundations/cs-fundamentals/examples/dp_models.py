"""Executable DP foundations: sufficient states, local caches and layer provenance."""
from dataclasses import dataclass
from functools import cache


def nonnegative(n):
    if type(n) is not int or n < 0:
        raise ValueError('a nonnegative integer is required')
    return n


def fib_brute(n):
    """Teaching reference, capped at 25; return (value, actual function calls)."""
    nonnegative(n)
    if n > 25:
        raise ValueError('brute reference is capped at 25; use tabulation')
    calls = 0
    def visit(k):
        nonlocal calls
        calls += 1
        return k if k < 2 else visit(k-1)+visit(k-2)
    return visit(n), calls


def fib_memo(n):
    """Local unbounded cache; recursion depth still grows with n."""
    nonnegative(n)
    @cache
    def visit(k):
        return k if k < 2 else visit(k-1)+visit(k-2)
    value = visit(n)
    return value, visit.cache_info()


def fib_tab(n):
    nonnegative(n)
    values = [0]*(n+1)
    if n:
        values[1] = 1
    for k in range(2,n+1):
        values[k] = values[k-1]+values[k-2]
    return values[n]


def fib_rolling(n):
    nonnegative(n)
    a,b = 0,1
    for _ in range(n):
        a,b = b,a+b
    return a


def stairs_memo(n):
    nonnegative(n)
    @cache
    def visit(k):
        return 1 if k < 2 else visit(k-1)+visit(k-2)
    return visit(n)


def stairs_tab(n):
    nonnegative(n)
    values = [1]*(n+1)
    for k in range(2,n+1):
        values[k] = values[k-1]+values[k-2]
    return values[n]


def stairs_rolling(n):
    nonnegative(n)
    a,b = 1,1
    for _ in range(n):
        a,b = b,a+b
    return a


def denominations(coins):
    values = tuple(coins)
    if any(type(c) is not int or c <= 0 for c in values):
        raise ValueError('coin denominations must be positive integers')
    return tuple(sorted(set(values)))


@dataclass(frozen=True)
class CoinSolution:
    count: int
    coins: tuple


def min_coins(coins, amount):
    """Unlimited positive denominations; exact amount, or None if unreachable."""
    nonnegative(amount)
    coins = denominations(coins)
    best,previous = [None]*(amount+1),[None]*(amount+1)
    best[0] = 0
    for a in range(1,amount+1):
        for c in coins:
            if c > a:
                break
            if best[a-c] is not None:
                candidate = best[a-c]+1
                if best[a] is None or candidate < best[a]:
                    best[a],previous[a] = candidate,c
    if best[amount] is None:
        return None
    plan = []
    a = amount
    while a:
        c = previous[a]
        plan.append(c)
        a -= c
    return CoinSolution(best[amount],tuple(plan))


def min_coins_memo(coins, amount):
    """Cache unreachable None values too; return count and cache statistics."""
    nonnegative(amount)
    coins = denominations(coins)
    @cache
    def solve(a):
        if not a:
            return 0
        candidates = []
        for c in coins:
            if c <= a and (prior := solve(a-c)) is not None:
                candidates.append(prior+1)
        return min(candidates,default=None)
    answer = solve(amount)
    return answer,solve.cache_info()


def coin_combinations(coins, amount):
    nonnegative(amount)
    ways = [0]*(amount+1)
    ways[0] = 1
    for c in denominations(coins):
        for a in range(c,amount+1):
            ways[a] += ways[a-c]
    return ways[amount]


def coin_sequences(coins, amount):
    nonnegative(amount)
    coins = denominations(coins)
    ways = [0]*(amount+1)
    ways[0] = 1
    for a in range(1,amount+1):
        ways[a] = sum(ways[a-c] for c in coins if c <= a)
    return ways[amount]


def items_snapshot(items):
    items = tuple(tuple(item)for item in items)
    if any(len(item)!=2 or type(item[0])is not int or item[0]<=0 or type(item[1])is not int for item in items):
        raise ValueError('each item is (positive integer weight, integer value)')
    return items


@dataclass(frozen=True)
class Packing:
    value: int
    indices: tuple


def knapsack_table(items, capacity):
    """At-most capacity, each indexed item once; empty selection is permitted."""
    nonnegative(capacity)
    items = items_snapshot(items)
    rows = [[0]*(capacity+1)]
    for weight,value in items:
        old = rows[-1]
        row = old.copy()
        for w in range(weight,capacity+1):
            row[w] = max(old[w],old[w-weight]+value)
        rows.append(row)
    chosen = []
    w = capacity
    for i in range(len(items),0,-1):
        if rows[i][w] != rows[i-1][w]:
            chosen.append(i-1)
            w -= items[i-1][0]
    return Packing(rows[-1][-1],tuple(reversed(chosen)))


def knapsack_rolling(items, capacity, *, unbounded=False):
    nonnegative(capacity)
    best = [0]*(capacity+1)
    for weight,value in items_snapshot(items):
        order = range(weight,capacity+1) if unbounded else range(capacity,weight-1,-1)
        for w in order:
            best[w] = max(best[w],best[w-weight]+value)
    return best[capacity]


def nonadjacent(values):
    values = tuple(values)
    if any(type(v)is not int for v in values):
        raise ValueError('integer values required')
    before,prior = 0,0
    for value in values:
        before,prior = prior,max(prior,before+value)
    return prior


def lcs(a,b):
    """Code-point LCS and a witness; equal-length ties prefer dropping from a."""
    rows = [[0]*(len(b)+1)for _ in range(len(a)+1)]
    for i,x in enumerate(a,1):
        for j,y in enumerate(b,1):
            rows[i][j] = rows[i-1][j-1]+1 if x==y else max(rows[i-1][j],rows[i][j-1])
    answer = []
    i,j = len(a),len(b)
    while i and j:
        if a[i-1]==b[j-1]:
            answer.append(a[i-1]);i-=1;j-=1
        elif rows[i-1][j]>=rows[i][j-1]:
            i-=1
        else:
            j-=1
    return rows[-1][-1],''.join(reversed(answer))


def dag_fold(graph, root, combine):
    """Snapshot dependency lists; fold only reachable states, rejecting cycles.

    combine(state, child_values) must be pure. Child multiplicity is preserved.
    Return (root value, number of evaluated states, dependency entries traversed).
    """
    graph = {state:tuple(children)for state,children in graph.items()}
    colors,values = {},{}
    stack = [(root,False)]
    traversed = 0
    while stack:
        state,finish = stack.pop()
        if finish:
            children = graph[state]
            values[state] = combine(state,tuple(values[c]for c in children))
            colors[state] = 2
            continue
        if colors.get(state)==2:
            continue
        if colors.get(state)==1:
            raise ValueError('reachable dependency cycle')
        if state not in graph:
            raise KeyError(state)
        colors[state] = 1
        children = graph[state]
        traversed += len(children)
        stack.append((state,True))
        stack.extend((child,False)for child in reversed(children))
    return values[root],len(values),traversed


if __name__=='__main__':
    assert fib_brute(5)==(5,15)
    assert fib_tab(50)==12586269025
    assert stairs_rolling(0)==1
    assert min_coins([1,3,4],6).count==2
    assert min_coins([2,4],3)is None
    assert coin_combinations([1,2],3)==2 and coin_sequences([1,2],3)==3
    assert knapsack_rolling([(2,3)],4)==3
    assert knapsack_rolling([(2,3)],4,unbounded=True)==6
    print('Eight DP-main assertions passed')
