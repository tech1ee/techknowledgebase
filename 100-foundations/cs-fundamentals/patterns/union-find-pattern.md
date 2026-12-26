---
title: "Union-Find Pattern (Disjoint Set Union)"
created: 2025-12-29
modified: 2026-10-31
type: deep-dive
status: published
difficulty: intermediate
confidence: high
cs-foundations:
  - disjoint-set-data-structure
  - path-compression
  - union-by-rank
  - inverse-ackermann
  - connected-components
prerequisites:
  - "[[arrays-strings]]"
  - "[[recursion-fundamentals]]"
  - "[[graphs]]"
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/intermediate
  - pattern
  - interview
related:
  - "[[dfs-bfs-patterns]]"
  - "[[graphs]]"
reading_time: 40
---

# Union-Find Pattern (Disjoint Set Union)

An undirected network receives connections one at a time. After each addition, clients ask whether two vertices can reach each other. Rebuilding a search tree for every query repeats work, but retaining every path is unnecessary when the answer is only yes or no. **Union-find**, also called disjoint-set union or DSU, maintains the partition into connected components as those components merge.

Start with [[arrays-strings]] and the component model in [[graphs]]. The implementation below is iterative; [[recursion-fundamentals]] helps explain the familiar recursive compression formula but is not required to run it. [[dfs-bfs-patterns]] provides the traversal alternative, and [[minimum-spanning-tree]] develops the greedy application in more depth.

## A partition, not a routing table

For a fixed universe `0..n−1`, every element belongs to exactly one nonempty set. Different sets have no members in common, and their union is the universe. Initially each vertex is a singleton. `find(x)` returns its current representative; `union(x,y)` combines the two sets and reports whether a merge occurred. Connectivity is `find(x) == find(y)`. Reflexivity, symmetry and transitivity make this an equivalence relation. Princeton's [connectivity model](https://algs4.cs.princeton.edu/15uf/) develops these assumptions explicitly.

Think of islands connected by newly built bridges. Once A reaches B and B reaches E, A reaches E; the bridges do not have to be direct. A school friendship analogy needs the same care: a chain of acquaintances connects a group without implying that every pair are personal friends. Similarly, electrical graph connectivity says nothing by itself about voltage, capacity or whether a station is operating.

A parent-pointer forest represents the partition. A root points to itself, and every other element eventually reaches exactly one root. These pointers are internal bookkeeping. A union can attach representatives that have no direct edge in the original network; following DSU parents is therefore not a route through that network. Keep an adjacency structure or an accepted-edge forest separately when a caller needs paths or explanations.

The representative can change after a union. It is not necessarily the lowest vertex, an account owner, a group leader or the power station. If a component needs a stable semantic value such as its minimum member, maintain that value as root metadata and combine it whenever roots merge. Component size has this role; stale metadata at former roots must not be read as a current component total.

### A complete five-element trace

Initialize `parent=[0,1,2,3,4]`, all ranks zero and `count=5`. With the first root winning rank ties, `union(0,1)` gives `parent=[0,0,2,3,4]` and rank 0 becomes 1. `union(2,3)` independently gives `parent=[0,0,2,2,4]` and rank 2 becomes 1. The final `union(1,3)` first finds roots 0 and 2, attaches 2 below 0 and raises rank 0 to 2. Its parent array is `[0,0,0,2,4]`; the sets are `{0,1,2,3}` and `{4}`.

```mermaid
flowchart LR
  subgraph merged[Component of size four]
    a1[1] --> a0[0: root, rank 2]
    a2[2] --> a0
    a3[3] --> a2
  end
  a4[4: separate singleton]
```

Now `find(3)` follows two parent links, `3→2→0`, and rewrites the visited pointers to 0. The array becomes `[0,0,0,0,4]`; the partition and component count do not change. Repeating `union(0,3)` returns false and leaves count at 2. Decrementing count for every call would invent nonexistent merges. In general, `count = n − successful_merges`, so retrieving the maintained count takes constant time, including count 0 for an empty universe.

## Why the forest stays shallow

A naive union that always attaches one root under the other can create a chain. Finding its deepest element then takes linear time. Two different improvements address this problem: a linking rule limits future growth, and path compression shortens paths already encountered.

