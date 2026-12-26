---
title: "Writing a Technical Chapter That Teaches"
aliases:
  - "Шаблон обучающего материала (Deep-Dive)"
created: 2026-02-09
modified: 2026-11-01
type: reference
status: published
tags:
  - topic/cs-fundamentals
  - type/reference
  - level/beginner
related:
  - "[[cs-fundamentals-overview]]"
  - "[[100-foundations/cs-fundamentals/_meta/learning-path]]"
reading_time: 15
difficulty: 2
---

# Writing a Technical Chapter That Teaches

Build a chapter around a question the reader will be able to answer. Develop the idea through a concrete case, establish the conditions that make it correct, and give the reader a way to use and challenge it, with examples, code, visuals and references that contribute to the same learning objective.

This guide defines coverage obligations and a practical authoring process. Choose headings and paragraph order to suit the subject and its prerequisites. A short runnable program can introduce an unfamiliar mechanism, while a mathematical definition may be the clearest starting point for a reader who already has the necessary vocabulary.

## Begin with the reader and the required result

State the intended reader's starting knowledge and the change in capability the chapter should produce. “Understand hash tables” is too broad to assess. “Explain why equal bucket numbers do not establish key equality, and preserve two colliding keys in a map” identifies an observable task. Link a prerequisite when the explanation actually uses it, with a short reason for following the link.

Introduce a concrete problem before expanding the vocabulary. Specify the input and output, including duplicates, empty cases, ownership and any relevant numerical domain. A lookup might need a Boolean, a stored value, every matching record or the original position. Those outputs require different information and sometimes different resource bounds.

Use a familiar comparison when it helps the reader construct the right model. A stack of plates can illustrate last-in-first-out access, but the stack interface defines which operations are available; physical plates do not prove a complexity bound. Explain where an analogy stops and introduce the actual representation and operations before relying on them.

Plain language should preserve necessary distinctions. Keep a technical term when it names an important idea, define it at the point of use, and show the behavior it describes. Requiring every subject to sound suitable for a five-year-old would conceal prerequisites and make some precise explanations worse.

## Develop an explanatory thread

A useful chapter connects motivation, definition, mechanism, correctness, cost and application. It can interleave these elements. For example, trace one insertion, name the collision that appears, explain the stored-key comparison, and then derive the consequences for lookup. This keeps the formal vocabulary attached to an event the reader can inspect.

The following diagram describes relationships in an explanation, rather than prescribing a heading for every box. The worked state makes the contract concrete; the argument explains why the state supports the answer; a changed task tests whether the reader can transfer that argument.

```mermaid
flowchart LR
  A[Reader question and prerequisites] --> B[Precise input and output contract]
  B --> C[Worked state and executable example]
  C --> D[Correctness and resource argument]
  D --> E[Counterexample and changed task]
```

Use descriptive headings that help someone find the relevant reasoning. Keep paragraphs focused on one developing point, with transitions that explain why the next point matters. A glossary or comparison table is useful when it lets the reader compare genuinely parallel items; a sequence of labels and isolated facts can obscure the argument.

A short opening summary can help returning readers orient themselves. Add one when it states the mechanism and its important conditions accurately. It should not promise a universal complexity bound or repeat the same summary under several different headings.

## Record metadata without inventing review status

Follow [[frontmatter-standard]] and [[english-language-standard]]. Use a real selected status, a numeric difficulty within the vault's level convention, and quoted internal links. Obsidian documents that internal links in text and list properties need surrounding quotes. A bare double-bracket expression can instead be interpreted as a YAML collection. [Official properties documentation](https://help.obsidian.md/properties)

This is a valid example for the worked topic below. Set dates from the actual file history when creating another chapter; keep the material as a draft until its review is complete.

```yaml
---
title: "Hash Buckets and Exact Keys"
created: "2026-11-01"
modified: "2026-11-01"
type: deep-dive
status: draft
lang: en
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/beginner
prerequisites:
  - "[[arrays-strings]]"
related:
  - "[[hash-tables]]"
difficulty: 3
teaches:
  - "A shared bucket does not establish key equality."
unlocks:
  - "[[hash-tables]]"
---
```

Language, factual review, executable verification and publication status describe different work. Updating the prose changes `modified`; it does not automatically refresh a source access date or verify a product's current capability. Record what was actually checked and preserve the date and scope of historical examples.

Keep the metadata useful for navigation. A prerequisite should explain knowledge needed here, while a forward connection should explain what the reader can do next. Avoid generating links to nonexistent topic placeholders merely to populate a field.

## A complete worked passage

