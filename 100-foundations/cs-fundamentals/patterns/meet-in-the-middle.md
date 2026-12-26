---
title: "Meet in the Middle Pattern"
created: 2025-12-29
modified: 2026-10-31
type: deep-dive
status: published
difficulty: advanced
confidence: high
cs-foundations:
  - divide-and-conquer
  - exponential-to-sqrt-exponential
  - subset-enumeration
  - binary-search-combination
  - space-time-tradeoff
prerequisites:
  - "[[searching-algorithms]]"
  - "[[bit-manipulation]]"
  - "[[hash-tables]]"
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/advanced
  - pattern
  - interview
related:
  - "[[backtracking]]"
  - "[[dp-patterns]]"
reading_time: 40
---

# Meet in the Middle Pattern

An exhaustive search can fail because it repeats a large combination of independent choices, not because any one choice is difficult. Meet in the middle replaces that product search with two collections of partial states and an efficient compatibility query. The important step is the join: splitting a problem without avoiding the Cartesian product of the two result lists gives no exponential improvement.

Read [[bit-manipulation]] for positional subsets, [[searching-algorithms]] for sorted boundaries and [[hash-tables]] for equality lookup. These foundations are enough to begin. [[binary-search-pattern]] is a further problem catalogue, while [[dp-patterns]] supplies alternative state models. This chapter develops closest subset sum, maximum feasible sum, equal partition, four-array counting and bidirectional search, then develops cardinality-sensitive variants and witness reconstruction.

## Derive the split and the compatibility condition

For n indexed values, split the positions into disjoint halves of sizes a and b, with a+b=n. Every complete subset decomposes uniquely into its chosen left positions and chosen right positions. If their sums are l and r, the complete sum is l+r. An exact target T therefore asks whether a right entry with sum T−l exists. This coverage argument is deterministic; it does not rely on a lucky collision.

The halves contain P=`2^a` left subsets and Q=`2^b` right subsets. Materializing them costs P+Q entries rather than P×Q complete combinations. A balanced split minimizes this entry count when both sides have the same branching cost. For b≥a+2, move one item from the larger half to the smaller: the entry-count change is `2^a−2^(b−1)`, which is negative. A nearly equal split is consequently justified for this symmetric subset model, rather than mandated for every possible meet-in-the-middle problem.

```mermaid
flowchart TB
  input[n indexed values] --> l[Left a positions: P equals 2 to the a]
  input --> r[Right b positions: Q equals 2 to the b]
  l --> query[For each left sum l, query right complement T minus l]
  r --> index[Build an ordered or hashed right index]
  index --> query
  query --> answer[Compatible entries produce a full indexed witness]
```

With n=40, two balanced halves contain 2,097,152 entries in total, while the full power set contains 1,099,511,627,776 subsets. These are counts, not timing measurements. Sorting, comparisons, hashing, allocation and exact integer arithmetic still cost work. The exponent is smaller but remains exponential in n; no universal “20≤n≤40” boundary determines whether the method fits a particular machine or budget.