**Union by size** attaches the smaller component below the larger. Whenever a vertex's depth increases because its component is attached, its new component has at least twice as many members. Its depth can increase at most `floor(log₂ n)` times. This establishes logarithmic worst-case finds even without compression, as in Princeton's [size-linked implementation](https://algs4.cs.princeton.edu/15uf/WeightedQuickUnionUF.java.html).

**Union by rank** uses a historical height bound instead of the exact number of members. Singleton rank is 0. The lower-rank root goes below the higher-rank root; on a tie, choose either root and increase its rank by 1. A root of rank r has at least `2^r` members. Because ranks strictly increase along parent pointers and cannot exceed floor(log₂ n), every root path has logarithmic length. After compression, rank remains an upper bound, not the actual height. A tall, small component can have higher rank than a larger, shallow component: rank and size are different quantities.

Full path compression walks to the root, then traverses that same path again to redirect every visited element to the root. It does not flatten unrelated branches. For example, before `find(7)` the forest below has parents `[0,0,0,2,0,4,4,6]`. Only 7, 6 and 4 lie on that query's route. Afterwards the parents are `[0,0,0,2,0,4,0,0]`; nodes 3 and 5 keep their previous parents. The highlighted nodes lie on the query path; the unhighlighted branches retain their links.

```mermaid
flowchart TB
  subgraph before[Before find 7]
    direction BT
    b1[1] --> b0[0]
    b2[2] --> b0
    b3[3] --> b2
    b4[4] --> b0
    b5[5] --> b4
    b6[6] --> b4
    b7[7] --> b6
  end
  subgraph after[After find 7]
    direction BT
    c1[1] --> c0[0]
    c2[2] --> c0
    c3[3] --> c2
    c4[4] --> c0
    c5[5] --> c4
    c6[6] --> c0
    c7[7] --> c0
  end
  before -->|find 7| after
  classDef queried fill:#dbeafe,stroke:#1d4ed8,stroke-width:2px
  class b0,b4,b6,b7,c0,c4,c6,c7 queried
```

Princeton also provides [two-pass full compression](https://algs4.cs.princeton.edu/15uf/WeightedQuickUnionPathCompressionUF.java.html) and [rank linking with path halving](https://algs4.cs.princeton.edu/15uf/UF.java.html). Halving redirects nodes to grandparents during the walk; it is a different update schedule from full compression, with the same usual amortized bound when combined with the appropriate linking heuristic. The code here uses full compression to make each changed pointer easy to trace.

With n≥1 singleton elements, initialization and m subsequent find/union operations take `O(n + m α(n))` total time when rank or size linking is combined with compression. The inverse Ackermann function α grows so slowly that practical instances have a tiny value. Its exact small numerical value depends on the chosen definition, so neither an arbitrary “atoms in the universe” threshold nor the notation justifies a literal worst-case constant-time guarantee. One individual find can still cost `O(log n)`.

The logarithmic depth proof above does not prove the inverse-Ackermann theorem. That stronger analysis charges pointer traversals across rapidly growing rank ranges over a whole sequence. Compression alone can still encounter a long path on its first query; dropping the linking rule does not preserve the combined guarantee. [[big-o-complexity]] explains amortized analysis and the distinction between a sequence bound and an average over random inputs.

## A runnable Kotlin implementation

This fixed-universe API rejects negative sizes and out-of-range vertices. It initializes every parent to itself rather than using an all-zero array, validates both endpoints before a union and returns a Boolean for actual merges. The two-pass find avoids recursion-stack dependence. `parents()` and `ranks()` return copies for explanation and debugging; taking either snapshot costs linear time and is not part of a normal find.

```kotlin
class UnionFind(n:Int) {
    init { require(n>=0) { "nonnegative size required" } }
    private val parent=IntArray(n){it}
    private val rank=IntArray(n)
    private val sizes=IntArray(n){1}
    var count=n
        private set
    private fun vertex(x:Int) { require(x in parent.indices) { "invalid vertex" } }
    fun find(x:Int):Int {
        vertex(x)
        var root=x
        while(parent[root]!=root) root=parent[root]
        var node=x
        while(node!=root) {
            val next=parent[node]
            parent[node]=root
            node=next
        }
        return root
    }
    fun union(x:Int,y:Int):Boolean {
        vertex(x);vertex(y)
        var a=find(x);var b=find(y)
        if(a==b)return false
        if(rank[a]<rank[b]) {val t=a;a=b;b=t}
        parent[b]=a
        sizes[a]+=sizes[b]
        if(rank[a]==rank[b])rank[a]++
        count--
        return true
    }
    fun connected(x:Int,y:Int):Boolean { vertex(x);vertex(y);return find(x)==find(y) }
    fun componentSize(x:Int):Int=sizes[find(x)]
    fun parents():List<Int> = parent.toList()
    fun ranks():List<Int> = rank.toList()
}

fun main() {
    val uf=UnionFind(5)
    check(uf.union(0,1)&&uf.union(2,3)&&uf.union(1,3))
    check(uf.parents()==listOf(0,0,0,2,4))
    check(uf.find(3)==0)
    check(uf.parents()==listOf(0,0,0,0,4))
    check(uf.ranks()[0]==2&&uf.componentSize(3)==4&&uf.count==2)
    check(!uf.union(0,3)&&uf.count==2)
}
```

The complete [Kotlin module](../examples/UnionFindAlgorithms.kt) also contains the grid and redundant-edge applications below. Keeping size as well as rank permits exact component-size queries; size is updated only at the surviving root. The main program exposes a useful counterexample: rank 0 remains 2 after the visible height becomes 1. Comparing `parent[1]` and `parent[3]` before compression would also give different parents inside the same component; connectivity must compare roots.

## From connectivity to useful algorithms

### Islands and activation streams

Flatten a rectangular grid with `id = row * columns + column`. In the original 3×3 example, land cells 0, 1, 4 join into one island, while cell 8 remains separate. Only land-to-land, four-directional edges count. Scanning right and down visits each undirected neighbor pair once; diagonal contact does not join islands.

The implementation creates a DSU entry for every cell, so water entries remain isolated singletons. Consequently `islands = uf.count − water_cells`. Counting all roots without removing these water components gives the wrong answer. Every row and symbol is validated before processing. The validation also covers ragged inputs whose first row happens to be empty. The grid is read without mutation.

```kotlin
import unionfindpatterns.numIslands
import unionfindpatterns.findRedundantConnection
fun main() {
    val grid=arrayOf("110".toCharArray(),"010".toCharArray(),"001".toCharArray())
    check(numIslands(grid)==2)
    check(grid.map{String(it)}==listOf("110","010","001"))
    val labeled=listOf(1 to 2,1 to 3,2 to 3)
    val zeroBased=labeled.map{(u,v)->u-1 to v-1}
    check(findRedundantConnection(3,zeroBased)==(1 to 2))
    check(findRedundantConnection(0,emptyList())==null)
}
```

For additions, activate a cell, increment the current island count and decrement it for each successful union with an active neighbor. Repeated activation does nothing, and two neighbors already in the same component must not cause two decrements. The Python reference implements this version separately:

```python
from union_find_models import island_counts
assert island_counts(1,3,[(0,0),(0,2),(0,1),(0,1)]) == (1,2,1,1)
assert island_counts(0,0,[]) == ()
```

For a single nonempty grid, [[dfs-bfs-patterns]] offers a simpler `O(rows × columns)` flood fill. The DSU version costs `O(rows × columns × α(rows × columns))`, with linear grid-sized storage. Zero-column inputs still require `O(rows)` shape validation; the Python row snapshot occupies `O(rows + rows × columns)` references. Its benefit appears when additions and queries are interleaved; ordinary DSU does not implement island removal. The activation reference still allocates the full grid universe and materializes the event list and returned counts; it is not an unbounded-memory streaming service. For a nonempty universe of N cells and T events, initialization and union work take `O(N + T α(N))` time, plus expected hash operations; arrays, active cells, event snapshots and output use `O(N+T)` references.

### Redundant edges need an undirected contract

Before inserting edge `(u,v)`, an existing path from u to v means the new edge closes an undirected cycle. Thus the first failed union identifies the first rejected edge. The Kotlin example converts one-based labels explicitly and returns `(1,2)` in zero-based coordinates, representing the original edge `(2,3)`. The Python `first_redundant` returns an input edge index, preserving identity even when equal endpoint pairs occur repeatedly.

A self-loop fails immediately. Two parallel edges between different vertices form a length-two cycle in a multigraph, so the second is rejected. For a simple connected tree plus one extra edge, rejection identifies the closing edge in the given input order. General inputs can have several rejected edges; “the redundant edge” requires the problem's tie and shape rules. Do not infer the vertex universe from the number of edges when arbitrary labels are allowed.

This test does not detect directed cycles. The directed triangle `0→1`, `0→2`, `1→2` is a DAG, but union-find rejects the third edge after forgetting directions. Use [[topological-sort-pattern]] for directed acyclicity and [[graph-algorithms]] for strongly connected components. Nor can DSU recover the original cycle's path after rejecting an edge; retain graph evidence when that witness matters.

### Accounts: model equality rather than names

For the account exercise, the rule is that an exact shared email token connects two records. A chain of overlaps merges transitively, while two unrelated records named John remain separate. One representation makes emails the DSU elements; the implementation here makes records the elements and maps each email to its first record. Both represent the same overlap partition, while record elements naturally retain name-only rows.

The first pass unions records sharing email tokens. A second pass groups every record by its final root, checks that all names in each component agree, deduplicates its email tokens and sorts them by Unicode code point. During that increasing-record scan, each newly encountered group is appended to an ordered list, so components are returned in first-input-record order without a component sort. This is a declared output policy, not a claim that DSU roots or hash iteration provide a stable order.

```java
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

public final class ChapterAccounts {
    private ChapterAccounts() {}
    private static final class DSU {
        private final int[] parent, size;
        DSU(int n) {parent=new int[n];size=new int[n];for(int i=0;i<n;i++){parent[i]=i;size[i]=1;}}
        int find(int x) {
            int root=x;
            while(root!=parent[root])root=parent[root];
            while(x!=root){int next=parent[x];parent[x]=root;x=next;}
            return root;
        }
        void union(int x,int y) {
            int a=find(x),b=find(y);
            if(a==b)return;
            if(size[a]<size[b]){int t=a;a=b;b=t;}
            parent[b]=a;size[a]+=size[b];
        }
    }
    private static int compareSymbols(String a,String b) {
        int i=0,j=0;
        while(i<a.length()&&j<b.length()) {
            int x=a.codePointAt(i),y=b.codePointAt(j);
            if(x!=y)return Integer.compare(x,y);
            i+=Character.charCount(x);j+=Character.charCount(y);
        }
        return Integer.compare(a.length()-i,b.length()-j);
    }
    public static List<List<String>> accountsMerge(List<List<String>> accounts) {
        if(accounts==null)throw new IllegalArgumentException("accounts required");
        for(List<String> row:accounts) {
            if(row==null||row.isEmpty()||row.stream().anyMatch(s->s==null||s.isEmpty()))
                throw new IllegalArgumentException("nonempty name and email tokens required");
        }
        DSU uf=new DSU(accounts.size());Map<String,Integer> owner=new HashMap<>();
        for(int i=0;i<accounts.size();i++)for(int j=1;j<accounts.get(i).size();j++) {
            String email=accounts.get(i).get(j);Integer old=owner.putIfAbsent(email,i);
            if(old!=null)uf.union(i,old);
        }
        Map<Integer,List<Integer>> groups=new HashMap<>();
        List<List<Integer>> ordered=new ArrayList<>();
        for(int i=0;i<accounts.size();i++) {
            int root=uf.find(i);List<Integer> members=groups.get(root);
            if(members==null) {
                members=new ArrayList<>();groups.put(root,members);ordered.add(members);
            }
            members.add(i);
        }
        List<List<String>> result=new ArrayList<>();
        for(List<Integer> members:ordered) {
            String name=accounts.get(members.get(0)).get(0);Set<String> emails=new HashSet<>();
            for(int i:members) {
                List<String> row=accounts.get(i);
                if(!name.equals(row.get(0)))throw new IllegalArgumentException("conflicting names in shared-email component");
                emails.addAll(row.subList(1,row.size()));
            }
            List<String> values=new ArrayList<>(emails);values.sort(ChapterAccounts::compareSymbols);
            values.add(0,name);result.add(List.copyOf(values));
        }
        return List.copyOf(result);
    }
    public static void main(String[] args) {
        var input=List.of(List.of("John","a","b"),List.of("John","c"),List.of("John","b","d"));
        if(!accountsMerge(input).equals(List.of(List.of("John","a","b","d"),List.of("John","c"))))
            throw new AssertionError("shared-email transitive groups");
        if(!accountsMerge(List.of(List.of("John"),List.of("John"))).equals(List.of(List.of("John"),List.of("John"))))
            throw new AssertionError("name-only records remain separate");
    }
}
```

Conflicting names in an overlap component cause an explicit error instead of silently overwriting a name. The records and tokens remain unchanged. Emails are opaque, case-sensitive strings here: no lowercasing, address validation or provider-specific alias normalization is inferred. In real entity resolution, a shared address can be a weak or incorrect signal; automatic transitive closure can amplify one false match into a large erroneous cluster. Store evidence and a review policy before treating this exercise as an identity system.

With A records and M email occurrences, at most M union attempts join the records. DSU work is `O(A + M α(A))`, plus expected hash-table work and token hashing/comparison costs. Name-only records stay singleton roots, while records with emails can each be charged to at least one of the M occurrences. For U distinct tokens, sorting output contributes at most `O(U log U)` comparisons; long strings have their own comparison cost. Storage includes the input snapshot in Python, record arrays, maps, memberships and output: `O(A+M)` references, not just two DSU arrays. The Java reference assumes its input is not mutated concurrently while it runs.

### Kruskal needs a greedy proof as well as cycle detection

DSU answers whether a candidate edge preserves acyclicity. It does not decide whether an edge is cheap. Kruskal first sorts edges by weight and then accepts exactly those joining different components. A cheapest edge crossing a current component cut is safe by the exchange argument in [[minimum-spanning-tree]]; that argument establishes optimality, while DSU establishes forest feasibility. Accepting arbitrary acyclic edges can produce an expensive tree.

The example uses the reviewed graph convention `(u,v,weight)` and returns input edge identities. It sorts a separate index list rather than the caller's edges. Negative weights are valid, self-loops are skipped, and parallel edges retain their individual identities. Disconnected inputs produce a **[minimum spanning forest](https://algs4.cs.princeton.edu/43mst/KruskalMST.java.html)**, with a component count; they must not be advertised as spanning trees.

```python
from graph_models import Graph
from union_find_models import UnionFind
from mst_models import Forest

def kruskal_forest(graph):
    if not isinstance(graph,Graph) or graph.directed:
        raise ValueError("undirected Graph required")
    uf=UnionFind(graph.size)
    chosen=[]
    for edge_id in sorted(range(len(graph.edges)),key=lambda i:(graph.edges[i][2],i)):
        u,v,_=graph.edges[edge_id]
        if uf.union(u,v):
            chosen.append(edge_id)
    return Forest(graph.size,sum(graph.edges[i][2] for i in chosen),tuple(chosen),uf.count)

result=kruskal_forest(Graph(4,[(0,1,-2),(1,2,1),(0,2,4)]))
assert (result.weight,result.edge_ids,result.components)==(-1,(0,1),2)
assert not result.is_tree
assert kruskal_forest(Graph(1,[])).is_tree
assert not kruskal_forest(Graph(0,[])).is_tree
```

The empty graph convention above deliberately does not call an empty forest a tree. A forest on V vertices with C components contains `V−C` accepted edges. Sorting E edge identities costs `O(E log E)`; DSU work and construction add `O(V + E α(V))`. The index array, graph, result and DSU occupy `O(V+E)` storage; exact large-integer weight arithmetic is an additional cost.

## Extensions change the invariants

### Ratios and other potentials

“Weighted union-find” can mean size-based linking or a different structure carrying relative values along parent links. Name the invariant explicitly. For ratio constraints, store `weight[x] = value(x)/value(parent[x])`, with root weight 1. A find must multiply the ratios along the path while compressing; updating parents without updating weights corrupts later queries.

Suppose finds return `(r_x,w_x)` and `(r_y,w_y)`, where `w_x=value(x)/value(r_x)` and similarly for y. To enforce `value(x)/value(y)=q`, attaching root `r_x` below `r_y` requires `weight[r_x] = q × w_y / w_x`. If the linking heuristic chooses the opposite direction, invert that factor. Derive this by substituting the two expressions into the constraint; multiplying q by the wrong endpoint weight reverses the relation.

```mermaid
flowchart LR
  x[x] -->|w_x| rx[r_x]
  y[y] -->|w_y| ry[r_y]
  rx -->|q times w_y divided by w_x| ry
```

```python
from fractions import Fraction
from union_find_models import RatioUnionFind
ratios=RatioUnionFind(4)
assert ratios.union(0,1,2)
assert ratios.union(1,2,3)
assert ratios.ratio(0,2)==6
assert ratios.ratio(2,0)==Fraction(1,6)
assert ratios.ratio(0,3) is None
assert not ratios.union(0,2,6)  # Existing consistent relation.
try:
    ratios.union(0,2,7)
except ValueError:
    pass
else:
    raise AssertionError("contradictory ratio accepted")
assert ratios.ratio(0,2)==6
```

The [exact Python reference](../examples/union_find_models.py) supports declared integer elements and nonzero rational values. Negative ratios are valid because nonzero rational products and inverses still satisfy the parent-weight invariant. It rejects contradictions and floating-point inputs. Python's [Fraction documentation](https://docs.python.org/3/library/fractions.html) explains why constructing a rational from a binary float need not reproduce the intended decimal. Rational multiplication and normalization have bit-length costs; the ordinary pointer-operation bound does not make arbitrarily large fractions constant-time. Noisy measured ratios need a separately chosen consistency policy, not exact equality.

The same idea extends to additive distances or parity. For online bipartiteness, a parity potential encodes the color difference to the representative; an edge inside a component can contradict the required opposite-color relation even though a plain DSU union merely returns false. The authored [DSU extension reference](https://cp-algorithms.com/data_structures/disjoint_set_union.html) derives distance and parity updates. These are richer constraints than saying that all connected vertices are equal.

### Rollback restores history, not arbitrary deleted edges

Ordinary path compression rewrites a query-dependent number of pointers. A rollback variant commonly disables it and links by size, recording only a successful union's changed child parent and surviving-root size. Finds then cost `O(log n)` in the worst case, a successful merge records constant many fields, and undoing k recorded merges takes `O(k)` time. This controlled history is easier to restore than an unlogged compressed forest.

```python
from union_find_models import RollbackUnionFind
history=RollbackUnionFind(4)
base=history.mark()
assert history.union(0,1)
branch=history.mark()
assert history.union(1,2)
assert history.count==2
history.rollback(branch)
assert history.find(0)==history.find(1)
assert history.find(0)!=history.find(2)
history.rollback(base)
assert history.count==4
```

```mermaid
flowchart LR
  a[Base: four singletons] -->|union 0,1| b[Mark: three components]
  b -->|union 1,2| c[Two components]
  c -->|rollback to mark| b
  b -->|rollback to base| a
  a -->|alternative union 2,3| d[New history branch]
```

The reference uses instance-bound marks with monotonically increasing history stamps, so a mark from a discarded branch cannot accidentally refer to a different branch at the same stack depth. Marks identify current prefixes; they are not a persistent data structure with arbitrary historical versions. Failed unions add no history entry. The current successful-union stack has at most `n−1` entries, although arbitrarily many externally retained marks still consume caller memory.

An arbitrary edge deletion cannot generally be translated into “undo the most recent union.” A rejected edge might become essential after another edge is removed. For deletions known in advance, reversing a deletion-only workload turns it into additions, provided edge multiplicities and initial state are handled correctly. For mixed offline updates, give each edge identity an active time interval, place intervals in a segment tree over query time, and roll unions back when leaving each time segment. The authored [offline deletion construction](https://cp-algorithms.com/data_structures/deleting_in_log_n.html) explains this reduction. Sleator and Tarjan’s [dynamic-tree paper](https://www.cs.cmu.edu/~sleator/papers/dynamic-trees.pdf) defines link and cut on a forest of vertex-disjoint trees. Maintaining connectivity in general online graphs additionally requires replacement-edge machinery when a tree edge is removed but another graph path remains.

### Equality, evidence and concurrent callers

A DSU can merge explicit equality constraints, then reject an inequality whose endpoints have the same root. It does not solve arbitrary order comparisons, arithmetic equations or structural type unification by itself. Type constructors, occurs checks and other constraints require additional logic. Likewise, a minimum spanning forest gives single-linkage connectivity at increasing thresholds, not a universal clustering objective.

Mutable parent, rank, size and count arrays are **not thread-safe** simply because union operations look small. Even find writes when it compresses. Two simultaneous unions can lose size/count updates or create invalid parent cycles without a correct synchronization protocol. A coarse lock around the entire operation is one starting design; specialized concurrent DSU algorithms require their own correctness and memory-model analysis. The examples are single-threaded references, not a parallel image-processing implementation.

For a static graph, DFS/BFS labels all components once in `O(V+E)` time; later label comparisons take constant time. Re-running a traversal for every static query is unnecessary. Choose DSU for incremental undirected equivalence, traversal for paths and static labeling, topological methods for dependency order, and dedicated dynamic connectivity machinery when deletions are essential. This choice follows from the requested answer and update model, not from a blanket claim that one method is always faster.

## Practice that tests the model

1. Trace the five-element example before and after `find(3)`. Explain why rank does not fall, size remains 4, count remains 2 and the DSU parent pointer is not a graph edge.
2. For Number of Provinces (547), merge declared undirected adjacency pairs. Reading a dense matrix already costs quadratic time, even if each union is cheap.
3. For Number of Islands (200) and Redundant Connection (684), state the neighborhood, indexing, loop/parallel-edge and input-shape contracts before coding.
4. For Satisfiability of Equality Equations (990), process all equalities before checking inequalities. Explain why accepting `a!=c` against an unfinished equality partition is not a complete decision procedure.
5. For Accounts Merge (721), preserve two same-name components and a name-only record; reject a conflicting-name overlap chain. Explain which rule is a problem assumption and which would need evidence in a real product.
6. For Number of Operations to Make Network Connected (1319), C components need C−1 connecting moves, not `n−C`. Under the movable-cable model, existing edges beyond a spanning forest provide `E−(n−C)` spare cables. There must be at least C−1 spares; otherwise report impossibility. State the separate empty/singleton convention.
7. For Longest Consecutive Sequence (128), compare DSU over present-value neighbors with a hash-set scan that starts runs only at values lacking a predecessor. Include hash lookup assumptions and duplicate-value handling rather than assuming DSU improves the expected linear alternative.
8. Add two parallel edges, remove one and ask connectivity. Explain why rollback of a single accepted merge loses information, then outline an edge-identity lifetime solution.

The executable checks compare operation prefixes against independently traversed graphs, all small binary grids against flood fill, record/email incidence against component searches, and spanning forests against subset enumeration. Latent nonzero rational assignments validate ratio queries across linking orders. Rollback checks restore every prefix and reject foreign or discarded marks. Run `python3 100-foundations/cs-fundamentals/examples/check_union_find.py` from the vault root; the driver also compiles the complete Kotlin and Java programs using cached local tools.

## Sources and further study

Robert E. Tarjan's [1975 set-union analysis](https://api.crossref.org/works/10.1145/321879.321884) and Tarjan and Jan van Leeuwen's [1984 worst-case analysis](https://api.crossref.org/works/10.1145/62.2160) are historical research roots. Earlier work includes [*An improved equivalence algorithm* (1964)](https://api.crossref.org/works/10.1145/364099.364331), so attributing the structure’s invention to the 1975 analysis is misleading. Princeton's implementations above provide inspectable algorithm bodies and scoped cost statements. For a textbook treatment, use Thomas Cormen, Charles Leiserson, Ronald Rivest and Clifford Stein's *Introduction to Algorithms*, fourth edition (2022); [Cormen's author page](https://www.cs.dartmouth.edu/~thc/) links the edition and errata. Consult the edition’s disjoint-set chapter alongside its errata.

Continue with [[minimum-spanning-tree]] for cut/exchange proofs, [[segment-tree]] for offline time decomposition, [[dfs-bfs-patterns]] for routes and component labels, or [[patterns-overview]] to choose another pattern. The essential distinction remains the maintained information: this structure remembers which sets have merged, while edges, paths, chronology and explanatory evidence require additional state.