The copyable Markdown example below combines a small scenario, a complete program, a boundary condition and an explanation of the result. Its outer fence uses four backticks because the contained Python block uses three. This preserves the literal example when the guide itself is rendered. [Obsidian code-block guidance](https://help.obsidian.md/syntax), [CommonMark fenced blocks](https://spec.commonmark.org/0.31.2/#fenced-code-blocks)

````markdown
# Hash Buckets and Exact Keys

Suppose we want to retrieve a value using its string key. A bucket number
can identify a place to look, but the lookup must still distinguish keys
that share that place. This classroom function makes such a collision
visible using the sum of Unicode code points.

```python
def classroom_bucket(key, capacity):
    if not isinstance(key, str):
        raise TypeError("key must be a string")
    if type(capacity) is not int or capacity <= 0:
        raise ValueError("capacity must be a positive integer")
    return sum(ord(character) for character in key) % capacity

assert classroom_bucket("apple", 10) == 0
assert classroom_bucket("ab", 10) == classroom_bucket("ba", 10) == 5
assert "ab" != "ba"
assert classroom_bucket("", 10) == 0

values = {"ab": 42, "ba": 99}
assert values["ab"] == 42
assert values["ba"] == 99

try:
    classroom_bucket("ab", 0)
except ValueError:
    pass
else:
    raise AssertionError("zero capacity was accepted")
```

The two unequal keys have the same code-point sum, so they reach the same
classroom bucket. A map that retained only the bucket number would lose
the distinction between their values. A correct map preserves the key
information needed to resolve that collision.

The function above is independent of Python's runtime string hash. The
dictionary demonstrates retaining both complete keys; the fixed bucket
numbers do not describe its internal layout. The classroom function visits
every code point in the key, so that work grows with key length. Hash
construction, key equality and collision handling all belong in the cost
model. See [[hash-tables]] for complete implementation and analysis.
````

Here is the exact collision in the classroom calculation. The diagram shows a many-to-one mapping, without pretending to reveal a runtime dictionary's internal storage.

```mermaid
flowchart LR
  A[Key ab] --> B[Code-point sum 195]
  C[Key ba] --> B
  B --> D[Modulo capacity 10]
  D --> E[Bucket number 5]
```

Ask the reader to predict what a map keyed only by bucket number would retain after the second insertion. Then require an explanation of the information needed to retrieve both original values. The counterexample exposes a plausible wrong generalization and connects it to the correct representation.

## Explain the mechanism, proof and cost together

Name the state that survives each operation and the invariant it maintains. For a scan, explain which elements have been processed and which candidates remain. For a recurrence, define the state and evaluation order. For a mutable index, distinguish the underlying data, the mapping into its representation and the state owned by its query engine.

Show a representative transition in enough detail to justify the next state. Include a boundary case that would invalidate a tempting shortcut: equal hashes, touching interval endpoints, an absent path, duplicate identities or a value outside a native integer range. A trace illustrates the argument; the proof must still explain all permitted inputs.

State the cost model before presenting a table of bounds. Distinguish expected cost under stated assumptions, amortized cost across an operation sequence, and worst-case cost over permitted inputs. For instance, a dynamic-array-backed stack can have amortized constant push cost while an individual resize performs linear work. [[stacks-queues]] develops the representation-specific reasoning.

Count preprocessing, predicate evaluation, allocation, retained state and materialized output when they matter. In a hash-table example, a single bucket calculation is not the entire lookup, and long-key hashing or equality may add work. A classroom hash designed to expose collisions does not establish a good distribution for expected constant lookup.

Use numerical comparisons only with a declared basis. An operation-count model can compare visits or comparisons without assigning seconds to them. A measured benchmark needs the input distribution, environment, method and limitations that let another reader interpret the result. Avoid converting an asymptotic difference into an invented wall-clock speedup.

## Make code independently usable

Include the imports, definitions, inputs, output or assertions, and invocation context required to run a published example. Label a partial fragment explicitly and link to its complete implementation. A class declaration with omitted operations cannot demonstrate insertion or lookup, and a comment-only language block adds no runnable behavior.

Choose a language because it clarifies the mechanism or an important semantic difference. When offering Kotlin, Java and Python versions, check each version's equality, arithmetic, indexing, ownership and library behavior independently. Equivalent goals can require different implementations; changing syntax alone does not establish equivalent contracts.

If your example uses a native integer type, include an input whose intermediate arithmetic reaches its limit, explain how that limit affects comparison or reconstruction, and show why the corrected representation preserves the intended result even when the final answer would fit.

Comments should explain a nonobvious choice, invariant or representation constraint. Ordinary names and straightforward statements can explain themselves. A comment on every line often hides the few decisions that need attention, while an incorrect “why” comment can make valid code harder to understand.

Show the baseline and optimized approach when the comparison teaches a real tradeoff. Explain which work is removed, what extra state is retained and which assumptions enable the change. Run the exact published program and compare small results with a suitable independent reference; checking a different file does not validate a copied example whose arithmetic or boundaries have changed.

## Use Markdown and visuals for specific learning tasks

Choose a visual because it clarifies a relationship that prose alone makes difficult to follow. A state diagram can distinguish current state from pending work; a sequence diagram can show responsibility and order; a tree can expose parent-child dependencies. Label the entities, direction, units and endpoint conventions needed to interpret it. If colors distinguish states, preserve that distinction with labels or shapes as well, so the argument still makes sense when a reader prints the page in grayscale, has difficulty distinguishing the colors, or uses another theme.

Mermaid diagrams belong in `mermaid` fences, and Obsidian also supports mathematical expressions through MathJax. Use a formula when it states the invariant or bound more precisely, then explain its symbols and consequences. An equation or a diagram should participate in the reasoning. [Official advanced syntax](https://help.obsidian.md/advanced-syntax)

For quantitative figures, retain the data or generator, label axes and units, and distinguish model counts from measured runtime. For every visual, check the actual rendered result for missing labels, crossed responsibilities, clipping and legibility. A source parser can confirm syntax without establishing that the picture teaches the right relationship.

A foldable question callout can keep an answer available while giving the reader room to make a prediction. The minus sign below collapses the answer by default in Obsidian. [Official callout syntax](https://help.obsidian.md/callouts)

> [!question]- Why does a successful render leave work to do?
> Rendering checks the presentation. The invariant, implementation, examples and stated assumptions still need their own checks. Inspect the picture and test the behavior it claims to represent.

Keep ordinary explanatory prose visible. Reserve callouts for material whose distinct role helps the reader, rather than putting every paragraph in a colored box. When exporting, inspect the target renderer: wiki links, callouts, mathematics and diagrams depend on the supported Markdown dialect and extensions.

## Align practice with the promised capability

Check the fit between the promised capability and the actual task. Biggs describes constructive alignment through objectives, teaching activities and assessment; here, that means the practice should require the reasoning or behavior the chapter promises to develop. A recall question alone cannot establish that someone can repair an implementation. [Original article abstract](https://link.springer.com/article/10.1007/BF00138871)

Give each exercise a learning purpose. A prediction question can test a state model, a repair task can expose a boundary error, and a changed requirement can test transfer. Include an answer or verification route that explains the relevant reasoning, so the learner can diagnose a mistake.

For the worked example, begin with the two colliding keys, then ask how a bucket-only mapping fails. Next compare retaining complete keys with retaining only fingerprints. A later task can choose a better classroom hash and investigate its distribution on a declared input family, without mistaking a small experiment for a universal guarantee.

Select counterexamples carefully. An incorrect variant should fail for the reason the chapter discusses, and the correction should address that reason. Do not make an exercise difficult by omitting an essential precondition or withholding the information needed to interpret the result.

Connect the exercise to another chapter with an explanation of the relationship. [[hash-tables]] deepens collision resolution; [[arrays-strings]] supports the representation; [[problem-solving-framework]] develops the reasoning process. [[100-foundations/cs-fundamentals/_meta/learning-path]] helps select the next prerequisite or application.

## Research, review and revise

Start by identifying the reader, the required capability and the claims that need evidence. Design a coherent explanation, develop its examples, use them with a learner or an independent review process, then evaluate the result and revise it. These activities form an iterative authoring workflow; they need not become a fixed sequence of reader-facing sections or require one particular research tool.

Use official documentation for current interfaces and capabilities, original papers for research claims, and author or publisher records for publication identity. A catalogue can identify a book without verifying its argument. A successful HTTP response can contain only a loading shell or an unrelated destination; read the relevant content before using it as evidence.

Place a source near the claim it supports and record the version, date and relevant scope when those affect interpretation. If a source only establishes identity or a selected passage was read, retain that distinction in the audit. Feynman's [*Cargo Cult Science*](https://calteches.library.caltech.edu/51/2/CargoCult.htm) provides a useful reminder to make the evidence available for scrutiny, including details that could undermine an interpretation.

Research can inform a design choice without proving that every topic needs the same heading order, analogy or picture. Richard E. Mayer's [*Multimedia Learning*](https://doi.org/10.1017/CBO9781139164603) is a further reading route; publication identity alone is not a review of the book's findings. [[cognitive-load-theory]], [[learning-complex-things]] and [[deliberate-practice]] connect related learning questions.

Before marking the chapter ready, assess four things together: whether its prose develops the promised explanation, whether its claims have suitable evidence, whether its actual examples work under their stated contracts, and whether its rendered structure supports understanding. Update the navigation and exact review record to reflect completed work. Preserve unresolved questions as questions, and use feedback to improve the next revision.

[[cs-fundamentals-overview|← CS Fundamentals]] · [[100-foundations/cs-fundamentals/_meta/learning-path|Learning route →]]