The authored [USACO explanation](https://usaco.guide/gold/meet-in-the-middle) demonstrates the split-and-complement method for [CSES Meet in the Middle](https://cses.fi/problemset/task/1628), whose task is to count subsets. Counting is important: two different indexed subsets can have the same sum. Their multiplicity is data, not necessarily a duplicate to discard.

### Generate summaries without rebuilding every subset

Start with the identity entry `(sum=0, mask=0, count=0)`. On the next value v, keep each old entry and append a new entry with sum increased by v, its position bit set and count increased by 1. Freeze the old list length before appending so that new entries are not recursively processed during the same step. A half with k positions needs `2^k−1` additions after its identity entry, instead of rescanning k positions for every mask.

The Python reference retains sum, positional mask and cardinality; the Kotlin sum-only kernels need sum and mask. An entry budget counts logical records, not heap bytes. Input snapshots, sorted keys, map entries, object headers and integer bit lengths are separate costs. The Python guard rejects an oversized half before forming an enormous shifted count. Kotlin checks the half-index range and widened counts before building its lists. Both references retain both half lists; they are not streaming implementations.

The empty subset is essential. It lets a full answer use positions from only one half and makes an empty input's sum 0 available. The shared materialization policy requires room for the two half identities even when the input is empty. Invalid budgets cause an error, rather than being confused with a proof that the target is infeasible.

## Match the join to the question

### Closest sum needs two neighbors

For the original values `[5,8,3,1,7,2]`, use the contiguous split `[5,8,3]` and `[1,7,2]`. Left entries in mask order have sums `[0,5,8,13,3,8,11,16]`; the two 8s come from different choices. Sorted right sums are `[0,1,2,3,7,8,9,10]`. For target 15 and left sum 5, complement 10 is present, giving the indexed witness `(0,3,4,5)` and total 15.

In general, let p be the first right position whose value is at least T−l. A closest right value must be at p or p−1 if those positions exist: every smaller candidate lies no nearer than the predecessor, and every larger candidate lies no nearer than the successor. Checking only exact matches misses valid approximate answers; checking only one side misses whichever side is closer. Only the indexed right collection needs sorting.

Python's [`bisect_left` and `bisect_right`](https://docs.python.org/3/library/bisect.html) explicitly define these boundaries. Kotlin's [binarySearch contract](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin.collections/binary-search.html) instead returns an arbitrary matching index among duplicates, or `−insertion_point−1` when absent. An arbitrary match is enough for equality, but boundary queries deserve their own definitions. The ordering precondition is part of the result contract; an unsorted list cannot support that boundary proof.

### Maximum at most a target is a predecessor query

For `l+r≤T`, choose the greatest right sum not exceeding T−l: `upper_bound(T−l)−1`. If that predecessor does not exist, this left entry supplies no feasible pair. Keep the best feasible result as an optional value instead of initializing it to 0, because0 itself can violate a negative target.

Negative values also invalidate the shortcut “skip left sums already greater than T.” For `[8,-5]` and target 4, left sum 8 combines with −5 to produce the optimum 3. Skipping 8 would return 0 instead. For `[-5,-2]` and target −3, the optimum is −5; for `[1,2]` and target −1, no subset is feasible. Absence, an empty subset of sum 0 and a negative feasible optimum are different outcomes.

```mermaid
flowchart LR
  a[Left sum 8 exceeds target 4] --> q[Right sum must be at most minus 4]
  q --> b[Right candidates minus 5 and 0]
  b --> c[Predecessor is minus 5]
  c --> d[Combined sum 3 is feasible and better than 0]
```

### Exact existence and equal sums

For exact existence, hash right sums and query T−l; no ordered search is needed. Keeping one witness per sum is sufficient for this unconstrained existence question, but not for every later variant. Equal-sum partition is an exact subset question with target half the total. An odd integer total is impossible; even negative totals are allowed by the reference. The chosen witness's complement supplies the other group.

This partition contract allows empty groups, so the empty input and a zero-total input can have an empty-side witness. A requirement for two nonempty groups, equal cardinalities or equal averages must be added to the state and checked explicitly. It must not be inferred from the phrase “partition.”

## Complete Kotlin sum-join kernels

The Kotlin/JVM program uses exact `BigInteger` sums and differences and returns input positions. This fixes both ordinary sum overflow and the subtler narrowing of a correct large absolute difference back to `Int`. A proven bound can justify `Long` for a narrower problem; the proof must cover sums, target subtraction and absolute value, not just each input value. A concrete case is the minimum signed target: subtracting a positive subset sum can overflow even if every subset sum fits.

```kotlin
import java.math.BigInteger

private data class Entry(val total:BigInteger,val mask:Long)
private data class Prepared(val values:List<BigInteger>,val middle:Int,val left:List<Entry>,val right:List<Entry>)
data class Subset(val total:BigInteger,val indices:List<Int>)
data class Closest(val difference:BigInteger,val subset:Subset)
private fun entries(values:List<BigInteger>):List<Entry> {
    val result=mutableListOf(Entry(BigInteger.ZERO,0))
    for((i,value)in values.withIndex()) {
        val oldSize=result.size
        for(j in 0 until oldSize){val old=result[j];result.add(Entry(old.total+value,old.mask or(1L shl i)))}
    }
    return result
}
private fun prepare(input:List<BigInteger>,maxEntries:Long):Prepared {
    val values=input.toList();val a=values.size/2;val b=values.size-a
    require(maxEntries>=2&&a<31&&b<31){"half count outside index range or entry budget"}
    require((1L shl a)+(1L shl b)<=maxEntries){"combined half-entry budget exceeded"}
    return Prepared(values,a,entries(values.subList(0,a)),entries(values.subList(a,values.size)))
}
private fun lowerBound(rows:List<Entry>,key:BigInteger):Int {
    var lo=0;var hi=rows.size
    while(lo<hi){val mid=lo+(hi-lo)/2;if(rows[mid].total<key)lo=mid+1 else hi=mid}
    return lo
}
private fun upperBound(rows:List<Entry>,key:BigInteger):Int {
    var lo=0;var hi=rows.size
    while(lo<hi){val mid=lo+(hi-lo)/2;if(rows[mid].total<=key)lo=mid+1 else hi=mid}
    return lo
}
private fun witness(p:Prepared,a:Entry,b:Entry):Subset {
    val mask=a.mask or(b.mask shl p.middle)
    return Subset(a.total+b.total,p.values.indices.filter{(mask and(1L shl it))!=0L})
}
fun minAbsDifference(values:List<BigInteger>,goal:BigInteger,maxEntries:Long):Closest {
    val p=prepare(values,maxEntries);val right=p.right.sortedBy{it.total}
    var best:BigInteger?=null;var chosen:Pair<Entry,Entry>?=null
    for(a in p.left) {
        val pos=lowerBound(right,goal-a.total)
        for(j in listOf(pos,pos-1))if(j in right.indices) {
            val delta=(a.total+right[j].total-goal).abs()
            if(best==null||delta<best){best=delta;chosen=a to right[j]}
        }
        if(best==BigInteger.ZERO)break
    }
    val(a,b)=checkNotNull(chosen)
    return Closest(checkNotNull(best),witness(p,a,b))
}
fun maxSubsetSum(values:List<BigInteger>,target:BigInteger,maxEntries:Long):Subset? {
    val p=prepare(values,maxEntries);val right=p.right.sortedBy{it.total}
    var best:BigInteger?=null;var chosen:Pair<Entry,Entry>?=null
    for(a in p.left) {
        val j=upperBound(right,target-a.total)-1
        if(j>=0) {
            val sum=a.total+right[j].total
            if(best==null||sum>best){best=sum;chosen=a to right[j]}
        }
    }
    val(a,b)=chosen?:return null
    return witness(p,a,b)
}
fun exactSubset(values:List<BigInteger>,target:BigInteger,maxEntries:Long):Subset? {
    val p=prepare(values,maxEntries);val lookup=HashMap<BigInteger,Entry>()
    for(b in p.right)lookup.putIfAbsent(b.total,b)
    for(a in p.left){val b=lookup[target-a.total]?:continue;return witness(p,a,b)}
    return null
}
fun canPartition(input:List<BigInteger>,maxEntries:Long):Boolean {
    require(maxEntries>=2){"two identity entries required"}
    val values=input.toList();val total=values.fold(BigInteger.ZERO){sum,v->sum+v}
    if(total.remainder(BigInteger.TWO)!=BigInteger.ZERO)return false
    return exactSubset(values,total/BigInteger.TWO,maxEntries)!=null
}
fun main() {
    fun ints(vararg xs:Long)=xs.map{BigInteger.valueOf(it)}
    val values=ints(5,8,3,1,7,2)
    val result=minAbsDifference(values,BigInteger.valueOf(15),maxEntries=16)
    check(result.difference==BigInteger.ZERO)
    check(result.subset.indices.fold(BigInteger.ZERO){sum,i->sum+values[i]}==result.subset.total)
    check(maxSubsetSum(ints(8,-5),BigInteger.valueOf(4),4)!!.total==BigInteger.valueOf(3))
    check(maxSubsetSum(ints(1,2),BigInteger.valueOf(-1),4)==null)
    check(canPartition(ints(1,5,11,5),8))
    check(canPartition(emptyList(),2))
}
```

The [reusable module](../examples/MITMAlgorithms.kt) contains the same kernels. Callers receive a deterministic witness, without a promise that it is lexicographically first or has minimum cardinality. Input positions remain distinct even when values or sums coincide; the caller's collection is not sorted or mutated. The companion [Python reference](../examples/mitm_models.py) exposes the same objective distinctions and additional cardinality-aware joins.

```python
from mitm_models import closest_subset, max_subset_leq, exact_subset
values=[5,8,3,1,7,2]
result=closest_subset(values,15,max_entries=16)
assert result.difference==0
assert sum(values[i] for i in result.subset.indices)==15
assert max_subset_leq([8,-5],4,max_entries=4).total==3
assert max_subset_leq([1,2],-1,max_entries=4) is None
assert exact_subset([],0,max_entries=2).indices==()
```

Under a word-sized-mask, unit-cost arithmetic model, half generation takes `O(P+Q)`, sorting the right side takes `O(Q log Q)`, and ordered queries take `O(P log Q)`. Input snapshots and witness reconstruction add linear-in-n work. Balanced halves give the familiar `O(n2^(n/2))` bound and `O(n+P+Q)` stored records/references, including sort and key overhead up to the same order. Arbitrary-size sums and masks have additional bit costs. An exact hash join uses expected `O(P+Q)` generation and lookup work, subject to the hash model; that bound does not automatically apply to every constrained join below.

## Pair sums: count occurrences or preserve disjoint positions

### Four independent arrays count ordered index tuples

In 4Sum II, one position is chosen from each of A,B,C,D. Store frequencies of A[i]+B[j], then accumulate the frequency of `−C[k]−D[l]`. Equal numeric values at different positions are different choices. A set of pair sums would lose their multiplicities; Python's [Counter](https://docs.python.org/3/library/collections.html) is a direct model of the required multiset semantics.

For A=`[1,2]` and B=`[-2,-1]`, the correct frequencies are `{−1:1,0:2,1:1}`. With C=`[-1,2]` and D=`[0,2]`, the answer is 2. With two zero entries in each array, four left pairs and four right pairs produce 16 tuples, not 1. These are counts of input occurrences, not unique value quadruplets.

```java
import java.math.BigInteger;
import java.util.HashMap;
import java.util.Map;
public final class ChapterFourArrays {
    private ChapterFourArrays() {}
    public static BigInteger fourSumCount(int[] a,int[] b,int[] c,int[] d,long maxPairProbes) {
        if(a==null||b==null||c==null||d==null||maxPairProbes<0)
            throw new IllegalArgumentException("arrays and nonnegative pair-probe budget required");
        if(a.length==0||b.length==0||c.length==0||d.length==0)return BigInteger.ZERO;
        long p=(long)a.length*b.length,q=(long)c.length*d.length;
        if(p+q>maxPairProbes)throw new IllegalArgumentException("pair-probe budget exceeded");
        if(p>q){int[] t=a;a=c;c=t;t=b;b=d;d=t;}
        Map<Long,Long> counts=new HashMap<>();
        for(int x:a)for(int y:b)counts.merge((long)x+y,1L,Long::sum);
        BigInteger result=BigInteger.ZERO;
        for(int x:c)for(int y:d)result=result.add(BigInteger.valueOf(counts.getOrDefault(-((long)x+y),0L)));
        return result;
    }
    public static void main(String[] args) {
        if(!fourSumCount(new int[]{1,2},new int[]{-2,-1},new int[]{-1,2},new int[]{0,2},8).equals(BigInteger.TWO))
            throw new AssertionError("ordered index tuple count");
        if(!fourSumCount(new int[2],new int[2],new int[2],new int[2],8).equals(BigInteger.valueOf(16)))
            throw new AssertionError("duplicate occurrences matter");
    }
}
```

The Java implementation widens before addition and uses exact output counts. `Integer.MAX_VALUE+1` is represented as a positive pair sum rather than wrapping to `Integer.MIN_VALUE`; two such pair sums must not falsely cancel to zero. A `Long` frequency safely counts pairs from two JVM arrays, while their four-array product can require a larger count. The 216-zero-entry fixture produces 2,176,782,336 tuples, already beyond signed 32 range.

For nonempty arrays, define P=|A||B| and Q=|C||D|. The implementation stores the smaller pair side, performs at most P+Q pair probes and uses expected `O(P+Q)` hash work with `O(min(P,Q))` distinct-sum entries. Python validation and input snapshots also cost linear input work/storage; string-free integer hashing and exact-count arithmetic still have their own costs. An empty array makes the answer 0 before pair enumeration. The explicit pair-probe budget controls work, not merely the number of distinct map keys.

### One array requires four distinct positions

The [CSES Four Values task](https://cses.fi/problemset/task/1642) asks a different question: four positions in one array must be distinct. Pairing arbitrary entries from a single all-pairs map can reuse the same positions. With `[1,2]` and target 6, matching pair sum 3 with itself would invent four indices from only two values.

Use an index-order invariant instead. Before querying pairs `(k,last)` with last>k, store only pairs whose second position is less than k. A match then has `i<j<k<last`, proving disjointness without retaining every pair for a sum. Insert pairs ending at k only **after** those queries. This is expected quadratic work for one existence witness, not a guarantee that listing every value quadruplet has quadratic output size.

```python
from mitm_models import four_distinct_indices
assert four_distinct_indices([1,2],6,max_pair_probes=0) is None
indices=four_distinct_indices([1,2,3,4],10,max_pair_probes=12)
assert indices==(0,1,2,3)
assert four_distinct_indices([0,0,0,0],0,max_pair_probes=12)==(0,1,2,3)
```

This is the same lesson as a database join: equality keys identify compatible rows, while multiplicity, provenance and extra constraints determine which rows can be collapsed. A sum alone is not always a sufficient summary.

## Cardinality-sensitive partitions need richer state

Partition Array Into Two Arrays to Minimize Sum Difference (2035) requires equal group sizes. Unconstrained nearest-half-sum search is insufficient: `[1,2,3,6]` has total 12 and a one-element subset summing to 6, but its best two-versus-two partition has difference 2. Bucket each half's entries by selected count, then combine only counts adding to n/2. To avoid floating half targets, compare doubled right sums against `total−2*left_sum` and check both sorted neighbors.

```mermaid
flowchart LR
  a[Left count 0: sum 0] -->|total 9, difference 6| d[Right count 2: sum 9]
  b[Left count 1: sums 1 and 2] -->|best totals 5 or 7, difference 2| e[Right count 1: sums 3 and 6]
  c[Left count 2: sum 3] -->|total 3, difference 6| f[Right count 0: sum 0]
  classDef best fill:#dbeafe,stroke:#1d4ed8,stroke-width:2px
  class b,e best
```

For Split Array With Same Average (805), require a proper nonempty subset of size k and sum S satisfying `nS=kT`, where T is the full sum. Transform each value x to `nx−T`; the desired subset then has transformed sum 0. Retain cardinality so that empty and full subsets are excluded. This replaces approximate floating division with exact integer algebra and explains why deduplicating every zero sum into a single entry can destroy the needed information.

```python
from mitm_models import balanced_partition, same_average_split
values=[1,2,3,6]
parts=balanced_partition(values,max_entries=8)
assert len(parts.left.indices)==len(parts.right.indices)==2
assert abs(parts.left.total-parts.right.total)==2
average=same_average_split([1,2,3,4,5,6,7,8],max_entries=32)
assert average is not None and average.left.indices and average.right.indices
assert len(average.right.indices)*average.left.total==len(average.left.indices)*average.right.total
assert same_average_split([1,2],max_entries=4) is None
```

The balanced reference sorts cardinality buckets; its total ordering/query cost is bounded by the same `O(Q log Q + P log Q)` envelope. The same-average reference probes possible right counts for each left entry, so it performs up to `O(bP+Q)` expected hash work after generation. State generation, transformed integer sizes and returned witness memory must still be counted. A smaller summary is useful only while it retains everything required by the objective.

## Bidirectional graph search shares the join idea

Read [[graphs]] and [[dfs-bfs-patterns]] before this graph application. The shared API uses declared zero-based vertex IDs; map external labels to indices and retain the inverse map when a route must be returned in those original labels.

A graph has a different decomposition: one search grows from the source, and another follows paths backward from the target. On a directed graph, the latter must follow **predecessor** edges. The [official unweighted NetworkX implementation](https://networkx.org/documentation/stable/_modules/networkx/algorithms/shortest_paths/unweighted.html) makes this distinction and chooses between complete BFS layers. Each search retains its own distance labels and predecessor records, so a meeting can be checked and reconstructed independently.

```mermaid
flowchart LR
  s[Source 0] --> a[1: forward distance 1, reverse distance 1]
  s --> b[2: forward distance 1, reverse distance 1]
  a --> t[Target 3]
  b --> t
```

With edges 0→1,0→2,1→3,2→3, the target has no outgoing edges but has two predecessors. Searching its successors would falsely exhaust that side; reversing edges reaches 1 and 2 and gives a length 2 path. In the shared reference, each frontier is one distance layer. It expands a complete chosen layer, takes the minimum meeting distance among its candidates and combines forward/reverse predecessor records into an original-direction route with edge identities.

Before the first contact, the two fully discovered balls are disjoint. A shorter path fitting entirely within their combined radii would force an earlier intersection. Increasing one completed radius by one therefore makes first contact a shortest-path certificate under the unweighted layer invariant. Arbitrary per-vertex alternation or weighted edges needs a different argument; choosing fewer frontier vertices is a heuristic, not a guarantee of minimum edge work when their degrees differ.

```python
from graph_models import Graph
from advanced_models import bidirectional_bfs

graph=Graph(4,[(0,1),(0,2),(1,3),(2,3)],directed=True)
route=bidirectional_bfs(graph,0,3)
assert route.cost==2 and route.vertices[0]==0 and route.vertices[-1]==3
assert all(graph.edges[i][:2]==(u,v) for i,u,v in zip(route.edge_ids,route.vertices,route.vertices[1:]))
assert bidirectional_bfs(graph,3,0) is None
assert bidirectional_bfs(graph,1,1).vertices==(1,)
```

The [shared graph implementation](../examples/advanced_models.py) returns route witnesses with both vertex and edge identities. Its reverse-index construction and unit-weight validation already cost `O(V+E)` on the explicit graph, and its worst-case traversal/storage are also bounded by `O(V+E)`. A branching-tree estimate `2b^(d/2)` is a model of balanced search growth, not a measured speedup or a guarantee for arbitrary graphs. Weighted bidirectional methods such as [bidirectional Dijkstra](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.shortest_paths.weighted.bidirectional_dijkstra.html) have their own distance and stopping conditions; a heuristic A* join is not justified by the BFS proof.

## Where the middle does not come for free

An eight-digit black-box lock with only accept/reject feedback does not expose a state after four digits that can be matched against a backward state. Merely naming two halves does not avoid testing complete guesses. In contrast, the classical double-encryption argument has known plaintext/ciphertext and an available encryption/decryption computation: enumerate `E_K1(P)` and compare it with `D_K2(C)`. A hit supplies candidate key pairs, which must be verified against additional known pairs. Menezes, van Oorschot and Vanstone derive this time–memory tradeoff in [*Handbook of Applied Cryptography*, §7.2](https://cacr.uwaterloo.ca/hac/about/chap7.pdf).

Birthday reasoning concerns collisions among random samples. Here the halves are enumerated and compatibility is tested deterministically. Hash-table collisions are handled by the map; they are not the desired target equality and do not provide the correctness proof. A three- or four-way split still needs an efficient combination stage; it does not by itself imply a `2^(n/3)` or `2^(n/4)` algorithm.

For nonnegative bounded sums, pseudo-polynomial DP can be preferable when its numeric state range is small; with signed inputs, account for the full reachable interval or a sparse state representation. “Large target” and “small n” are workload descriptions, not proofs that DP is impossible. [[backtracking]] can exploit problem-specific bounds or constraints, while an approximation method changes the answer contract. Choose the exact objective, adequate partial state, efficient join and available resources together.

## Checks, practice and research roots

The programs validate half entries and witness indices against full combination enumeration; closest, feasible, exact, equal-size and equal-average objectives have separate oracles. Four-array counts are compared with Cartesian products, and one-array witnesses with four-position combinations. Negative compensation, missing feasibility, zeros, duplicate sums, early budgets and arbitrarily large arithmetic are explicit cases. The graph integration checks directed reverse edges, unreachable targets and path witnesses against the unit-edge API. Run `python3 100-foundations/cs-fundamentals/examples/check_mitm.py` from the vault root to execute the Python cases and complete Kotlin/Java chapter programs.

Work through 4Sum II (454), Closest Subsequence Sum (1755), equal-count partition (2035), same-average splitting (805) and one-array 4Sum (18) with the correct distinctness and output contracts. Derive the predecessor bound with a negative compensating half, then explain why count buckets repair the `[1,2,3,6]` counterexample. Finally compare an indexed-list join with a graph-frontier meeting: which state is stored, what equality means and what proves coverage differ.

Ellis Horowitz and Sartaj Sahni's [*Computing Partitions with Applications to the Knapsack Problem* (1974)](https://api.crossref.org/works/10.1145/321812.321823) is the historical research root. For broader algorithms, use Cormen, Leiserson, Rivest and Stein's *Introduction to Algorithms*, fourth edition; [Cormen's author/errata page](https://www.cs.dartmouth.edu/~thc/) supplies the edition route. Continue with [[binary-search-pattern]] for additional boundary-search problems or [[dp-patterns]] for alternative reusable states.
