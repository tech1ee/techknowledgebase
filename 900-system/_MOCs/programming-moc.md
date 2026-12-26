---
title: "Programming MOC"
created: 2025-12-22
modified: 2026-11-06
type: moc
status: reviewed
lang: en
tags:
  - type/moc
  - topic/programming
---

# Programming practice map

This map connects **29 focused notes in seven groups**. For a worked narrative that connects the ideas through one change scenario, begin with [[programming-overview]]. The map is a navigation aid, not a claim that the notes are exhaustive or that reading them alone establishes mastery. Start with the question you need to answer; use the links to move from a principle to an example or from a local code change to its broader consequences.

## A useful route

If you are new to the section, begin with the design principles, then compare the patterns that implement them. Learn to recognize maintenance signals before choosing a refactoring. Add testing and error handling before moving into concurrency and build/runtime boundaries. You can enter at any point when solving a concrete problem; prerequisites are recorded on the individual notes.

## 01 — Design principles

These notes help decide where behavior should live, how types and objects collaborate, and how to keep a change local.

- [[oop-fundamentals]] — Objects, encapsulation, abstraction, inheritance, and polymorphism.
- [[solid-principles]] — The five SOLID principles and the conditions under which each is useful.
- [[clean-code]] — Naming, function boundaries, comments, formatting, and reviewable changes.
- [[dry-kiss-yagni]] — Avoiding needless duplication without building speculative abstractions.
- [[composition-vs-inheritance]] — Choosing composition, inheritance, or delegation for a concrete relationship.
- [[coupling-cohesion]] — Using coupling and cohesion to reason about change boundaries, not as standalone quality scores.

## 02 — Design patterns

Patterns name recurring collaboration shapes. Select one because it clarifies a real variation or dependency; do not add one merely to match a catalog.

- [[design-patterns-overview]] — The GoF families, intents, and questions for choosing a pattern.
- [[singleton-pattern]] — One instance, global access, initialization, and dependency-injection alternatives.
- [[factory-pattern]] — Moving construction choices behind a function or creation boundary.
- [[builder-pattern]] — Constructing values whose options or valid states need staged assembly.
- [[strategy-pattern]] — Supplying interchangeable behavior behind a stable contract.
- [[observer-pattern]] — Notifying interested consumers while managing subscription and delivery rules.
- [[decorator-pattern]] — Wrapping a component to compose additional behavior.
- [[adapter-pattern]] — Translating between interfaces that cannot be changed together.
- [[state-pattern]] — Making state-dependent transitions and behavior explicit.

## 03 — Code quality and change

A code smell is a prompt to inspect maintenance cost, not proof of a defect. Refactoring should preserve the behavior that callers rely on while making a future change easier to reason about.

- [[code-smells]] — Long methods, broad responsibilities, feature envy, and other signals to investigate.
- [[refactoring-catalog]] — Small transformations, their preconditions, and ways to verify behavior.
- [[legacy-code-strategies]] — Establishing observed behavior and creating safe seams in poorly tested systems.

## 04 — Testing

Choose tests by the behavior and boundary they can observe. A portfolio should provide useful feedback and confidence for the project's risks; there is no universal test-count ratio.

- [[testing-fundamentals]] — Test boundaries, feedback cost, portfolios, and behavior-focused design.
- [[tdd-practice]] — Red–Green–Refactor, when it helps, and when to change the feedback loop.
- [[mocking-strategies]] — Choosing among mocks, stubs, fakes, and spies based on the interaction under test.

## 05 — Errors and resilience

Represent expected outcomes and unexpected failures deliberately. Resilience policies address repeated or remote failures; they do not repair a wrong domain result.

- [[error-handling]] — Exceptions, result values, validation, and failure propagation.
- [[resilience-patterns]] — Deadlines, retries, circuit breakers, bulkheads, and fallbacks.

## 06 — Programming paradigms

Paradigms shape how state, effects, and concurrent work are expressed. Their vocabulary is useful when it explains a trade-off in the program at hand.

- [[functional-programming]] — Pure transformations, immutable data, higher-order functions, and effect boundaries.
- [[concurrency-fundamentals]] — Concurrency versus parallel execution, synchronization, ownership, and cancellation.

## 07 — Tooling and type foundations

Build and package tools decide what is compiled and which inputs are selected. Type systems constrain how values may be used within a language's rules. These boundaries interact, but they answer different questions.

- [[type-systems-theory]] — When type checks happen, how compatibility works, and which guarantees still require runtime or behavioral validation.
- [[build-systems-theory]] — Dependency graphs, task inputs, invalidation, and build caches.
- [[dependency-resolution]] — Version requests, resolver policy, conflicts, lock state, and artifact integrity.
- [[module-systems]] — Compilation and package boundaries, visibility, published APIs, and dependency direction.

## Concepts that connect the groups

| Concept | Question it helps answer | Further reading |
|---|---|---|
| SOLID | Which responsibility or dependency is making this change hard? | [[solid-principles]] |
| Composition | Can behavior be assembled without creating an awkward subtype? | [[composition-vs-inheritance]] |
| Coupling and cohesion | What changes together, and what should remain independent? | [[coupling-cohesion]] |
| Design patterns | Does a named collaboration clarify the variation in this design? | [[design-patterns-overview]] |
| Strategy and State | Is behavior selected by the caller or determined by internal state? | [[strategy-pattern]] · [[state-pattern]] |
| Observer | Who publishes, subscribes, owns delivery, and handles failure? | [[observer-pattern]] |
| Code smells and refactoring | What evidence suggests a change boundary needs attention? | [[code-smells]] · [[refactoring-catalog]] |
| Test portfolio and TDD | Which feedback loop can expose a mistake at acceptable cost? | [[testing-fundamentals]] · [[tdd-practice]] |
| Errors and resilience | Is this an expected outcome, a failure, or a recoverable remote fault? | [[error-handling]] · [[resilience-patterns]] |
| Types and runtime boundaries | What does the checker establish, and what must be validated at runtime? | [[type-systems-theory]] · [[type-systems-fundamentals]] |
| Build, dependencies, and modules | Which inputs are built, selected, and visible across a boundary? | [[build-systems-theory]] · [[dependency-resolution]] · [[module-systems]] |

## Related maps

- [[jvm-moc]] — JVM execution, memory, garbage collection, JIT compilation, and bytecode.
- [[kotlin-moc]] — Kotlin language features, coroutines, Flow, and platform use.
- [[architecture-moc]] — System-level boundaries and architecture patterns.
- [[android-moc]] — Android platform concepts and application practice.

## Navigation

- [[programming-overview]] — A prose introduction to the section and its reading routes.
- [[Home]] — The vault's main entry point.
- [[cs-fundamentals-overview]] — Algorithms, data structures, and problem-solving foundations.

The seven groups above contain 29 linked topic notes. The additional concept table and related-map links repeat or extend navigation; they are not part of that topic-note count.
