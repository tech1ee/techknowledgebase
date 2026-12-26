---
title: Tries and Prefix Indexes
created: 2025-12-29
modified: 2026-10-31
type: deep-dive
status: published
difficulty: intermediate
prerequisites:
  - "[[arrays-strings]]"
  - "[[hash-tables]]"
  - "[[trees-binary]]"
teaches:
  - prefix-path-and-terminal-state
  - alphabet-and-text-unit-contracts
  - deletion-and-prefix-counts
  - output-sensitive-completion
  - wildcard-and-board-search
  - compressed-prefix-indexes
related:
  - "[[string-algorithms]]"
  - "[[backtracking]]"
  - "[[dynamic-programming]]"
  - "[[architecture-search-systems]]"
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/intermediate
reading_time: 45
---

# Tries and Prefix Indexes

A trie indexes a key by following its units from the beginning. Keys with a common prefix share the same initial path. That makes prefix navigation a direct operation instead of a test applied independently to every key.

The useful question is not “is a trie faster than a hash table?” It is which operations the application needs: exact membership, existence of a prefix, enumeration, ranked suggestions, longest stored prefix or approximate matching. Each requires a different answer and sometimes additional state. This chapter defines those contracts before implementing them.

Read [[arrays-strings]] for text units and normalization, [[hash-tables]] for the child-map cost model, and [[trees-binary]] for traversal and topology. A trie can have many children at a node; it is not inherently binary. The examples below include both a narrow lowercase-ASCII array representation and a Unicode-scalar map representation.

## A path is a prefix; a terminal marker makes it a key

The root represents the empty prefix. An outgoing edge carries one unit from the chosen alphabet, and the destination node represents the state after consuming that unit. A node need not store the unit in a separate field: a child-array position or child-map key already labels the transition.

Insert `car`, `card`, `care` and `cat`. The path `c → a` is shared by all four keys. The state for `car` is terminal and also has children, because a stored key can be a prefix of another stored key. The state for `ca` exists but is not terminal.

```mermaid
block-beta
    columns 7
    space:3 ROOT["empty prefix: root"] space:3
    space:3 C["c: not terminal"] space:3
    space:3 A["ca: not terminal"] space:3
    space R["car: terminal"] space:3 T["cat: terminal"] space
    D["card: terminal"] space E["care: terminal"] space:3
    ROOT --> C
    C --> A
    A --> R
    A --> T
    R --> D
    R --> E
```

Exact membership follows the complete key path **and checks the terminal marker**. Prefix-path existence only checks whether the path exists. Consequently, inserting only `card` makes `hasPrefix("car")` true and `contains("car")` false. Omitting the marker conflates those two questions and makes the data structure accept prefixes that were never inserted.

The four-key example has six nonroot prefix nodes and seven nodes including the root. Counting “shared characters” is a way to understand structure; it is not a measurement of retained bytes. A diagram that counts `cat`, `car` and `card` as only four nodes has omitted distinct branch states.

### Empty strings and duplicates need explicit policies

The teaching trie is a set of distinct keys. Inserting an existing key returns false without increasing counts. Inserting the empty string marks the root terminal, and deleting it clears that marker without removing the root.

`hasPrefix("")` means the root path exists, so it returns true even in an empty trie. The existential question “is any stored key completed by this prefix?” can instead use `countPrefix(prefix) > 0`. On an empty trie that returns false. Autocomplete returns no values there. These behaviors are consistent once path existence and stored-key existence are named separately.

```kotlin
import tries.ScalarTrie

fun main() {
    val trie = ScalarTrie()
    check(trie.hasPrefix("") && trie.countPrefix("") == 0)
    trie.insert("card")
    check(trie.hasPrefix("car") && !trie.contains("car"))
    check(trie.insert("car"))
    check(!trie.insert("car"))
    check(trie.countPrefix("ca") == 2)
}
```

