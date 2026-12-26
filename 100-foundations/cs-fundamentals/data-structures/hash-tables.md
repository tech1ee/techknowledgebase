---
title: Hash Tables
created: 2025-12-29
modified: 2026-10-31
type: deep-dive
status: published
difficulty: intermediate
prerequisites:
  - "[[arrays-strings]]"
  - "[[linked-lists]]"
  - "[[big-o-complexity]]"
teaches:
  - hash-and-equality-contracts
  - collision-resolution
  - expected-and-amortized-cost
  - universal-and-perfect-hashing
unlocks:
  - "[[trees-binary]]"
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/intermediate
  - interview
related:
  - "[[caching-strategies]]"
  - "[[sorting-algorithms]]"
  - "[[two-pointers-pattern]]"
reading_time: 55
---

# Hash Tables

A dictionary answers a question such as “what count belongs to this word?” A hash table implements that dictionary by selecting a small region of an array and searching within it. The selection is fast; it is not a proof that the requested key is there. Equality establishes that last fact.

Start with arrays, linked lists and [[big-o-complexity]]. Read through the chained implementation before the probability sections if hashing is new. The later sections explain which assumptions turn this mechanism into expected constant-time lookup, and which different guarantees universal, perfect and cuckoo hashing provide. A map is an abstract interface; a hash table is one possible representation.

## From a key to a mapping

Suppose a program counts requests by client identifier. A list of pairs makes every update search potentially all clients. A direct-address array avoids the search when identifiers are small integers in a dense, bounded range. It wastes space when the possible identifiers are sparse or enormous. Hashing compresses that key universe into a manageable bucket array.

Separate three operations:

1. Compute a **full hash** from the key, such as a fixed-width integer.
2. Reduce or mix that hash into a **bucket index** between zero and `capacity - 1`.
3. Compare the candidate **keys for equality** before returning or changing a value.

A library may combine the first two steps or cache an intermediate hash. Their conceptual difference still matters. Two unequal keys may have the same full hash. Different full hashes may also select the same bucket. Both situations need collision handling. An equal key must find the existing mapping rather than create a second one.

For an intentionally poor illustration, sum ASCII codes: `cat` produces `99 + 97 + 116 = 312`; `act` produces the same result. This demonstrates why summing characters cannot distinguish permutations. It is not an implementation recommendation. Unicode text also needs an explicit definition of its units and normalization, as explained in [[arrays-strings]]. A text identifier that the application considers equivalent must be normalized consistently before hashing and equality.

