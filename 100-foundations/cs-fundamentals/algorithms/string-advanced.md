---
title: Advanced String Algorithms
created: 2026-02-09
modified: 2026-10-31
type: deep-dive
status: published
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/expert
related:
  - "[[string-algorithms]]"
  - "[[string-algorithms-advanced]]"
  - "[[tries]]"
  - "[[sparse-table]]"
prerequisites:
  - "[[string-algorithms]]"
  - "[[tries]]"
  - "[[arrays-strings]]"
aliases:
  - Продвинутые строковые алгоритмы (Suffix Array, Aho-Corasick)
reading_time: 55
difficulty: 8
---

# Advanced String Algorithms

Repeated string queries reward preprocessing, but different structures preprocess different things. Choose a suffix array when the text remains fixed and many later patterns will be searched against it; choose Aho–Corasick when the dictionary remains fixed and texts arrive for scanning, because those choices place preprocessing on opposite sides of the matching problem. Manacher compresses palindrome information around centres, while a suffix automaton groups substrings according to where they end. Their invariants explain both their power and their limits.

Read [[string-algorithms]] for token equality, KMP borders and safe separators, and [[tries]] for dictionary prefixes. Complete [Python implementations](../examples/string_index_models.py) cover all four structures; the [Kotlin companion](../examples/StringIndexes.kt) implements Aho–Corasick and Manacher. Python positions use code points and Kotlin/JVM positions use UTF-16 units. Neither companion silently normalizes text or treats every visible character as one token.

## A suffix array orders suffixes without storing their copies

For a text of length `n`, store the starting positions of its `n` nonempty suffixes in lexicographic order. `SA[r]` is a text position; `rank[i]` is the inverse mapping from a text position to its suffix rank. These are different coordinate systems, so confusing them can produce an apparently plausible index that answers the wrong query.

For `banana`, the suffix array is `[5,3,1,0,4,2]`, corresponding to `a`, `ana`, `anana`, `banana`, `na`, `nana`. The shortest suffix happens to be first here because its tokens compare that way; suffix arrays are not sorted by length. The mathematical empty suffix is excluded from the stored array, while the public matching API handles empty-pattern boundaries separately.

```mermaid
block-beta
  columns 4
  h0["Suffix rank"] h1["Text start SA[r]"] h2["Suffix"] h3["LCP with previous"]
  r0["0"] p0["5"] s0["a"] l0["0"]
  r1["1"] p1["3"] s1["ana"] l1["1"]
  r2["2"] p2["1"] s2["anana"] l2["3"]
  r3["3"] p3["0"] s3["banana"] l3["0"]
  r4["4"] p4["4"] s4["na"] l4["0"]
  r5["5"] p5["2"] s5["nana"] l5["2"]
```

### Doubling sorts pairs of already known ranks

Initially compress individual tokens to ordered integer ranks. If ranks distinguish the first `k` tokens of each suffix, a length-`2k` prefix is ordered by the pair `(rank[i], rank[i+k])`. A missing second block must compare below an existing block, because a shorter otherwise equal suffix comes first.

The companion reserves zero for a missing rank and shifts real ranks upward by one. Stable counting sort first orders the second key, then the first. Each round therefore costs `O(n)` after rank compression, and doubling needs `O(log n)` rounds. Replacing those two stable counting passes with an ordinary comparison sort gives `O(n log² n)` construction, rather than the same bound as radix doubling.