[TrieAlgorithms.kt](../examples/TrieAlgorithms.kt) and [trie_models.py](../examples/trie_models.py) contain the complete implementations. Their cached subtree counts include the node’s own terminal marker. Therefore the root count is the set size and a prefix count can be obtained without enumerating its descendants. Each successful insertion or deletion updates every node on its key path.

## Choose the alphabet before indexing text

A fixed 26-child array is suitable for the explicit alphabet `a` through `z`. It is not an array for all human-language letters. Validate the **whole input** before mutation so that an invalid final unit does not leave a partially created path. The supplied ASCII Kotlin and Java classes reject uppercase, accented letters and other out-of-domain input instead of silently normalizing it.

```kotlin
import tries.AsciiTrie

fun main() {
    val trie = AsciiTrie()
    check(runCatching { trie.insert("aA") }.isFailure)
    check(!trie.hasPrefix("a"))
    check(trie.insert("car") && trie.contains("car"))
}
```

Lowercasing alone cannot make every string belong to `a`–`z`: `É` lowercases to `é`, which still lies outside that array. A transformation that is useful for a product’s matching policy must be followed by validation against the actual storage alphabet. Rejecting input and normalizing it are different interface choices.

For a wider alphabet, a child map stores only present transitions. But `Map<Char, Node>` on the JVM indexes **UTF-16 code units**, not necessarily complete Unicode scalar values. An emoji outside the Basic Multilingual Plane occupies two Java/Kotlin `Char` positions. [Java’s String documentation](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/lang/String.html) states this representation and provides code-point operations.

