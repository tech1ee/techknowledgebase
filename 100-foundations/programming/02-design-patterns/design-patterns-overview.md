---
title: "Design Patterns: Choose by Intent, Then Check the Contract"
aliases:
  - "Design Patterns: классификация и выбор паттернов"
created: 2026-02-19
modified: 2026-11-06
type: concept
tags:
  - topic/programming
  - topic/design-patterns
  - topic/kotlin
related:
  - "[[singleton-pattern]]"
  - "[[factory-pattern]]"
  - "[[builder-pattern]]"
  - "[[strategy-pattern]]"
  - "[[observer-pattern]]"
  - "[[decorator-pattern]]"
  - "[[adapter-pattern]]"
  - "[[state-pattern]]"
  - "[[solid-principles]]"
  - "[[oop-fundamentals]]"
---

# Design Patterns: Choose by Intent, Then Check the Contract

A design pattern is a named way to reason about a recurring design problem. The name helps a team discuss **why** objects are arranged a certain way; it does not certify that the arrangement is correct, efficient, or needed. A pattern description is most useful when it connects a context, a pressure that changes the design, a possible structure, and the consequences of choosing it.

The classic GoF catalog groups 23 object-oriented patterns into creational, structural, and behavioral families. Treat that catalog as a vocabulary and a set of design examples, not a checklist for every application. Modern languages and libraries offer other ways to express some of the same intents. Sometimes those tools remove boilerplate; sometimes they also change the lifecycle, state, dispatch, or error semantics. Compare the contracts before calling two implementations equivalent.

## A practical way to reason about a pattern

Start from a concrete change or constraint, not from a pattern name. Ask which decision varies, which object owns the relevant state, what callers rely on, and what the simplest existing language or library feature can express. Only add a pattern-shaped boundary when it makes that contract easier to see, test, replace, or compose.

```mermaid
flowchart LR
    Problem[Observed change or constraint] --> Contract[Define caller-visible contract]
    Contract --> Variation[Identify what varies and who owns it]
    Variation --> DirectChoice{Can a direct API express it clearly?}
    DirectChoice -->|yes| Direct[Use the direct form]
    DirectChoice -->|no| Intent[Choose a pattern by intent]
    Direct --> Evidence[Test behavior and compare complexity]
    Intent --> Evidence
    Evidence --> Keep[Keep only if the boundary helps]
```

A useful review question is: **What becomes easier to change or understand, and what new work does the abstraction create?** For example, a Strategy can isolate a genuinely varying policy. It can also turn a one-line condition into an unnecessary file hierarchy. A Decorator can add an independently selectable behavior around a stable interface. It can also create a stack whose ordering and cache semantics are difficult to discover. See [[solid-principles]], [[composition-vs-inheritance]], and [[dry-kiss-yagni]] for related contract and maintenance questions.

## The three GoF families

The family names group the main design question. They do not prescribe implementation language or make the patterns within a family interchangeable.

| Family | Main question | Typical design pressure |
|---|---|---|
| **Creational** | How should a product or related products be selected and constructed? | Callers should not own every construction detail; related variants must stay consistent; or choices accumulate before a value is valid. |
| **Structural** | How should objects or types be connected while controlling the boundary? | Interfaces differ, behavior must be wrapped, or parts and groups need a shared view. |
| **Behavioral** | How should responsibilities, algorithms, or event flow be assigned? | A policy varies, state changes over time, or multiple participants need a defined communication path. |

The pattern is identified by its intent and contract, not merely by the class diagram. A lambda can implement a strategy-like choice without introducing a named Strategy class. An HTTP interceptor can resemble an ordered wrapper while also behaving like middleware. A `Proxy` may add access control, but the GoF Proxy intent differs from adding independent behavior with Decorator. Explain what the concrete code does before assigning a label.

## Catalog: 23 classic patterns and the problem each names

This table is an index, not 23 complete tutorials. The eight detailed notes present in this package link from the name. The remaining entries are concise catalog definitions; no dedicated chapter is implied by an unlinked name.

### Creational: construction and selection