The pigeonhole principle explains why a general hash cannot be one-to-one when the key universe is larger than the available hash values or buckets. It does not say that every small input set has a collision. The job of a dictionary is to remain correct when collisions occur. [CMU’s hashing notes](https://www.cs.cmu.edu/~15122/handouts/lectures/12-hashing.pdf) develop this distinction from arrays and key equality.

### Equality is part of the data structure

The required implication is `equal keys ⇒ equal hashes`. The reverse implication is false. On the JVM, the strings `Aa` and `BB` have equal `String.hashCode()` results and remain different keys. An implementation that stores only hashes loses information and cannot implement an exact map.

A stored key must keep the equality and hash behavior on which its placement depends. This does not require every field in every key object to be immutable. A mutable field excluded from equality and hashing can be harmless. Changing a field used by those operations can strand the entry in the bucket selected by its old hash. The map may still contain an entry that an ordinary lookup can no longer find. [Java’s Object contract](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/lang/Object.html) and [Python’s data model](https://docs.python.org/3/reference/datamodel.html#object.__hash__) state the relevant requirements.

A list of mutable objects can be a value without causing this key-placement problem. A key containing such a list is another matter. Python rejects a list as a dictionary key, and a tuple containing a list is also unhashable. A frozen outer wrapper alone does not establish a suitable hash contract for all its contents.

### Presence is different from a value

If null is allowed, `get(key) == null` cannot distinguish “missing” from “present with null.” The same ambiguity affects a nullable old-value return from insertion or removal. Use a separate presence operation or an explicit result containing a found flag. Never test membership by the truthiness of a value: zero, false and empty strings can be legitimate values.

```python
from hash_models import ChainedTable

clients = ChainedTable()
clients.put("pending", None)
assert clients.contains("pending")
assert clients.get("pending") is None
assert not clients.contains("unknown")
```

The complete Python implementation is in [hash_models.py](../examples/hash_models.py). Its entry search compares a cached full hash and then key identity or equality. The identity branch preserves retrieval of the same object even for a Python value such as NaN that is unequal to itself. These language details belong in the contract rather than in a universal claim about every map.

## Separate chaining: make the mechanism visible

In separate chaining, each array position holds a collection of entries. Lookup chooses one collection and searches it. The collection can be a linked list, a small array or another representation. Calling every chain a linked list hides this design choice and its locality costs.

The teaching Kotlin table below uses small mutable lists, cached full hashes and a power-of-two capacity. It grows before an insertion would exceed a load of three quarters. That threshold is a policy chosen for this example. The Python and Java counterparts intentionally keep a fixed number of buckets so that load above one remains easy to observe.

```kotlin
import hashtables.ChainedTable

fun main() {
    val counts = ChainedTable<String?, Int?>()
    counts.put("known", 2)
    counts.put(null, null)
    check(counts["known"] == 2)
    check(counts.containsKey(null) && counts[null] == null)
    check(counts.put("known", 3) == 2)
    check(counts.size == 2)
    counts.validate()
}
```

The full implementation in [ChainedTable.kt](../examples/ChainedTable.kt) is deliberately short enough to read in one sitting. Its insertion has two distinct branches. An existing equal key changes only its value, preserving size. A new key may require a larger bucket array, then appends an entry and increments size. The search tests entry presence before inspecting a nullable payload. Removal locates and removes the matching entry, preserving its neighbors.

The invariants are concrete: `size` equals the total number of entries, each stored hash selects its entry’s current bucket, and the example’s load policy remains satisfied. The bounded table rejects growth beyond `maxCapacity` before mutation. Updating a key already present still succeeds at that bound. This resource limit makes failure behavior testable; it does not make the class a production map replacement. It provides no concurrent protocol, iterator contract or defense against expensive user equality methods.

For an integer hash, `abs(hash) % capacity` is unsafe on the JVM because `abs(Int.MIN_VALUE)` is still negative. The teaching implementation uses `Math.floorMod`. With a power-of-two array, a library can instead mix hash bits and mask with `capacity - 1`. A mask is a reduction rule, not an adequate hash function by itself.

The complete [Java counterpart](../examples/HashTableJava.java) uses `Objects.hashCode` and `Objects.equals`, so null keys and null values are explicit supported cases. Its fixed-capacity design makes collisions and replacement easy to inspect. All three versions are checked against standard maps under bounded sequences of insertions, removals and lookups; the tests also force all custom keys into one bucket. Correctness under collision is a requirement even when expected performance assumptions fail.

### What resizing changes

Let a key’s cached full hash be six. With four buckets, `6 mod 4 = 2`; with eight, `6 mod 8 = 6`. The key moves even though its full hash did not change. With simple modulo reduction, a hash previously in bucket zero of a four-bucket table cannot move to bucket one after doubling: the arithmetic rules out that transition.

```mermaid
flowchart LR
    H["Cached full hash: 6"] --> A["Capacity 4: bucket 2"]
    H --> B["Capacity 8: bucket 6"]
    A --> R["Allocate larger bucket array"]
    R --> B
    B --> E["Compare full hash and key equality"]
```

Redistribution must use the new index rule. It need not call every key’s user-defined hash function again when a suitable full hash is cached. In the pinned OpenJDK implementation discussed below, growth splits old bins using an additional hash bit. “Rehashing” is often used loosely for several such operations; identify whether the implementation recomputes hashes, moves entries, changes a seed or does all three.

One growth operation costs linear work in the number of moved entries and buckets. Geometric growth makes the total movement across a long sequence linear, yielding amortized constant resize work per insertion. It does not bound the latency of every individual insertion. Hash/equality cost and collision-chain work remain separate from that amortized argument. Repeated growth and shrinkage at the same threshold can thrash; a shrinking implementation needs a gap between its thresholds.

## Open addressing: an empty position is evidence

Open addressing stores entries directly in the bucket array. A collision starts a probe sequence. Linear probing examines consecutive positions, wrapping at the end; quadratic probing uses a quadratic displacement; double hashing derives a step from another hash. The chosen sequence must cover the required positions. For example, a double-hashing step must be relatively prime to the table size to visit every position before repeating.

Linear probing has good spatial locality but creates **primary clustering**: a run of occupied positions attracts more keys whose home positions fall inside it. Quadratic probing changes that pattern but does not automatically visit the whole array for arbitrary parameters. Double hashing reduces shared probe paths under suitable hash assumptions; it does not eliminate collisions or make a full table accept a new key.

Deletion exposes the central invariant. Insert integer keys zero and five into a capacity-five linear-probe table. Both start at position zero, so five moves to position one. If deleting zero changes its position to “never occupied,” a search for five stops too early. A **tombstone** says “continue searching; an earlier insertion may have passed through here.” An empty position says “this probe path has no matching key beyond this point,” under the insertion and deletion rules of this table.

```mermaid
flowchart TD
    P["Inspect next position in probe sequence"] --> S{"Position state?"}
    S -->|"Occupied"| K{"Equal key?"}
    K -->|"Yes"| F["Found mapping"]
    K -->|"No"| N{"Capacity positions inspected?"}
    S -->|"Deleted"| N
    S -->|"Never occupied"| A["Absent"]
    N -->|"No"| P
    N -->|"Yes"| A
```

An insertion can remember the first tombstone as a destination, but must continue far enough to discover an equal key already present. Immediately inserting into the first tombstone can create duplicate mappings. A complete traversal must stop after at most `capacity` positions, including when every position is occupied or deleted. Otherwise an unsuccessful lookup can loop forever.

```python
from hash_models import LinearProbe

table = LinearProbe(5)
table.put(0, "first")
table.put(5, "second")
assert table.remove(0)[:2] == (True, "first")
assert table.lookup(5)[:2] == (True, "second")
table.put(5, "updated")
assert table.size == 1
```

The model in [hash_models.py](../examples/hash_models.py) returns a found flag, value and probe count. It permits updates in a full table and refuses an additional distinct key. It uses exact integer keys to keep probing visible, rather than pretending this narrow hash rule is suitable for arbitrary objects. Production tables may avoid tombstones through backward-shift deletion or rebuilds. [Princeton’s linear-probing implementation](https://algs4.cs.princeton.edu/34hash/LinearProbingHashST.java.html), for example, restores a cluster after deletion instead of using this model’s tombstone policy.

## Cost: state the assumptions before the bound

Let `n` be the entry count, `m` the bucket count and `α = n/m` the load factor. Under a suitable uniform distribution, chaining has expected lookup cost `O(1 + α)` when hash and equality operations cost constant time. A chain can still contain all `n` entries. If hashing a length-`L` string scans the string, include that cost; a hash-table wrapper cannot turn an arbitrarily expensive key operation into constant work.

| Representation | Useful bound and condition | Failure mode to understand |
|---|---|---|
| Separate chaining | Expected `O(1 + α)` lookup with suitable hashing | One long chain gives linear lookup |
| Linear probing | Expected constant work at a suitable bounded load under appropriate hashing assumptions | Clustering and high occupancy make long scans |
| Two-home cuckoo table | At most two candidate positions for lookup in a valid basic layout | Insertion may evict repeatedly or require rebuilding |
| Static perfect hashing | Worst-case constant lookup after successful construction in the stated word/hash model | Construction, space and membership verification still matter |
| Balanced search tree | Logarithmic comparisons under its ordering contract | Comparison cost and range/ordering semantics differ from hashing |

A formula such as `1/(1-α)` belongs to a particular probing analysis, not every collision strategy. Linear-probing analyses distinguish successful and unsuccessful searches and require assumptions about hash behavior. They are not obtained by substituting a load into a generic table. [Princeton’s hashing chapter](https://algs4.cs.princeton.edu/34hash/) explains the models behind its cost discussion.

A chaining table can have `α > 1`: buckets can hold multiple entries. A one-entry-per-slot open-addressed table cannot hold more live entries than slots, and normally keeps substantial slack. Tombstones can make probing expensive even when live load is low. Track occupied-or-deleted positions as well as live entries when choosing a rebuild policy.

A load of 0.75 does not mark a universal performance cliff. Java’s default is an implementation/API policy with a time-space tradeoff, not a theorem for Python dictionaries, Swiss tables or every chained table. Memory overhead also depends on entry layout, pointers, metadata, allocator and unused capacity. A bucket count is not a byte count. Compare actual workloads and retained-memory measurements before recommending one implementation as faster or smaller.

### Why collisions appear early

Assume each of `n` distinct keys independently selects one of `m` buckets uniformly. The probability of no collision is

$$
P(\text{distinct buckets})=\prod_{i=0}^{n-1}\left(1-\frac{i}{m}\right),
\qquad
P(\text{collision})=1-P(\text{distinct buckets}).
$$

For `n > m`, collision probability is one. For the sparse regime, the common approximation is `1 - exp(-n(n-1)/(2m))`. The approximate half-probability threshold is `sqrt(2m ln 2)`, about `1.177 sqrt(m)`, rather than exactly `sqrt(m)`. The birthday model crosses one half with 23 draws into 365 buckets, while the square-root example of 100 draws into 10,000 buckets stays below that threshold. Real birthdays and real key hashes need not satisfy this idealized model.

![Exact birthday-model collision probabilities and a finite two-level layout](../figures/hash-probability-layout.svg)

The left panel computes the product exactly with rational arithmetic before plotting it. Its square-root-scale point is below the half-probability line. A collision somewhere in the table is also different from a long lookup: many isolated pairs can coexist with short chains. The right panel belongs to the static construction below; its counts are slots, not measured memory bytes or runtime.

## Universal hashing: move the randomness into the function

A universal family gives a pairwise guarantee. For any **fixed distinct keys** `x` and `y`, choose a hash function `h` at random from the family and require `Pr[h(x) = h(y)] ≤ 1/m`. The probability is over that choice of function. It is not a promise that every seed is good for every input.

For a fixed stored set of `n` keys and a fixed query, sum the collision indicators. Linearity of expectation bounds the expected number of colliding stored keys by roughly `n/m`, without requiring every indicator to be independent. This produces expected short chains. A bad seed can still exist. An adaptive adversary who learns the selected function and chooses keys afterward is outside this fixed-input statement.

The finite model uses prime `p = 17`, keys zero through sixteen, and functions `h(a,b,k) = ((a*k + b) mod p) mod m`, with nonzero `a` and all `b`. The checks enumerate all 272 seeds and every distinct key pair for the tested bucket counts. They also find colliding keys after each seed is selected. The latter exercise shows why reversing the quantifiers changes the claim. Enumeration of this finite universe is an example, not a proof for arbitrary machine integers.

Randomized table hashing, keyed defenses against hostile inputs and cryptographic hashing solve related but different problems. A stable content digest for a file, a password hash and a dictionary’s in-process bucket selector have different requirements. Python’s process-dependent string hashes are not persistent identifiers. [Python’s hash information](https://docs.python.org/3/library/sys.html#sys.hash_info) describes runtime hash parameters; the data-model documentation describes hash randomization. See the security material before choosing a hash for authentication or untrusted-input defenses.

## Perfect hashing: pay for a static set in advance

A perfect hash function places a particular set of member keys without collisions. It need not be injective on the entire key universe. It also does not prove that an arbitrary query belongs to the set. Unless another membership structure is supplied, store the key at the selected position and compare it with the query.

The two-level FKS construction uses `n` first-level buckets. If bucket `i` contains `nᵢ` keys, allocate `nᵢ²` secondary slots for it and choose a secondary function with no collisions among those members. Why does this not require quadratic space overall? Expand the square:

$$
\sum_i n_i^2 = n + 2\cdot\text{number of colliding member pairs}.
$$

A universal first-level family makes the expected value less than `2n`. Markov’s inequality then gives a constant probability of a first-level choice with total secondary space at most `4n`. For a bucket with `k` keys and `k²` slots, the expected number of colliding pairs is below one half; retrying can find a collision-free secondary choice. Under the relevant constant-time hash/word model, randomized construction has expected linear time and space, followed by worst-case constant lookup. [Avrim Blum’s universal and perfect hashing notes](https://www.cs.cmu.edu/~avrim/451f11/lectures/lect1004.pdf) give this argument and its assumptions.

Our executable `StaticPerfectMap` keeps the same two-level idea but **exhaustively searches a finite seed family**. It accepts only distinct exact integer keys from zero through sixteen. Do not attribute the general expected-linear construction bound to this exhaustive demonstration. Empty maps and empty first-level buckets are handled explicitly.

For member keys `[0, 4, 8, 12]`, the selected first-level function puts all four into one bucket. Sixteen secondary slots still meet `4n`. A collision-free secondary choice places the members. Nonmember sixteen can select the position occupied by zero: the stored-key comparison must reject it. The model also distinguishes a member whose value is `None` from a missing query.

A minimal perfect hash uses exactly `n` output positions for `n` member keys; “perfect” alone does not mean minimal. Dynamic insertion changes the static-set problem and may invalidate the chosen layout. A generated keyword lookup or immutable vocabulary can justify this preprocessing. An application with frequent arbitrary updates needs a different design or an explicit rebuilding policy.

## Cuckoo, Robin Hood and Swiss-table designs

In the basic two-home cuckoo scheme, a key has one candidate position in each of two arrays. Lookup checks those two positions. Insertion can evict a resident key into its other home, causing a chain of relocations. A cycle or an overfull component may require a new hash choice and rebuilding. Three distinct keys with the same two candidate positions cannot all fit, regardless of insertion cleverness. Thus constant candidate count for lookup is not an unconditional constant worst-case insertion guarantee.

Pagh and Rodler’s *Cuckoo Hashing* is the historical reading route; the [Crossref record search](https://api.crossref.org/works?query.title=Cuckoo%20hashing&rows=3) identifies their conference paper. The original-paper host was unavailable during this review, so its body is not used to support a precise load threshold or modern variant claim. The two-position argument above follows directly from the stated basic representation.

Robin Hood hashing changes insertion priorities. In its usual linear-probing form, an incoming key farther from its home can displace a resident closer to its own home. This redistributes displacement and can reduce variation in search distances under the relevant model. It does not make every adversarial key set have logarithmic worst-case lookup. Deletion must preserve the search rules, often through backward shifting or a carefully defined deleted-state policy. Pedro Celis’s [Robin Hood Hashing thesis](https://cs.uwaterloo.ca/research/tr/1986/CS-86-14.pdf) is a historical source: its title and abstract were inspected here, not every theorem in the scanned thesis.

Swiss tables use compact control metadata, including a small hash fingerprint, to filter candidate slots efficiently. A fingerprint match still needs full key equality: compressing a hash into a few bits cannot establish identity. [Abseil’s design note](https://abseil.io/about/design/swisstables) describes its group-oriented search and metadata. It is useful implementation reading, not evidence that every language’s map uses that layout or that one container wins every benchmark.

The common lesson is to ask where each design spends work: chain traversal, probe scanning, metadata filtering, displacement or preprocessing. Storage locality, stable references, iteration order, deletion frequency and hostile inputs can matter as much as a headline expected bound.

## Standard-library contracts in practice

### Kotlin: nullable values need a policy

`Map` is a read-only interface, not a guarantee that the underlying object can never change through another reference. `MutableMap` adds mutation. Select `HashMap` when its contract fits, and an explicitly ordered representation when order matters. Platform-specific implementation details should not become portable Kotlin claims.

```kotlin
fun main() {
    val values = mutableMapOf<String, Int?>("pending" to null)
    check(values.containsKey("pending"))
    check(values["pending"] == null)
    check(values.getOrPut("pending") { 7 } == 7)
    check(values["pending"] == 7)
}
```

The existing [`getOrPut`](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin.collections/get-or-put.html) treats a null result as requiring the default value. It does not preserve a present null as an already completed computation. A generic call on an ordinary mutable map is not a concurrency primitive; a concurrent-map overload has its own contract, including possible repeated default evaluation.

Kotlin 2.4 adds explicitly named alternatives. [`getOrPutIfMissing`](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin.collections/get-or-put-if-missing.html) preserves a present null, while [`getOrPutIfNull`](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin.collections/get-or-put-if-null.html) computes for an absent or null mapping. **Both require experimental standard-library opt-in in the tested Kotlin 2.4.21 compiler.** Availability does not make the helpers atomic.

```kotlin
@OptIn(kotlin.ExperimentalStdlibApi::class)
fun main() {
    val values = mutableMapOf<String, Int?>("pending" to null)
    var calls = 0
    check(values.getOrPutIfMissing("pending") { calls++; 7 } == null)
    check(calls == 0)
    check(values.getOrPutIfNull("pending") { calls++; 7 } == 7)
    check(calls == 1)
}
```

### Java: capacity, ordering and source boundaries

The current [HashMap API](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/util/HashMap.html) permits a null key and null values, does not promise iteration order and is not synchronized. Expected constant-time basic operations depend on appropriate hash dispersion. Iterating can depend on capacity as well as size, so excessive preallocation has a cost.

A constructor’s initial capacity is not necessarily the number of mappings that can be inserted before growth. At a default load of 0.75, capacity 1,024 corresponds to a threshold of 768 mappings. It is insufficient to infer “1,000 insertions without growth” from `new HashMap<>(1000)`. The public factory `HashMap.newHashMap(expectedMappings)`, introduced in Java 19, expresses the expected mapping count directly. The companion [factory example](../examples/ExpectedMappingsJava.java) executes on the installed JBR 21; the main Java teaching table executes separately on Java 17. Public population success is checked without reflection into resize counters.

Current OpenJDK internals use mixed hashes, power-of-two arrays, linked bins and conditional conversion to tree bins. In the [pinned JDK 27+20 source snapshot](https://raw.githubusercontent.com/openjdk/jdk/jdk-27%2B20/src/java.base/share/classes/java/util/HashMap.java), treeification considers thresholds eight and six and a minimum table capacity of 64. A small table may resize rather than treeify. These are snapshot details, not the general `Map` interface. The source also qualifies tree-search behavior: equal full hashes without a usable comparison order can require searching both branches. Do not conclude an unconditional logarithmic collision bound merely from the presence of a tree node type.

[`LinkedHashMap`](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/util/LinkedHashMap.html) offers encounter-order behavior, including an access-order mode useful for an LRU design. That does not by itself provide capacity eviction, expiration or concurrent cache coordination. [`TreeMap`](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/util/TreeMap.html) orders by comparison, supports ordered/range queries and has logarithmic basic operations. Natural ordering rejects null keys; a comparator that permits null can change that policy. Its ordering should be consistent with equality when the map is expected to obey the general equality-based map contract.

[`Map`](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/util/Map.html) methods also distinguish absence and null in different ways. `getOrDefault` returns a present null; `computeIfAbsent` may compute for a null mapping and does not insert a null computation result. Unboxing a retrieved null into an `int` throws. The executable Java conditions cover these cases, natural and null-friendly tree ordering, insertion and access order, mutable-key misuse and collision correctness. None of those tests executes a Java 27 runtime or certifies its internal tree layout.

### Python: order, hashability and defaults

Python dictionaries preserve insertion order. That is an observable language contract, unlike arbitrary sorting or a guarantee about bucket order. Updating a value does not move its key; deleting and reinserting can change encounter order. A set does not inherit the dictionary’s insertion-order guarantee. Equal numeric keys such as `True` and `1` identify the same dictionary entry.

Hashable does not mean “has no mutable fields.” It means the object supplies suitable stable hashing and equality behavior. Custom classes can violate that contract; the interpreter does not prove it for you. Process-dependent hashes also make serializing `hash(text)` a poor identifier scheme. See the [dictionary contract](https://docs.python.org/3/library/stdtypes.html#mapping-types-dict) and the data model before relying on those behaviors across processes.

For counters, `counts[word] = counts.get(word, 0) + 1` makes the update explicit. `setdefault` preserves a present null rather than treating it as absent, and its argument is evaluated before the call even when the key exists. A `defaultdict` factory runs for missing indexed access, not for `get`. A `Counter` returns zero for missing indexed keys, but this does not insert them or make membership true. [The collections documentation](https://docs.python.org/3/library/collections.html) specifies these distinctions. The tests execute on Python 3.14.4; current online documentation and local execution are separate evidence.

## Patterns: store exactly the evidence the next step needs

The worked Two Sum implementations in [[problem-solving-framework]] use a map from value to earlier index. Lookup happens **before** inserting the current element, ensuring two different positions. For input `[3, 3]` and target six, the second three finds the first. Inserting first could allow a key to match itself. Decide which answer is required when several pairs exist: any pair, earliest closing position or another deterministic tie policy. Widen arithmetic where the target-minus-value calculation can overflow.

A frequency map counts observations; a membership set answers whether any observation exists. They are not interchangeable when duplicates matter. For `[2, 2, 5]`, a set records two values and loses multiplicities. A top-`k` result adds another operation: count in expected linear input work, then choose among `d` distinct keys. Sorting all counts costs `O(d log d)` comparisons; a bounded heap can cost `O(d log k)` for suitable `k`. A hash table alone does not sort by frequency.

Grouping anagrams needs a canonical key under a stated alphabet and text policy. Sorting each word gives a simple key with total character-sorting cost `Σ O(Lᵢ log Lᵢ)`, plus key construction, hashing and output storage. A fixed-alphabet count vector can reduce per-word work to `O(L + A)` when alphabet size `A` and validation are explicit. A hash sum is not a valid canonical anagram signature because unrelated multisets can have the same sum. Normalization and case folding alter the intended equivalence relation; choose them from the application’s requirements.

For subarray sums, let `prefix[j]` be the sum before position `j`. An interval sums to `target` when two prefix totals differ by `target`. Store **frequencies** of earlier totals, beginning with one occurrence of zero. For each new total, add the frequency of `total - target`, then record the new total. The update order prevents counting an empty interval at the same position. With zeros, the number of valid intervals can be `n(n+1)/2`, so a wide result type matters. The checked Long-valued implementation and overflow example are in [[arrays-strings]]. A two-pointer window that depends on nonnegative values does not replace this method for arbitrary signed inputs.

For a sliding window of distinct values, the map can store the most recent position. Moving the left boundary to `max(left, previous + 1)` prevents it from moving backward. The repeated-letter input `abba` exposes a missing maximum. A set-based implementation instead removes values until the duplicate is gone. The two approaches store different evidence but must enforce the same distinct-window invariant. See the complete examples and Unicode-unit contract in [[problem-solving-framework]].

In a cache, the dictionary finds an entry while a linked order or another policy tracks eviction. In a database, a hash index helps equality lookup but cannot directly supply sorted range traversal like a tree index. Counting sort uses direct indexing into a bounded value domain; it does not inherently require hashing. These distinctions connect [[caching-strategies]], [[linked-lists]], [[trees-binary]] and [[sorting-algorithms]] without treating every fast lookup as the same data structure.

## Run, challenge and extend the examples

Run `python3 check_hash_tables.py` from the [examples directory](../examples/check_hash_tables.py). It executes the standard-library models, Java and Kotlin fixtures and complete chapter snippets using the specified local runtimes. Cached compiler dependencies remain read-only. The precise source, input hashes and visual evidence are recorded in [the chapter verification receipt](../../../900-system/_audits/hash-table-checks-2026-10-31.json).

The tests deliberately cover stored nulls, negative hashes, all-key collisions, capacity refusal, resizing, deleted probe positions, full-table updates, independent map traces and finite universal/perfect layouts. Large bounded enumerations remain samples within named tests; passing them does not establish a general asymptotic theorem. The probability model uses exact rational arithmetic and the figure reports computed quantities rather than benchmark results.

To check understanding, explain why these counterexamples fail before reading the corresponding code:

- A map reports membership using `get(key) != null` after storing a null value.
- A probe table turns a removed entry directly into a never-used position.
- An insertion uses the first tombstone without searching for an existing equal key.
- A static perfect map accepts a query solely because its output position is occupied.
- A complexity explanation assumes one collision implies linear lookup, or geometric growth implies every insertion has constant latency.

Then implement a small extension with an observable contract. Add a found/value removal result without losing null values; add a tombstone-rebuild threshold and show its effect on probe counts; or add a range-query requirement and explain why you would choose a different representation. Predict the outcome, construct a minimal counterexample and compare with the implementation. This is more useful practice than memorizing one load threshold.

For deeper study, Sedgewick and Wayne’s *Algorithms*, section 3.4, connects implementation and probabilistic analysis through the linked Princeton material. Blum’s notes supply the universal/FKS derivation. The original FKS work is associated with Fredman, Komlós and Szemerédi; universal hashing with Carter and Wegman. Use those roots to investigate the precise models rather than attaching their strongest conclusions to an unrelated production table. Celis and Pagh–Rodler provide historical routes into displacement schemes. Read the actual source and versioned API for the container you deploy, then measure the operations and key distributions your application performs.