The map-based examples here index Unicode scalar values: code points excluding surrogate code points. Kotlin materializes `String.codePoints()` and rejects an unpaired surrogate before modifying the trie. Python iterates its Unicode string and applies the same scalar-validity check. Supplementary emoji therefore take one transition in both implementations. The [Python string contract](https://docs.python.org/3/library/stdtypes.html#text-sequence-type-str) supplies its code-point sequence model.

A user-perceived character can still contain several scalars. Composed `é` is one scalar; `e` followed by a combining acute accent is two. A family emoji can contain several scalars as well. A wildcard defined as “one scalar” must not be advertised as “one visible character.” See [[arrays-strings]] for grapheme-cluster indexing when that is the required unit.

### Normalization, case folding and display are separate policies

The default trie is case-sensitive and stores raw scalar sequences. Canonically equivalent spellings remain distinct until the caller applies a consistent policy to **both** insertion and queries. [Unicode normalization](https://www.unicode.org/reports/tr15/) defines forms such as NFC; normalization is not an arbitrary instruction to discard accents or compatibility distinctions.

```python
import unicodedata
from trie_models import Trie

trie = Trie()
key = unicodedata.normalize("NFC", "e\u0301")
trie.insert(key)
assert trie.contains(unicodedata.normalize("NFC", "é"))
```

For caseless matching, [Python’s `casefold`](https://docs.python.org/3/library/stdtypes.html#str.casefold) is more extensive than lowercasing: `Straße` folds to `strasse`. A fold can change length, so offsets into a transformed key do not automatically identify positions in the original display text. Retain an original display value or an explicit mapping when the interface needs it.

The retrieved normalization specification is Unicode 18.0; the installed Python 3.14.4 runtime uses Unicode database 16.0. The examples check long-established composed/decomposed cases and do not claim that every current Unicode 18 table is implemented by that older runtime. Likewise, running a Java 17 normalization example is not evidence of all current Java 27 text capabilities.

Completion order below is increasing **scalar-value lexicographic order**, not locale-aware dictionary order or relevance. Sorting JVM strings directly can differ because `String.compareTo` compares UTF-16 units. The supplementary emoji versus U+E000 test makes that difference observable. Application collation and ranking need their own contract.

## Insert and delete without damaging shared paths

Insertion follows the key from the root and creates missing transitions before setting the terminal marker at its destination. If the marker was already set, report a duplicate rather than changing the set size or cached prefix counts. This distinguishes “a node was created” from “a key was added”: inserting `car` after `card` adds a key without creating its path.

Deletion first finds the entire key and confirms its terminal marker. If the path is absent or only a nonterminal prefix, return false without changing state. Otherwise clear the marker, update cached counts along the recorded path, then walk backward and remove child links whose subtrees contain no stored key. Stop when another key still needs the path. Return true because the requested key was removed, whether or not any ancestor was pruned.

```mermaid
flowchart LR
    F{"Requested key is terminal?"} -->|"No"| N["Return false; no change"]
    F -->|"Yes"| C["Clear terminal; decrement path counts"]
    C --> P{"Recorded nonroot child remains with zero stored keys?"}
    P -->|"Yes"| R["Remove link and step backward"]
    R --> P
    P -->|"No"| T["Return true: key was removed"]
```

Deleting `car` while `card` remains must keep the node for `car` as a nonterminal state. It is necessary structure, not wasted memory. Deleting `card` while `car` remains removes only the final `d` branch. Deleting the last key can prune everything except the root. Removing an empty key only changes root terminal state and counts.

A helper’s “may this node be pruned?” answer is not the public method’s “was the word removed?” answer. Returning the first Boolean all the way from the root can report false after a successful deletion. The checked implementations keep removal success separate from cleanup conditions, with an independent set oracle for mixed updates.

Pruning itself is a storage policy. Clearing a terminal marker can preserve correct membership even if unused nodes remain reachable, provided counts and prefix semantics are defined accordingly. It may retain unnecessary storage; calling every such choice a memory leak or deleting still-shared paths is misleading. These implementations promise pruning and validate that every nonroot node still leads to at least one stored key.

The core delete and completion routines are iterative, so a ten-thousand-unit key does not require ten thousand recursive calls. The path list for deletion still takes linear auxiliary space. The Kotlin scalar conversion also materializes an array, so its searches do not have constant auxiliary storage merely because the subsequent navigation loop uses one node variable.

## Prefix navigation is not free enumeration

Let `p` be prefix length in the chosen units. Reaching its state requires `O(p)` transitions under the appropriate child-lookup assumptions. Producing all completions then visits a subtree and constructs output strings. A single matching key with a million-unit suffix already disproves a bound that charges only for “one result.”

For the supplied sparse-map collector, a useful account is `O(p + V + S + B)`: `V` is the number of visited states, `B` the total emitted string length, and `S` the work of ordering child labels. Sorting at visited nodes costs a sum of `d log d` over their child counts. A fixed small alphabet can scan children in array order instead, paying for its slot scans. The output list retains the emitted strings; that storage is distinct from traversal state.

The collector uses a mutable path buffer and explicit traversal frames. It appends a unit while descending and restores the previous path length while returning. Each terminal emission copies the current path into the result. This avoids making a fresh whole-prefix string at every internal node. Sorting child labels provides the stated order; iterating an arbitrary child map alone does not.

```python
from trie_models import Trie

trie = Trie()
for word in ["cat", "care", "card", "car", "dog"]:
    trie.insert(word)
assert trie.completions("ca") == ["car", "card", "care", "cat"]
assert trie.completions("ca", limit=2) == ["car", "card"]
assert trie.delete("car")
assert trie.completions("ca") == ["card", "care", "cat"]
```

A result limit can stop traversal early, but does not guarantee constant work per result. The first result may lie far below the prefix, and an ordering implementation may sort a node’s children before emitting it. Cached subtree counts make **counting** a prefix cheap; they do not directly enumerate or rank its keys.

Ranked suggestions require scores, tie rules, freshness and possibly filters. One design caches bounded best candidates per state; another traverses a scored structure with a priority queue. Those choices add update and memory costs. A basic trie cannot establish how a particular search engine implements its live suggestions, nor justify a claim about milliseconds or daily search traffic. See [[architecture-search-systems]] for the larger serving and ranking problem.

## Costs depend on child representation and key work

Let `T` be the sum of stored key lengths and `Q` the number of allocated nodes. An uncompressed trie has at most `T + 1` nodes, often fewer because prefixes are shared. A dense `σ`-slot array at every node reserves `Θ(σQ)` child slots. Sparse maps retain present edges but add map/table/object overhead. Neither “26 pointers plus one Boolean” nor “one byte per character” describes actual whole-object retained memory across runtimes.

| Operation | Core work under suitable child access | Extra work to remember |
|---|---|---|
| Insert or exact lookup | Linear in key length | Text validation/conversion; map growth and key policy |
| Prefix-path existence | Linear in prefix length | Empty-root convention |
| Cached prefix count | Linear in prefix length | Ancestor count maintenance on updates |
| Delete with pruning | Linear path and cleanup | Recorded path storage; correct public success result |
| Complete a prefix | Prefix navigation plus traversal and output | Child ordering, output bytes and any ranking |
| Dot-wildcard lookup | Explored state/pattern pairs | Branching across existing children |

Array child access over a small fixed alphabet has a direct constant-time index. Sparse hash-map access carries expected-cost assumptions. A ternary search trie or another ordered child representation has a different transition cost. Building all keys has work proportional to their total processed length under the stated assumptions; it is not necessary to call that aggregate bound an amortized theorem when no deferred expensive operation is being analyzed.

A hash set’s expected constant number of table probes does not make hashing a newly supplied length-`m` string independent of `m`. A sorted array can find a prefix range with binary-search comparisons, then scan its matches, without reserving a node per prefix. Those comparisons and emitted strings still cost work. Use [[hash-tables]] and [[binary-search-pattern]] to compare like-for-like operations rather than a probe count against a character count.

For exact membership alone, a hash set or sorted array may be simpler. For a small collection, direct scanning may suffice without an arbitrary “under 100 words” cutoff. Shared prefixes do not guarantee smaller bytes, and sparse maps do not universally beat dense arrays. Measure the actual representation and key distribution if memory or latency determines the choice.

## Pattern one: a dot branches over one unit

The supplied `matches` function interprets `.` as exactly one scalar and every other unit literally. It is a small wildcard language, not a full regular-expression engine. This pattern API provides no escape syntax for a literal dot; exact `contains` remains available for arbitrary literal keys.

An ordinary pattern unit follows one child. A dot explores all present children at that state. Accept only when the pattern is exhausted **and** the reached node is terminal. Thus `c..d` can match `card`, while `...` cannot accept its nonterminal `car` prefix unless that word is stored too.

An emoji such as `😀` matches one dot in the scalar implementation, while `e` plus combining acute accent needs two. UTF-16-unit implementations would answer differently for supplementary characters. The branch count can grow sharply with wildcard positions; do not inherit exact lookup’s single-path linear bound. A finite trie bounds the explored existing states, but a large matching region is still large.

Approximate spelling search needs a richer state, such as a Levenshtein dynamic-programming row propagated along trie edges. Matching, substitution, insertion and deletion affect that row differently. Prune when the row proves the current prefix cannot lead to an answer within the edit threshold. Normalization, transpositions and grapheme distance are additional specification choices, not a consequence of adding a dot wildcard. See [[dynamic-programming]] and [[string-algorithms]].

## Pattern two: trie-guided search on a board

For a board and dictionary, carry both a board position and the trie state for the path already spelled. Looking up the next cell from the **current state** is one transition under the child-access model. Rechecking the entire growing prefix from the root at every step would repeat work. A missing transition prunes every continuation of that board path.

[The complete Python board example](../examples/trie_models.py) defines four-neighbor movement, one scalar per cell, no reuse of a cell within a word, distinct result words and preserved input. It rejects ragged boards or multi-scalar cells, accepts empty boards, and ignores empty dictionary keys because answers require a positive-length board path. A separate visited set avoids reserving a magic character such as `#`, so that character can be real board data.

The recursive backtracking routine restores its visited/path state in `finally`. Its depth is bounded by both cell count and maximum dictionary-key length, but a large permitted instance can still exceed runtime recursion capacity. These examples use bounded boards; an unbounded-input service needs explicit budgets or iterative backtracking. The basic trie’s iterative core does not magically make a different recursive algorithm stack-independent.

A trie reduces explored work through missing-prefix pruning; it does not make the board’s number of possible simple paths linear. A first move can choose among at most four neighbors, while later moves have at most three immediate non-backtracking choices; previously visited cells reduce those possibilities further. The dictionary’s actual prefixes determine how much of that search survives. A per-word, independently implemented path oracle checks all small binary boards against the trie-guided result.

Finding a terminal key does not justify deleting its children: a longer key may share that prefix. Deduplication can use a result set, as here, or a private terminal payload that is consumed after the first match. Mutating a shared dictionary, cached counts or terminal states requires its own ownership policy. It should not be hidden inside an ostensibly read-only query.

## Pattern three: combine suffix and prefix with an out-of-domain separator

Suppose a static dictionary query asks for the **largest original index** of a word with prefix `p` and suffix `s`. For each word and each suffix starting position, insert the unit sequence `suffix + separator + full_word`, updating the best original index at every traversed state. Query the path `s + separator + p` and read its cached best value; the query need not reach a terminal combined key.

A literal `#` separator is unsafe in an unrestricted alphabet and is invalid for an `a`–`z` child array. The complete `PrefixSuffixFilter` uses integer minus one as a transition label, outside the accepted Unicode-scalar domain. A word containing a literal `#` remains valid data. The dictionary is immutable after construction, and duplicate words use their later original index.

```kotlin
import tries.PrefixSuffixFilter

fun main() {
    val index = PrefixSuffixFilter(listOf("apple", "ample", "a#b"))
    check(index.query("a", "le") == 1)
    check(index.query("a#", "b") == 2)
    check(index.query("", "") == 2)
    check(index.query("missing", "") == -1)
}
```

A word of length `m` contributes `m + 1` suffix combinations, each with up to linear length, so construction can require `Θ(m²)` transition work per word and correspondingly large storage in the worst case. Query work is proportional to prefix plus suffix length under the transition model. This tradeoff is useful only if the update/query volume and space budget justify it. Separate prefix/suffix indexes and candidate intersection offer other tradeoffs.

## Compression changes both representation and algorithms

A radix or path-compressed trie replaces a nonbranching chain with a multi-unit edge label. That reduces node and pointer overhead, but edge labels must still be compared. A query prefix can end **inside** an edge; a prefix matcher must handle that case rather than insist on reaching a node boundary. Insertion can split an edge, and deletion can merge a remaining chain. Storing labels as slices into retained key data has different lifetime and memory costs from copying substrings.

A ternary search trie stores a unit with lower/equal/higher links; moving through the equal link consumes that unit of the key. Its character-selection structure is not the same as the three arbitrary children of a word-prefix state. [Princeton’s trie chapter](https://algs4.cs.princeton.edu/52trie/) and [TST source](https://algs4.cs.princeton.edu/52trie/TST.java.html) present both approaches. The accompanying [R-way TrieST](https://algs4.cs.princeton.edu/52trie/TrieST.java.html) uses an alphabet of 256, so it is not a drop-in implementation for arbitrary JVM Unicode strings.

[Leis, Kemper and Neumann’s Adaptive Radix Tree paper](https://db.in.tum.de/~leis/papers/ART.pdf) uses path compression and node forms adapted to fanout, including Node4, Node16, Node48 and Node256. Its byte-key representation and reported experiments belong to that design and workload. They do not prove that replacing every child map in a tutorial with an array always wins. Lexicographic byte order must also correspond to the application’s intended encoded-key ordering.

A minimal deterministic acyclic acceptor can merge states with the same **right language**, meaning the same accepted continuations. This goes beyond shared prefixes. [Jan Daciuk, Stoyan Mihov, Bruce W. Watson and Richard E. Watson](https://aclanthology.org/J00-1002.pdf) describe incremental construction of minimal acyclic finite-state automata. The result can be a DAG with shared states, so destructive pruning and cached counts from a proper-tree implementation cannot be transplanted unchanged. “DAWG” is used for related constructions in different texts; identify whether the source means a finite dictionary acceptor or a substring/suffix structure.

A trie is naturally a partial deterministic acceptor whose terminal nodes accept keys. Adding an implicit rejecting sink makes missing transitions explicit in a total DFA model. Aho–Corasick adds failure transitions for matching many patterns inside text; a suffix trie indexes suffixes and can require quadratic uncompressed space for a length-`n` input. Those structures answer different questions from ordinary dictionary prefix completion. Persistent version sharing and hash-array mapped tries likewise should not be confused with sharing textual key prefixes.

### Bit-prefix routing and kernel radix structures have their own keys

IP routing asks for the longest stored **bit prefix** matching an address, not necessarily a string key equal to the entire address. A lookup must retain the last applicable stored route while descending through more specific regions. Exact terminal membership alone cannot answer that question. [Linux’s LC-trie documentation](https://docs.kernel.org/networking/fib_trie.html) explains path and level compression for the IPv4 forwarding structure.

Kernel “radix” names also cover non-string indexes. [The XArray API](https://docs.kernel.org/core-api/xarray.html) maps integer indices to entries under its own storage and synchronization rules. Treating every kernel radix structure as a Patricia word dictionary confuses both key domain and operations. Morrison’s [PATRICIA bibliographic record](https://api.crossref.org/works/10.1145/321479.321481) identifies the historical paper; it does not establish the current implementation of every routing or memory subsystem.

## Practice: test semantics before claiming speed

Run `python3 check_tries.py` in the [examples directory](../examples/check_tries.py). The Kotlin scalar/ASCII implementations, Java ASCII class, Python core and board/filter examples are complete and executed under their stated domains. [The verification receipt](../../../900-system/_audits/trie-checks-2026-10-31.json) separates native cases, bounded oracle samples, source-only advanced structures and visual inspection.

Begin with terminal versus nonterminal paths, then empty keys and idempotent insertion. Delete a prefix of another key, delete the longer key, and delete the final key while checking both success and remaining structure. Add completion with a declared order and a limit, then wildcard tests that distinguish a scalar from a UTF-16 unit or a grapheme.

The later practice route covers word dictionaries, board search, replacing by the shortest stored root, prefix-value sums, words buildable one prefix at a time, ranked suggestions, word-break/concatenation DP, palindrome pairs and combined prefix/suffix filters. Each adds state or an invariant beyond the core trie. For example, prefix-value sums require applying the **difference** when replacing an existing value; otherwise repeated assignments inflate ancestor sums.

For books and roots, Sedgewick and Wayne’s *Algorithms*, section 5.2, supplies the linked R-way and ternary implementations. [NIST’s trie entry](https://xlinux.nist.gov/dads/HTML/trie.html) records the retrieval-based name, de la Briandais’s earlier work and Fredkin’s intended “tree” pronunciation; “try” is also common for verbal distinction. The [Fredkin metadata search](https://api.crossref.org/works?query.title=Trie%20Memory&rows=2) verifies *Trie Memory* without pretending the paper’s full text was read here. Neither pronunciation should be used as an unsupported test of technical understanding.

Continue with [[string-algorithms]], [[backtracking]] and [[dynamic-programming]] for the matching and search techniques, or [[segment-tree]] for a different kind of range-indexed tree. A useful encyclopedia connects these structures through their invariants while keeping their key domains and output contracts distinct.