| Pattern | Design question | In this vault |
|---|---|---|
| **Abstract Factory** | How can a client create a compatible family of products without naming their concrete classes? | Covered with Factory Method in [[factory-pattern]]. |
| **Builder** | How can a value be assembled through choices or steps before it is validated or returned? | [[builder-pattern]] |
| **Factory Method** | How can a creator defer which concrete product is returned to a specialized implementation? | Covered with Abstract Factory in [[factory-pattern]]. |
| **Prototype** | When is creating a new object by copying a configured exemplar useful, and what does the copy actually share? | Catalog entry; distinguish shallow `copy()` from a defined deep-copy or ownership contract. |
| **Singleton** | How should one shared instance be represented when its scope and lifecycle are truly global to a defined boundary? | [[singleton-pattern]] |

A factory function is not automatically the GoF Factory Method pattern. A simple named constructor can improve discoverability without requiring a pattern hierarchy. Similarly, an `object` declaration creates a Kotlin singleton object, but it does not decide whether global lifetime is appropriate for a service or application. Compare the intended scope with a dependency-injection scope, a process lifetime, and a test boundary before choosing.

### Structural: interfaces, wrappers, and composition

| Pattern | Design question | In this vault |
|---|---|---|
| **Adapter** | How can a client use a provider whose interface does not match the target contract? | [[adapter-pattern]] |
| **Bridge** | How can an abstraction and its implementation vary independently instead of forming a subclass matrix? | Catalog entry. |
| **Composite** | How can a client treat an individual part and a group through one part-whole contract? | Catalog entry. |
| **Decorator** | How can behavior be added around an object while retaining the component interface? | [[decorator-pattern]] |
| **Facade** | How can a focused entry point hide a subsystem's coordination details without taking over every subsystem responsibility? | Catalog entry. |
| **Flyweight** | How can repeated shared intrinsic state reduce storage while per-use state stays external? | Catalog entry; sharing and mutability must be explicit. |
| **Proxy** | How can access, identity, creation, or invocation be controlled through a stand-in? | Catalog entry; compare with platform proxies and the separate Proxy intent. |

Adapter and Decorator are easy to confuse because both can wrap another object. The distinction is the contract: an Adapter presents a target interface that the provider did not already have; a classic Decorator keeps the component interface and adds behavior around calls. A proxy may share either shape, but access mediation or stand-in identity is its central intent. See [[adapter-pattern]] and [[decorator-pattern]] for tested Kotlin boundaries.

### Behavioral: policies, state, and communication

| Pattern | Design question | In this vault |
|---|---|---|
| **Chain of Responsibility** | Which handler should receive a request, and should processing continue, stop, or pass onward? | Catalog entry; distinguish ordered middleware from simple sequential function calls. |
| **Command** | How can a request be represented as a value that can be queued, logged, delayed, retried, or undone? | Catalog entry; a lambda suffices only when those extra semantics are unnecessary. |
| **Interpreter** | How can a small language or expression grammar be represented and evaluated? | Catalog entry. |
| **Iterator** | How can a client traverse a collection without depending on its internal representation? | Catalog entry; Kotlin `Iterator`/`Sequence` are language and library protocols, not proof that traversal ceased to be a design concern. |
| **Mediator** | How can coordination among participants be centralized behind an explicit collaboration boundary? | Catalog entry; centralization can itself become a god object. |
| **Memento** | How can selected state be captured and later restored without exposing all internal representation? | Catalog entry; define snapshot consistency, ownership, and versioning. |
| **Observer** | How can interested consumers be notified about changes or events? | [[observer-pattern]]; event streams have lifecycle and delivery policies beyond the pattern label. |
| **State** | How can behavior vary with an object's current state while transitions remain explicit? | [[state-pattern]] |
| **Strategy** | How can one of several interchangeable policies be selected behind a stable operation? | [[strategy-pattern]]; a function value may be enough for a small stateless policy. |
| **Template Method** | How can a fixed algorithm skeleton call selected overridable steps? | Catalog entry; compare inheritance with composition and higher-order functions. |
| **Visitor** | How can an operation be added across a stable family of element types without placing every operation on every element? | Catalog entry; new element types and exhaustiveness affect the trade-off. |

An event stream is not automatically an Observer implementation with identical guarantees. Kotlin `Flow` and `StateFlow`, for example, have concrete collection, cancellation, and state semantics. A function value is not automatically equivalent to a Command when the request also needs identity, persistence, undo, or audit history. The label should make the behavior easier to communicate, not conceal a missing contract.

## Language and library features: alternatives, not automatic replacements

A language feature can reduce code for one implementation of an intent. It does not prove the design problem has disappeared. Use these comparisons as prompts to inspect requirements, not as a conversion table.