The [authored suffix-array derivation](https://cp-algorithms.com/string/suffix-array.html) develops doubling and counting-sort refinements. Some versions sort cyclic shifts after appending a least sentinel; this implementation directly sorts suffix-rank pairs and needs no forbidden input character. It handles NUL, punctuation and supplementary code points without pretending a literal `$` is absent.

The stored text, ranks, suffix positions and working counting arrays occupy `O(n)` slots. Initial alphabet sorting is `O(σ log σ)` for `σ` distinct tokens, within the overall `O(n log n)` construction bound. Materializing every suffix string instead would require quadratic total token storage; the small direct-copy reference is used only as a test oracle.

### Kasai reuses a lower bound on neighbouring prefixes

Use the convention `LCP[0]=0`; for `r>0`, `LCP[r]` is the common-prefix length of suffixes `SA[r-1]` and `SA[r]`. For `banana`, this gives `[0,1,3,0,0,2]`. Sources using the next neighbour may shift the array by one, so formulas and tests must use the same convention.

Kasai scans suffix starts in text order. After removing the first token of two suffixes that share `h` tokens, their tails still share at least `h-1`. The new suffix’s nearest lexicographic neighbour can preserve that lower bound, so the algorithm begins the next comparison at one less than the previously established height instead of restarting from zero.

Successful extensions increase the shared height, and each text-position step decreases it by at most one, apart from the reset at the boundary rank. The aggregate comparison count is linear. The [Kasai and coauthors record](https://api.crossref.org/works/10.1007/3-540-48194-X_17) identifies the 2001 LCP work; the executable implementation and direct adjacent-prefix oracle check the convention used here.

### Matching needs an interval and an output order

All suffixes beginning with a fixed nonempty pattern occupy one contiguous suffix-array interval. Two binary searches locate its lower and upper boundaries by comparing pattern tokens against the indexed text. Each comparison may examine up to `m` tokens, so ordinary search costs `O(m log(n+1))`, followed by `O(z)` to return `z` starts. It is not simply logarithmic in text length.

The default result follows suffix order. Searching `ana` in `banana` returns starts `3,1`, which are both correct; neither the first suffix-rank hit nor an arbitrary binary-search hit establishes the earliest text position. Requesting increasing text positions sorts the returned starts and adds `O(z log(z+1))` work.

```python
from string_index_models import SuffixIndex

index = SuffixIndex('banana')
assert index.sa == (5,3,1,0,4,2)
assert index.lcp == (0,1,3,0,0,2)
assert index.interval('ana') == (1,3)
assert index.find_all('ana') == (3,1)
assert index.find_all('ana', text_order=True) == (1,3)
assert index.find_all('') == (0,1,2,3,4,5,6)
```

The immutable index owns its suffix order and LCP array, so a caller cannot pass an unrelated or unsorted suffix array into a supposedly linear LCP routine. Its boundary-aware `lcp_suffixes(i,j)` scans the relevant LCP interval; this concrete method is linear in the rank gap. Adding an RMQ structure such as [[sparse-table]] would change preprocessing, memory and query costs.

### LCP explains both repeats and distinct substrings

A suffix of length `n-SA[r]` contributes that many candidate prefixes. Its first `LCP[r]` prefixes have already appeared among earlier suffixes, while its longer prefixes are new. To see why the immediately previous suffix is sufficient, observe that every suffix sharing a given prefix belongs to one contiguous lexicographic interval, so if any earlier suffix shares that prefix with the current one, the previous suffix must share it too. Summing the new contributions gives the number of distinct nonempty substrings:

`n(n+1)/2 - sum(LCP)`.

For `banana`, the result is `21-6=15`. This counts distinct token sequences, not occurrence spans. The longest repeated substring has length `max(LCP)` because any repeated prefix occurs in a contiguous suffix interval, whose neighbouring members witness at least that common length. Repeated occurrences may overlap; disallowing overlap is an additional constraint.

[Princeton’s SuffixArrayX source](https://algs4.cs.princeton.edu/63suffix/SuffixArrayX.java.html) offers another implementation with its own representation and rank-query contract. The suffix-array name alone does not make every builder radix doubling or every LCP query constant-time.

## Aho–Corasick indexes a fixed pattern dictionary

Insert each pattern into a trie. A state represents a dictionary prefix, and a failure link points to the longest proper suffix of that prefix which is also represented in the trie. After processing a text prefix, the current state identifies its longest suffix that remains a possible dictionary prefix.

For dictionary `he`, `she`, `his`, `hers`, the state `she` also ends the pattern `he`. After reading the next token `r`, the automaton follows the failure context `he` and continues to `her`; the trie need not contain a state named `sher`. The subsequent `s` reaches `hers`.

```mermaid
flowchart LR
  SH["sh"] -->|"e"| SHE["she: report pattern she"]
  SHE -.->|"failure and output context"| HE["he: also report pattern he"]
  HE -->|"r"| HER["her"]
  HER -->|"s"| HERS["hers: report pattern hers"]
```

The failure link is a fallback between states, not an additional consumed text token. In the diagram, the dotted edge explains the suffix context; the input is still the single sequence `ushers`. The [authored Aho–Corasick treatment](https://cp-algorithms.com/string/aho_corasick.html) connects this invariant to BFS construction, transitions and reporting.

### Output links avoid copying every inherited answer

A state stores only the IDs of patterns ending exactly there. An exit link points to the nearest failure ancestor with a local output. Reporting follows those exit links, so each visited output state produces at least one match and costs can be charged to reported results.

Copying all inherited output lists can be correct for one build, but its memory may grow quadratically. With patterns `a`, `aa`, …, `a^k`, the trie has `k+1` states, whereas copied inherited outputs contain `1+2+...+k` entries. The companion stores each pattern ID once and uses exit links instead. The text can still produce quadratically many actual matches, which cannot be emitted in linear total time.

Duplicate dictionary entries retain distinct IDs here: two copies of `a` are two patterns and generate two reports at each occurrence. This differs deliberately from the result-map policy of [[string-algorithms]], where equal pattern keys are coalesced. State the application’s identity contract before interpreting a match count.

### Dense transitions make the alphabet cost explicit

The companion compresses dictionary tokens to an alphabet of size `σ`, allocates a transition row per trie state, and completes missing transitions using BFS failure information. If `S` is the state count and `M` the total pattern length, construction uses `O(M + Sσ)` work after alphabet preparation and `O(Sσ + numberOfPatterns)` storage, including local outputs. A token outside the dictionary alphabet resets to the root.

The scan then performs one completed transition per token and follows output links for reported matches, giving `O(n+z)` scan-and-report work under the dictionary lookup model. Python/Kotlin hash maps provide expected lookup costs for alphabet compression and lookup, rather than a worst-case constant bound for every conceivable key implementation.

Sparse transitions save dense rows but require their own fallback, caching and construction analysis. “Use maps” does not by itself prove the same preprocessing bound. For a broad alphabet, `Sσ` can dominate memory even when the total trie edges are linear; a universal pointer-byte estimate detached from the actual runtime is not useful.

### A frozen index supports independent streaming matchers

The dictionary is copied and compiled once at construction. Queries do not add patterns, rerun build or append inherited outputs. Each streaming matcher owns its current state, consumed-token offset and initial-boundary status, while sharing the compiled index.

Empty patterns are supported as IDs at the root. They match boundary zero and each boundary after a consumed token. The first call emits the initial boundary once, even if its chunk is empty; later empty chunks consume nothing and emit nothing. Nonempty patterns may cross chunk boundaries, and independent matchers do not share query state.

```python
from string_index_models import AhoCorasick

patterns = ['he','she','his','hers','']
index = AhoCorasick(patterns)
matcher = index.matcher()
reports = matcher.feed('us') + matcher.feed('') + matcher.feed('hers')
nonempty = {(m.pattern_id, m.start, m.end) for m in reports if patterns[m.pattern_id]}
assert nonempty == {(1,1,4), (0,2,4), (3,2,6)}
assert sum(m.pattern_id == 4 for m in reports) == 7
assert index.search('ushers') == reports
```

```kotlin
import stringindexstudy.*

fun main() {
    val index = AhoCorasick(listOf("he", "she", "his", "hers", ""))
    val matcher = index.matcher()
    val reports = matcher.feed("us") + matcher.feed("") + matcher.feed("hers")
    check(reports.filter { it.patternId != 4 }.toSet() == setOf(
        Match(4, 1, 1), Match(4, 0, 2), Match(6, 3, 2)))
    check(reports.count { it.patternId == 4 } == 7)
    check(index.outputEntries == 5)
}
```

Reports use half-open `[start,end)` spans. Their order follows consumed endpoints, then the local/exit reporting chain; it is not a promise of ascending pattern IDs. [pyahocorasick’s official documentation](https://pyahocorasick.readthedocs.io/en/latest/) describes its own add/compile/iterator, key/value and endpoint conventions. Translate those contracts rather than assuming every Aho–Corasick library preserves duplicate pattern IDs or our span policy.

## Manacher stores palindrome radii, not a quadratic result list

An odd radius `d1[i]=k` represents the maximal palindrome `text[i-k+1:i+k]`, including its centre. An even radius `d2[i]=k` represents `text[i-k:i+k]`, centred between `i-1` and `i`. The companion computes these arrays directly, so it needs no literal separator or transformed-string boundary trick.

For `abba`, odd radii are `[1,1,1,1]` and even radii are `[0,0,2,0]`. The even centre at boundary two describes the whole string. Empty input produces empty arrays, zero occurrences and the longest span `(0,0)`.

```mermaid
block-beta
  columns 5
  h["Token index"] i0["0"] i1["1"] i2["2"] i3["3"]
  chars["Token"] a0["a"] b1["b"] b2["b"] a3["a"]
  odd["Odd radius"] o0["1"] o1["1"] o2["1"] o3["1"]
  even["Even radius"] e0["0"] e1["0"] e2["2: centre before token 2"] e3["0"]
  style e2 fill:#dbeafe,stroke:#1d4ed8
```

Maintain the palindrome interval reaching furthest right. A centre inside it can reuse the radius at its mirrored centre, but only up to the known right boundary; equality beyond that boundary is not established by symmetry alone. Compare outward from that capped radius, and extend the maintained interval when new equality is discovered.

This is an aggregate linear-time proof: successful comparisons that exceed known information advance the right boundary, and each centre contributes only bounded failed/boundary work. It does not mean a token participates in only one palindrome or that every token can be compared only once. The [authored Manacher analysis](https://cp-algorithms.com/string/manacher.html) distinguishes the odd/even conventions and mirror boundary.

Every radius also counts the palindromes at its centre, so the total occurrence count is `sum(d1)+sum(d2)`. That number can be quadratic: `a^n` has `n(n+1)/2` palindromic spans. The arrays remain linear; materializing every span cannot remain linear. The Kotlin count uses `Long` and is tested beyond `Int` range.

The longest palindrome is recovered from the largest corresponding span length, with earliest start breaking ties. This is a token palindrome: a code-point palindrome can differ from a UTF-16-unit palindrome, and neither automatically models grapheme equivalence. Bounds checks also allow direct centre expansion without outer separator tokens; separators are one implementation technique rather than a prerequisite for correctness.

```python
from string_index_models import manacher

result = manacher('abba')
assert result.odd == (1,1,1,1) and result.even == (0,0,2,0)
assert result.longest == (0,4) and result.count == 6
assert manacher('babad').longest == (0,3)
assert manacher('a'*100).count == 5050
```

```kotlin
import stringindexstudy.*

fun main() {
    val result = manacher("abba")
    check(result.even.contentEquals(intArrayOf(0, 0, 2, 0)))
    check(result.start == 0 && result.length == 4 && result.count == 6L)
    check(manacher("a".repeat(100000)).count == 5_000_050_000L)
}
```

Manacher is a standard way to compute these radii, not the only possible linear-time palindrome structure. Palindromic trees answer related but different questions about distinct palindromes and online extension. A DNA reverse-complement question also requires a different equality relation from an ordinary token palindrome.

## A suffix automaton groups equal ending-position sets

For a substring `x`, let `endpos(x)` be its occurrence ending positions. Substrings with the same `endpos` set share a state. In `ababa`, `b` and `ab` both end at positions `{1,3}`, while `ba` and `aba` end at `{2,4}`. Grouping those strings preserves occurrence information without storing every substring explicitly.

A state records `len[v]`, its maximum represented length, and a suffix link to a state representing the longest suffix outside its class. The lengths represented by a nonroot state are precisely

`len[link[v]]+1 .. len[v]`.

```mermaid
block-beta
  columns 4
  h0["Strings in one class"] h1["Ending positions"] h2["Length interval"] h3["Contribution"]
  a["a"] ae["0,2,4"] al["1..1"] ac["1"]
  b["b, ab"] be["1,3"] bl["1..2"] bc["2"]
  ba["ba, aba"] bae["2,4"] bal["2..3"] bac["2"]
  bab["bab, abab"] babe["3"] babl["3..4"] babc["2"]
  baba["baba, ababa"] babae["4"] babal["4..5"] babac["2"]
```

The number of distinct nonempty substrings is therefore `sum(len[v]-len[link[v]])` over nonroot states. Here the contributions sum to nine. A length-`n` text has at most `n(n+1)/2` distinct nonempty substrings, which is quadratic, not exponential. Although there can be quadratically many distinct substrings, they share at most `2n-1` states for `n>=2` and at most `3n-4` transitions for `n>=3`; those structural bounds explain why membership indexing remains compact even when enumerating the indexed language would require quadratic output. The empty index still has its initial state.

### Clones split a class without inventing a new occurrence

When appending a token, create a state for substrings ending at the new text position and add missing transitions along suffix links. If an existing transition reaches `q` with `len[q]=len[p]+1`, the new state can link to `q`. Otherwise a clone splits the class at `len[p]+1`.

The clone copies `q`’s transitions and former suffix link. Redirect the relevant transitions that formerly reached `q`, then link both `q` and the new state to the clone. Copy the transition map rather than aliasing it: later redirection must not accidentally mutate two states’ outgoing edges together.

A new ordinary state receives occurrence seed one because one new text ending was added. A clone receives seed zero because it reorganizes existing information rather than adding another ending. Process states by decreasing maximum length and add each count into its suffix-link parent; the companion obtains this order with counting sort, then freezes the final counts.

This completes occurrence counting instead of counting only terminal states or leaving a TODO. Reapplying propagation to already aggregated counts would double-count, so the public index is constructed once and repeated queries read the same finalized values. The [authored suffix-automaton treatment](https://cp-algorithms.com/string/suffix-automaton.html) develops end-position classes, cloning and occurrence propagation.

### Substring recognition and suffix acceptance are different

A labelled path from the initial state exists exactly when its label is a substring. To recognize suffixes as an accepted language, mark terminal states along suffix links from the last state; reaching an arbitrary state is insufficient. For `ababa`, `bab` labels a valid path but is not a suffix.

The companion exposes both `contains` and `is_suffix` so that the distinction can be tested directly. Empty text contains the empty pattern, which is also a suffix; the empty-pattern occurrence count is explicitly `n+1` boundaries. Nonempty pattern counts use the finalized state occurrence count.

```python
from string_index_models import SuffixAutomaton

index = SuffixAutomaton('ababa')
assert index.distinct_count() == 9
assert index.contains('bab') and not index.is_suffix('bab')
assert index.count_occurrences('aba') == 2
assert index.count_occurrences('') == 6
assert index.count_occurrences('!') == 0
assert index.count_occurrences('aba') == 2  # A repeat does not reaggregate counts.
```

With a fixed alphabet and constant-cost transitions, the standard construction is linear; dictionary transitions require their actual expected or logarithmic lookup model. A nontrivial suffix automaton has linearly many states and transitions, but this is not a promise that every object-heavy map representation is smaller or faster than a suffix array.

### Longest common substring scans with both state and length

Build the automaton for one text and scan the other. Track the current state and the matched length. When the next token has no transition, follow suffix links and shorten the tracked length to the fallback state’s maximum length; when a transition exists, extend the match by one.

Each successful extension increases the length, while fallback steps decrease it, giving an aggregate linear scan under constant-cost transitions. Preserve the endpoint of the best match to return a real common substring. This is **substring**, requiring contiguity, rather than the longest common subsequence problem taught in [[dynamic-programming]].

```python
from string_index_models import SuffixAutomaton, SuffixIndex

left = 'banana'
common = SuffixAutomaton(left).longest_common_substring('ananas')
assert common == 'anana'
assert SuffixAutomaton(left).distinct_count() == SuffixIndex(left).distinct_count() == 15
assert SuffixAutomaton('').longest_common_substring('abc') == ''
```

The implementation uses public query methods instead of a separate function reaching into private automaton fields. Both membership and occurrence queries cost proportional to pattern length under the transition lookup model; distinct counting scans the states, and finalization is part of construction.

## Select the preprocessing direction and representation together

| Structure | What is fixed | Useful result | Concrete qualification |
| --- | --- | --- | --- |
| Suffix array plus LCP | One text | Pattern intervals, repeated/distinct substrings | Radix doubling is `O(n log n)`; ordinary pattern comparison adds its length |
| Aho–Corasick | A dictionary | All dictionary occurrences in texts/streams | Dense construction/storage pays `Sσ`; reporting pays `z` |
| Manacher radii | One text | Longest palindrome and compact occurrence counts | Linear arrays represent potentially quadratic spans |
| Suffix automaton | One text, built by extension | Membership, occurrence counts, common substrings | Clones, terminal language and transition lookup model matter |
| Suffix tree | One text | Compressed suffix paths | Linear-time claims need an alphabet/model and a particular construction |

These structures overlap in capability, but one is not universally “more powerful” or a mandatory replacement for another. A suffix array may offer compact contiguous storage; an automaton may offer convenient state queries. Measure representative inputs, dictionary sizes, output density, alphabet and allocation overhead before claiming a production winner.

The [libsais project](https://github.com/IlyaGrebnov/libsais) documents induced-sorting suffix arrays, LCP, BWT/inverse BWT and optional OpenMP support. The library’s interfaces, workspace and input domains differ from this educational Python builder. Current documentation establishes available capabilities, while this chapter makes no execution or benchmark claim for that library.

Suffix arrays also connect to compression through BWT and to cross-document analysis through generalized indexing. Document boundaries need explicit treatment so a match cannot accidentally cross concatenated files. Plain substring matches are evidence of equal token sequences; they are not by themselves a semantic plagiarism, malware or biological-significance verdict.

## Roots and a path to deeper study

Historical algorithms should be identified by their actual records. [Aho and Corasick’s 1975 record](https://api.crossref.org/works/10.1145/360825.360855) and [Manber and Myers’s 1993 record](https://api.crossref.org/works/10.1137/0222058) establish those foundations. [Manacher’s 1975 paper](https://api.crossref.org/works/10.1145/321892.321896) has a title about the smallest initial palindrome; the title is not a claim that the paper contains this exact modern odd/even API.

[Ukkonen’s suffix-tree paper](https://api.crossref.org/works/10.1007/BF01206331) is dated 1995, not 1987. [Kärkkäinen and Sanders’s 2003 DC3 work](https://api.crossref.org/works/10.1007/3-540-45061-0_73) and [Nong, Zhang and Chan’s 2009 induced-sorting work](https://api.crossref.org/works/10.1109/DCC.2009.42) are different algorithms; merging them into “DC3/SA-IS, 2003” loses both attribution and method. These bibliographic records verify titles, authors and print dates rather than full-paper reading.

Use Gusfield’s *Algorithms on Strings, Trees, and Sequences* for the connection among structures, and the [USACO suffix-structure guide](https://usaco.guide/adv/string-suffix) as a route to further exercises. Begin by deriving `banana`’s suffix/LCP arrays and distinct count by hand. Then verify every dictionary report against direct matching, every palindrome radius against explicit spans, and each automaton occurrence count against text endings.

Run `python3 100-foundations/cs-fundamentals/examples/check_string_indexes.py` from the vault root for the [complete checks](../examples/check_string_indexes.py). They execute all chapter fragments and compare bounded exhaustive families with independent full-suffix, direct-start, palindrome-span and substring-set references. Deep repeated inputs check iterative behavior and output size. Native Kotlin covers dictionary matching and radii; suffix indexing and suffix-automaton queries execute in Python. Continue with [[number-theory]] or use [[cs-fundamentals-overview]] to choose another prerequisite branch.