| Pattern intent | A Kotlin or library feature that may fit | What still needs a decision |
|---|---|---|
| Singleton | `object`, an application container, or a DI-managed scope | Which boundary owns it, and how will tests or multiple configurations isolate it? |
| Factory Method or Abstract Factory | Constructor, companion function, DI provider, or module | Is there meaningful product selection or a family invariant, or just a renamed constructor? |
| Builder | Named/default constructor arguments, `buildList`, or a type-safe DSL | Must choices accumulate, follow stages, or validate together? Does the result own a snapshot? |
| Strategy | Function value, `fun interface`, or named class | Does the policy have state, identity, configuration, multiple operations, or an independent lifecycle? |
| Iterator | Kotlin iteration protocol, collection operators, or `Sequence` | Is traversal eager or lazy, repeatable, resource-backed, or stateful? |
| Decorator | Explicit wrapper or `by` interface delegation | Must an override participate in the delegate's internal calls? What do ordering and errors mean? |
| Adapter | Extension helper, mapper, or explicit wrapper | Does the API merely gain a convenience method, or must an object satisfy a different target interface? |
| Prototype | `data class.copy()` or an explicit copy function | Is a shallow copy sufficient? Who owns nested mutable objects? |
| Observer | Callback, event bus, `Flow`, or `StateFlow` | Is the stream hot/cold, buffered, replayed, cancellable, or allowed to drop events? |
| Template Method | Higher-order function, composition, or subclass hook | Which algorithm steps are invariant, and which extension points must be protected? |
| Command | Lambda or a command object | Are queueing, retry, persistence, undo, identity, or audit history required? |

For example, Kotlin's generated `copy()` for a data class is shallow; the type system does not deep-freeze nested values. `by` generates interface forwarding, but calls made internally by the delegated object do not re-enter overrides on the wrapper. A `Flow` contract is not interchangeable with a synchronous callback just because both can notify consumers. These are reasons to inspect lifecycle and ownership, not to avoid modern features.

The Kotlin and Java references linked below support the specific language/API behavior. They do not establish that one implementation is universally simpler, faster, or safer. If choosing a construction pattern, start with [[builder-pattern]]; if reasoning about wrapping or interface translation, continue with [[decorator-pattern]] and [[adapter-pattern]].

## Patterns and principles

Patterns can help express design principles, but there is no one-to-one mapping in which every use of a pattern automatically satisfies SOLID. A Strategy may make policy substitution possible, yet two strategies can still violate their shared contract. A Decorator may add a change seam, yet leak mutable state or alter error behavior. Evaluate the actual dependency and behavior.

- **Single Responsibility:** ask which distinct policy or reason to change belongs at this boundary. Do not split a cohesive invariant into classes solely to name responsibilities.
- **Open/Closed:** extension without modification is useful only when the extension point is real and clients retain a stable contract. A plugin mechanism is not free of coordination or compatibility work.
- **Liskov Substitution:** any implementation accepted through an interface must preserve the behavioral promises made by that interface. See [[solid-principles]] and [[oop-fundamentals]].
- **Interface Segregation:** keep contracts shaped around client needs; a pattern does not make an oversized interface safe.
- **Dependency Inversion:** keep high-level policy independent of volatile concrete details. Dependency injection is a mechanism, not the whole principle.

## When to add a pattern-shaped boundary

A pattern may help when a concrete change already exists or is a well-supported requirement; the named intent fits; the boundary is visible to callers; and the design makes state, order, ownership, and failures testable. Document the benefit in terms of a change or contract, not with a claim that the code is “more object-oriented.”

Prefer the simpler direct form when it already communicates the behavior and no meaningful extension point exists. A repeated line is not automatically a design smell; duplicated policy that changes inconsistently is a stronger signal. There is no universal “rule of three” or fixed abstraction threshold. Consider the cost of indirection, documentation, test setup, and future callers against the actual risk the abstraction reduces.

Common warning signs include:

- a Factory that only renames one obvious constructor and adds no validation, selection, or lifetime policy;
- a new Strategy hierarchy for a condition that is local, stable, and easier to read inline;
- a chain of wrappers whose order is implicit or whose exceptions and resource lifetimes are unclear;
- a Singleton used to avoid passing dependencies, making tests and multiple configurations harder;
- an Observer/event graph with no answer for subscriber lifecycle, buffering, ordering, or failure;
- pattern names used in APIs that hide rather than reveal the domain operation.

The reverse can also happen: a small-looking direct implementation may duplicate authorization, retry, or validation behavior across several call sites. The goal is not to minimize class count; it is to make important behavior and future change explicit at an appropriate boundary.

## A problem-led route through the notes in this package

| If the problem is… | Start with… | Then ask… |
|---|---|---|
| One object owns global/shared state | [[singleton-pattern]] | Is the scope truly one per process, or should a container own the lifecycle? |
| Product construction depends on a real selection rule | [[factory-pattern]] | Is this simple construction, a factory function, or a family invariant? |
| Several choices accumulate before the product is valid | [[builder-pattern]] | Can named arguments express the invariant, or are stages/validation meaningful? |
| Several policies should be interchangeable | [[strategy-pattern]] | Is a function value sufficient, or does the policy need state or identity? |
| Consumers need change notifications | [[observer-pattern]] | What are the stream, cancellation, and delivery guarantees? |
| Behavior should surround a stable object contract | [[decorator-pattern]] | What do order, cache, errors, and delegate self-calls mean? |
| A provider exposes the wrong interface | [[adapter-pattern]] | Which target promises must be translated or preserved? |
| An object has explicit state-dependent transitions | [[state-pattern]] | Which transitions are valid, and how are invalid states represented? |

This package currently has detailed notes for these eight entries. The remaining GoF entries are cataloged above but do not yet have dedicated chapters in this directory; do not infer that an unlinked row is a completed deep dive. Continue from the concept that matches your actual change, and follow its prerequisites and examples rather than reading the table as a mandatory sequence.

## Questions for review

1. What observed change or requirement justifies this abstraction? Which part would remain the same if the implementation changed?
2. What does the caller's contract promise about results, exceptions, cancellation, ordering, ownership, and lifecycle?
3. Is the design a GoF pattern, a language feature, a framework API, or simply a wrapper? What is its intent?
4. Which behaviors vary? Does a function value express them without losing needed state, naming, or lifecycle?
5. If wrappers are composed, where do metrics count, which layer owns resource closure, and how do failures move back outward?
6. Does a proposed copy share mutable children? Does a proposed singleton scope match the real application and test boundaries?
7. What counterexample would show that this pattern is the wrong choice?

## Key ideas

- A pattern names a context-dependent design intent; it is not a command to build a fixed class diagram.
- The GoF catalog has three families and 23 entries. Family membership groups a design question; it is not a quality ranking.
- Kotlin and libraries can express some implementations with fewer types. Verify that lifecycle, ownership, dispatch, and error behavior still match the intended contract.
- A label such as “Factory,” “Observer,” or “Decorator” cannot substitute for explaining what callers observe.
- There is no supported universal class-count rule, rule of three, performance claim, or automatic SOLID guarantee.
- Use the detailed notes as problem-led routes. The list above marks which entries currently have dedicated chapters in this package.

## References and further reading

### Primary language and platform references

- Kotlin documentation: [object declarations and expressions](https://kotlinlang.org/docs/object-declarations.html), [functions and default arguments](https://kotlinlang.org/docs/functions.html), [higher-order functions](https://kotlinlang.org/docs/lambdas.html#higher-order-functions), [class delegation](https://kotlinlang.org/docs/delegation.html), [extensions](https://kotlinlang.org/docs/extensions.html), [data classes](https://kotlinlang.org/docs/data-classes.html), and [sealed classes](https://kotlinlang.org/docs/sealed-classes.html).
- `kotlinx.coroutines`: [`Flow` API](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/-flow/). The short `kotlinlang.org/docs/flow.html` route redirected during this review; the API reference is the cited source.
- Java SE 26: [`Iterator`](https://docs.oracle.com/en/java/javase/26/docs/api/java.base/java/util/Iterator.html) and [`Proxy`](https://docs.oracle.com/en/java/javase/26/docs/api/java.base/java/lang/reflect/Proxy.html).

### Books and historical arguments

- Gamma, Helm, Johnson, and Vlissides, *Design Patterns: Elements of Reusable Object-Oriented Software* (1994). Primary reading for the classic catalog; the book text was not retrieved for this review.
- Alexander, *A Pattern Language: Towns, Buildings, Construction* (1977). Historical further reading; the book text was not retrieved for this review.
- Peter Norvig's author page lists a 1996 presentation, but the linked paper download timed out during this review. No Norvig quotation or numeric claim about the fraction of patterns replaced by dynamic-language features is used here.

*Editorial and technical review: 2026-11-06.*
