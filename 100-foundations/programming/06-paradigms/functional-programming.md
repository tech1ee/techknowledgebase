---
title: "Functional Programming: Pure Functions, Immutability, Composition"
created: 2025-12-22
modified: 2026-11-06
aliases:
  - "Функциональное программирование: чистые функции, неизменяемость, композиция"
type: deep-dive
status: reviewed
confidence: high
lang: en
sources_checked: 2026-11-06
tags:
  - topic/programming
  - deep-dive/paradigms
  - functional
  - fp
  - immutability
  - composition
  - level/intermediate
related:
  - "[[programming-overview]]"
  - "[[solid-principles]]"
  - "[[design-patterns-overview]]"
  - "[[type-systems-fundamentals]]"
  - "[[error-handling]]"
  - "[[concurrency-fundamentals]]"
prerequisites:
  - "[[solid-principles]]"
  - "[[type-systems-theory]]"
reading_time: 20
difficulty: 5
---

# Functional Programming: Pure Functions, Immutability, Composition

Functional programming (FP) is a way to organize computation around values and transformations. A function receives inputs and produces an output; a program becomes easier to reason about when many transformations are deterministic and when state changes and I/O are visible at clear boundaries. This does **not** mean that a useful application contains no effects. A program still reads requests, writes data, observes time, and reports results. FP gives us tools for keeping those effects explicit while making the decisions between them easier to test.

A useful first approximation is: keep the decision-making core as pure as practical, then connect it to the outside world in a small number of effectful places. “As practical” matters. A mutable buffer can be the clearest and fastest implementation of a local algorithm. A small immutable value can be wasteful if copying it dominates the workload. Functional design is a set of models and trade-offs, not a rule that every `var` is a defect.

After this chapter, you should be able to identify which inputs make a decision reproducible, distinguish a missing value from a typed failure, explain why a pipeline is eager or lazy, and choose a state/effect boundary with an explicit reason.

## 1. Begin with a transformation

Consider a label that arrives from a form. Trimming and lowercasing it is a transformation with no dependency on a database, clock, network, or process-global setting. If the same string is supplied, the same normalized value is returned. The transformation can be named, tested directly, reused in a pipeline, and reasoned about without setting up a server.

```kotlin
package functional

fun normalizeLabel(raw: String): String =
    raw.trim().lowercase()

fun displayName(raw: String?): String =
    raw?.trim()?.takeIf(String::isNotEmpty) ?: "Guest"
```

The second function makes a product decision: a missing or blank name is displayed as `Guest`. That may be correct for a profile card and wrong for an account-registration form. The mechanics are pure; the policy belongs to the caller. Keeping that distinction visible prevents a convenient helper from quietly becoming a universal validation rule.

Now compare a function that silently reads a changing global setting or writes to a log. Its signature may still look like `(String) -> String`, but its behavior depends on information the type does not show. A caller cannot infer from the signature whether a value can be cached, whether calling twice produces duplicate output, or what a test must arrange. FP encourages us to expose those dependencies rather than hide them in ambient state.

## 2. A compact formal foundation

### Lambda calculus and functions as values

Lambda calculus is a small formal model for expressing computation through function abstraction and application. In the notation `λx. x`, the Greek letter introduces a function whose parameter is `x`; applying that function to `7` yields `7`. `λx. x + 1` describes a function that adds one. The notation is useful because it separates the idea of a computation from a named procedure or machine instruction.

Mainstream languages represent the same idea with different syntax. Kotlin writes `{ x -> x + 1 }`, can assign a function to a variable, and can pass it as an argument. A lambda is not automatically pure: `{ saveToDatabase(it) }` is still a function value, but calling it performs I/O. The notation describes a function, not its effect guarantees.

The Church–Turing thesis concerns the informal idea of an effectively computable function. Named formal models, including lambda calculus and Turing machines, can be shown equivalent in computational power under their standard definitions. That formal equivalence is not a proof that every programming paradigm is merely a direct translation of one model, nor does it establish that imperative programming “is” Turing machines while FP “is” lambda calculus. Both styles can express general computation; they expose different structure and encourage different ways to reason about it.

### Purity and referential transparency

A **pure function** produces the same observable result for the same inputs and does not make an externally observable change. A function that formats a date from an explicit instant, timezone, and locale can be pure. A function that asks the system clock for the current time is not pure unless the time is supplied as an input. Similarly, writing a file, mutating shared state, or sending a request is an effect even when the call returns an ordinary value.

Purity and totality are separate. A **total** function produces a defined result for every value in its stated input domain; a partial function is undefined or fails for some inputs. `text.toInt()` can throw for malformed text, while `text.toIntOrNull()` represents the parse miss in its nullable result. The latter is easier to compose as a value, though it still does not report a domain-specific reason. Function types in Kotlin do not encode purity or totality, so documentation, types, tests, and review all help establish the contract.

**Referential transparency** is the reasoning rule that an expression may be replaced by its value without changing the program's observable behavior. If `normalizeLabel("  Ada ")` evaluates to `"ada"`, then using that expression where the literal `"ada"` appears should preserve behavior. This makes local reasoning, substitution, and many forms of testing simpler. In practice, exceptions, nontermination, unsafe casts, and hidden effects need to be accounted for; a function-shaped expression is not automatically a total mathematical function.

Pure code is easy to test because a test can provide values and compare results. It is also easier to memoize when the function is deterministic and its inputs fully represent the dependencies. That does not mean every pure function should be cached: caches consume memory, add invalidation rules, and may cost more than recomputation.

### Higher-order functions and algebraic structure

A **higher-order function** takes a function as an input, returns a function, or both. Kotlin's `map` accepts a transformation; `filter` accepts a predicate. A callback can make policy reusable: a retry loop, for example, can accept a predicate that decides whether a failure is transient. A lambda can also close over values from the scope in which it was created. Capturing immutable configuration is usually easy to reason about; capturing a mutable variable introduces state whose lifetime and ownership still need attention. Whether the callback is pure depends on what it does.

A **functor** is a type constructor with a lawful mapping operation. “Lawful” is essential: mapping the identity function should leave the structure unchanged, and mapping two functions in sequence should agree with mapping their composition. `List.map` is a familiar instance. Merely naming a method `map` does not prove that a custom type obeys these laws.

A **monad** provides a way to sequence computations where the next step depends on the preceding value. It has a way to place a value into the computation and a bind operation often exposed as `flatMap`; these operations must satisfy three laws: left identity (`pure(a).flatMap(f) = f(a)`), right identity (`m.flatMap(pure) = m`), and associativity (`m.flatMap(f).flatMap(g) = m.flatMap { x -> f(x).flatMap(g) }`). Lists use `flatMap` to branch into zero or more values. `Either` can sequence computations that may fail: the next step runs only when the previous one succeeds. A monad is not simply “a container,” and memorizing the name without understanding sequencing does not help choose an API.

An **algebraic data type** is built by combining product types (“both these fields”) and sum types (“one of these cases”). A Kotlin `data class` is a convenient product; a sealed class or interface can model a closed set of alternatives. Exhaustive `when` expressions can make additions visible to callers, subject to Kotlin's rules about module/package boundaries and the actual types being matched. These types are useful in both object-oriented and functional code.

A **type class** is a language-level approach to describing operations available for a type, with instances supplied separately from the type's data definition. Haskell's `Eq` and `Functor` are well-known examples. Kotlin does not have native Haskell-style type classes. Interfaces, generic constraints, extension functions, and libraries can approximate parts of the pattern, but an extension function alone does not provide type-class instance resolution.

The **Curry–Howard correspondence** relates propositions to types and proofs to programs. It is a powerful guide to typed functional programming, but ordinary application code still runs in languages with partial functions, exceptions, unsafe operations, and nontermination. A type can make certain invalid states harder to express; it does not prove every business requirement or deployment property by itself.

The distinction between `map` and `flatMap` is easier to see with a tiny type for an optional value. A `map` callback returns an ordinary `B`, so the surrounding optional shape stays in place. A `flatMap` callback already returns another optional value; flattening avoids a nested `Maybe<Maybe<B>>`. This is a teaching model of the laws, not a replacement for Kotlin nullability or a claim that every application needs a custom option type.

```kotlin
package functional

sealed interface Maybe<out A> {
    data object Missing : Maybe<Nothing>
    data class Present<out A>(val value: A) : Maybe<A>
}

fun <A, B> Maybe<A>.map(transform: (A) -> B): Maybe<B> =
    when (this) {
        Maybe.Missing -> Maybe.Missing
        is Maybe.Present -> Maybe.Present(transform(value))
    }

fun <A, B> Maybe<A>.flatMap(transform: (A) -> Maybe<B>): Maybe<B> =
    when (this) {
        Maybe.Missing -> Maybe.Missing
        is Maybe.Present -> transform(value)
    }
```

For a lawful functor, `map(identity)` is the original value, and mapping `f` followed by `g` agrees with mapping `g ∘ f`. A monad additionally gives a way to put a plain value into the computation and a lawful `flatMap`. Informally, `pure(a).flatMap(f)` should behave like `f(a)`, and reassociating a chain should not change its meaning. These laws explain why tests should check relationships, not only a few hand-picked outputs.

## 3. Immutability: distinguish a reference from an object graph

An immutable value does not change after it has been created. When shared state is immutable, readers do not race to update that state, and a reader can reason about one stable snapshot. This is especially useful in concurrent code, where ownership and mutation otherwise need synchronization. It is not “thread safety for free”: an immutable outer object may hold a mutable list, an open file handle, or a reference to mutable state. Safe publication and the behavior of referenced objects still matter.

Kotlin's `val` prevents reassignment of a variable; it does not deeply freeze the object. The read-only `List<T>` interface also does not guarantee that the underlying collection cannot be changed through another reference. For example, a `MutableList` can be passed where `List` is expected, and another holder can still mutate it. Treat read-only interfaces as a restriction on the current reference, not as a universal immutability proof.

For small values, copying with `copy()` or creating a new list is often clear. For large structures or frequent updates, persistent data structures can share unchanged internal nodes between versions. That can reduce copying, but it has its own allocation and lookup costs. Measure the workload and keep ownership explicit.

Mutation is often appropriate inside a private implementation when it cannot escape and its invariants remain easy to enforce. A parser may use a local mutable cursor; a numerical routine may update an array in a tight loop. An imperative implementation can still expose a pure function at its boundary if callers observe only the input and returned result. The important questions are who can see the state, who may change it, and how the invariant is protected.

## 4. Composition: make the route of data visible

Function composition connects one transformation's output to the next transformation's input. With mathematical notation, `(g ∘ f)(x) = g(f(x))`: `f` runs first, then `g`. In Kotlin, a small helper makes that order explicit:

```kotlin
package functional

infix fun <A, B, C> ((A) -> B).then(next: (B) -> C): (A) -> C =
    { value -> next(this(value)) }

fun <A, B, C> curry(function: (A, B) -> C): (A) -> (B) -> C =
    { first -> { second -> function(first, second) } }

fun startsWith(prefix: String, text: String): Boolean = text.startsWith(prefix)

fun normalizeUsingComposition(raw: String): String {
    val trim: (String) -> String = { it.trim() }
    val lowercase: (String) -> String = { it.lowercase() }
    return (trim then lowercase)(raw)
}

fun startsWithPrefix(prefix: String): (String) -> Boolean =
    curry(::startsWith)(prefix)

fun arithmeticCompositionFromThree(): Int {
    val addOne: (Int) -> Int = { it + 1 }
    val double: (Int) -> Int = { it * 2 }
    val square: (Int) -> Int = { it * it }
    return (addOne then double then square)(3)
}


```

`then` is an ordinary helper, not a Kotlin standard-library operator. `normalizeUsingComposition("  Ada  ")` returns `"ada"`; `startsWithPrefix("Kotlin")` fixes the prefix and returns a predicate for the remaining text. The arithmetic example makes evaluation order concrete: `3` becomes `4`, then `8`, then `64`. The companion lab tests these behaviors. If one stage can fail, the return type should make that branch visible. For example, parsing text to an integer yields `Int?` or a typed result, not an `Int` that pretends parsing cannot fail. Composition through `map` is suitable for independent transformations; `flatMap` or a typed-error builder sequences a next step that may also fail.

**Currying** transforms a function of several arguments into a chain of single-argument functions. **Partial application** fixes some arguments and returns a function for the remaining ones. They are related but not identical: currying changes the function's shape; partial application supplies only some inputs. Kotlin does not automatically curry every multi-parameter function. A helper such as `curry` above makes the transformation explicit, and the resulting closures can be useful when a configuration value is known before the input arrives.

Do not add a composition abstraction when a named local variable or direct call is easier to read. Short pipelines are expressive; deeply nested anonymous functions can hide the domain operation. Good functional code makes data flow easier to see, not merely more symbolic.

## 5. Collections, folds, and lazy sequences

Operations such as `map`, `filter`, `flatMap`, and `fold` express transformations without requiring callers to manage loop indices and intermediate mutation. On Kotlin collections, these operations are generally eager: a transformation creates a result collection before the next operation begins. A `Sequence` evaluates intermediate steps as elements are requested. This can avoid some intermediate collections and allow a terminal operation such as `first` to stop early. It does not guarantee better performance for every input size; sequence machinery has overhead, and a terminal operation may still consume the entire source.

```kotlin
package functional

fun firstThreeLongLabels(labels: Iterable<String>, minLength: Int): List<String> =
    labels.asSequence()
        .map(String::trim)
        .filter { it.length >= minLength }
        .take(3)
        .toList()

fun fibonacci(): Sequence<Long> = sequence {
    var a = 0L
    var b = 1L
    while (true) {
        yield(a)
        val next = a + b
        a = b
        b = next
    }
}
```

Here the source remains an `Iterable`, so the caller decides whether it is a list, a range, or another traversable input. The `Sequence` pipeline trims each requested value, drops values below the threshold, and stops collecting after three matches. Calling `toList()` is the terminal operation that materializes the result; it is not lazy after that point.

The difference is visible with a short-circuiting terminal operation. Suppose a sequence maps values and then asks for the first match. Only the elements needed to find that match are processed. An eager `map` would first transform the whole collection. Conversely, if every element must be transformed and the collection is small, a direct collection pipeline may be simpler and faster. Avoid universal “use sequences for large lists” rules; profile representative inputs and keep semantics first.

Use `fold(initial, operation)` when there is a meaningful identity/starting value or when the input may be empty. `reduce(operation)` takes the first element as its initial accumulator and therefore requires a non-empty input. If the initial value changes the meaning of the operation, state that meaning explicitly; for example, `sum` uses zero, while a maximum over an empty collection has no maximum unless the API chooses an optional result or a default.

`map` and `filter` communicate intent only if the callback's effects are understood. Logging inside `map` can make evaluation order and count surprising, especially if a sequence is consumed more than once. Prefer a transformation that returns a value, and place deliberate observation in an explicitly named boundary or operator. A sequence backed by an iterator may be one-shot; do not assume every sequence can be safely traversed repeatedly.

The same mechanism can describe an unbounded source, such as Fibonacci numbers. A terminal operation such as `take(10).toList()` bounds the requested work; calling `toList()` on an infinite sequence would never finish. The companion example uses `Long`, so it is for demonstration only: Fibonacci values eventually exceed `Long` and wrap. Use `BigInteger` when the domain requires exact larger terms.

An eager collection example is often the best baseline. Kotlin's `fold` also shows how a single accumulator can express a summary without building a second list:

```kotlin
package functional

fun visibleLabels(labels: Iterable<String>): List<String> =
    labels.map(String::trim)
        .filter(String::isNotEmpty)
        .map(String::uppercase)

fun countLongLabels(labels: Iterable<String>): Int =
    labels.fold(0) { count, label ->
        if (label.length >= 4) count + 1 else count
    }
```

The order of a pipeline is part of its behavior. Trimming before filtering means a string of spaces is removed; filtering before trimming would keep it. The first function returns a new list and does not mutate the caller's collection. The second works for an empty iterable because `0` is an explicit starting value. By contrast, `reduce` has no initial value and cannot reduce an empty collection. For operations that may overflow or depend on order, the accumulator contract should say so; do not assume an arbitrary fold can be parallelized or regrouped safely.

## 6. Missing values and errors are different choices

A nullable type such as `String?` represents a value that may be absent. Kotlin's safe-call operator `?.` continues only when the receiver is not null; the Elvis operator `?:` supplies an alternative. This is useful when absence is the only distinction the caller needs. It does not explain why a value is absent or carry a validation error.

A `Result<T>` in Kotlin represents success with `T` or failure with a `Throwable`. It is useful at some boundaries, but it does not provide a domain-specific error type parameter. A type such as `Either<RegistrationError, User>` makes a particular logical failure part of the return contract. Exceptions are still appropriate for exceptional operational failures and APIs that use them; the choice depends on the boundary and recovery policy. See [[error-handling]] for the wider error taxonomy and cancellation caveats.

For a small API where only absence matters, Kotlin's nullable types are often simpler than wrapping every value in a custom `Maybe`. For example, `users[id]?.email` expresses that either the lookup or the email may be missing. Adding a `Result` or `Either` is useful only when callers need more information or a different recovery policy. The extra type should clarify the contract, not just give every function a more elaborate signature.

If two validation rules are independent, a user may benefit from seeing both messages at once. If a second computation requires a value produced by the first, it cannot be evaluated meaningfully after the first has failed. This distinction explains why **applicative-style** validation can accumulate independent errors, whereas monadic sequencing commonly stops at the first dependency failure. Accumulating errors is a product decision, not always the right behavior: duplicate or contradictory messages can confuse a user, and some checks should run only after earlier data is valid.

## 7. Arrow: typed errors and validation in Kotlin

The Kotlin standard library provides useful function and collection primitives but not every abstraction used in functional-programming literature. Arrow adds typed-error tools such as `Either` and the `Raise` DSL. The core idea is simple: make expected logical failures visible in the function's result type, then compose operations that may produce those failures. A raised typed error is not the same as catching every `Throwable`; programmer defects and cancellation should not be silently converted into form-validation messages.

The following example uses Arrow's current `either` and accumulation APIs. Independent name and age checks can report more than one issue; success creates a value only after the checks pass. In the pinned Arrow release, accumulation is marked experimental, so the example opts in on the boundary that uses it. Check the marker and migration guidance when upgrading. The exact example is compiled by the [companion lab](functional-programming-lab/README.txt).

```kotlin
package functional

import arrow.core.Either
import arrow.core.NonEmptyList
import arrow.core.raise.ExperimentalRaiseAccumulateApi
import arrow.core.raise.accumulate
import arrow.core.raise.either
import arrow.core.raise.ensureOrAccumulate

sealed interface RegistrationProblem {
    data object BlankName : RegistrationProblem
    data class InvalidAge(val value: Int) : RegistrationProblem
}

class Registration private constructor(val name: String, val age: Int) {
    companion object {
        @OptIn(ExperimentalRaiseAccumulateApi::class)
        operator fun invoke(
            name: String,
            age: Int
        ): Either<NonEmptyList<RegistrationProblem>, Registration> = either {
            accumulate {
                ensureOrAccumulate(name.isNotBlank()) { RegistrationProblem.BlankName }
                ensureOrAccumulate(age in 0..130) { RegistrationProblem.InvalidAge(age) }
                Registration(name.trim(), age)
            }
        }
    }
}
```

Accumulation is appropriate here because both fields can be checked independently. By contrast, a process that loads a user and then loads that user's account is dependent: there is no account lookup if the user lookup fails. Choose the control-flow model from the dependency, not from a desire to use one abstraction everywhere. Arrow's API evolves; use its current typed-error and validation guides for the version pinned by a project, and keep dependency versions aligned with the build.

## 8. Scope functions and inline functions are tools, not the paradigm

Kotlin's `let`, `run`, `with`, `apply`, and `also` are scope functions. They execute a block with a receiver or argument and return either the block result or the receiver. They can make a short transformation readable, but chaining all five does not make a program functional. Choose one based on which value should be available inside the block and which value should come out; avoid nesting scope functions until the receiver becomes hard to identify.

| Function | Inside the block | Value returned by the whole expression | Common reason to choose it |
|---|---|---|---|
| `let` | `it` argument | Lambda result | Transform a value or continue a nullable chain. |
| `run` | `this` receiver | Lambda result | Compute a result using an object's members. |
| `with(value)` | `this` receiver; not an extension | Lambda result | Group several calls on an existing object. |
| `apply` | `this` receiver | Original receiver | Configure an object and keep it in a chain. |
| `also` | `it` argument | Original receiver | Observe or validate a value without changing the chain's result. |

```kotlin
package functional

data class RawProfile(val name: String)
data class Profile(val name: String)

fun toProfile(raw: RawProfile?): Profile? =
    raw?.let { input -> Profile(input.name.trim()) }

fun <T> observeAndReturn(value: T, observe: (T) -> Unit): T =
    value.also(observe)
```

Here `let` is useful because it transforms a nullable input into a nullable result; `also` is explicitly an observation hook and returns the original value. A logging callback is an effect, so `observeAndReturn` is not pure in the referential-transparency sense. The function name advertises that fact instead of disguising logging as a transformation.

An `inline` function asks the compiler to substitute the function body at call sites, subject to compiler behavior. It can avoid some lambda-object or call overhead and enables reified type parameters, but it can increase generated code size and is not automatically faster. `noinline` keeps a parameter as a function value; `crossinline` prohibits a non-local return when a lambda is used in a context where such a return cannot be supported. A `reified` type parameter is available only on an inline function and lets code inspect the type argument in supported operations. These are Kotlin implementation features, not evidence that a function is pure.

```kotlin
package functional

inline fun <reified T : Any> Any?.asInstanceOrNull(): T? = this as? T

inline fun callbackPair(
    noinline after: () -> Unit,
    crossinline task: () -> Unit
): Runnable = Runnable {
    task()
    after()
}
```

This example uses `crossinline` because `task` is invoked from the body of a new `Runnable`; a non-local `return` from the original caller would not describe valid control flow there. `after` is `noinline` because it is kept as a function value and captured by that object. Keep inline APIs small and benchmark before retaining an optimization that increases code size or makes debugging harder.

## 9. Common misconceptions, checked carefully

- **“Functional programming means no side effects.”** Real applications need effects. FP makes it easier to separate, name, and compose effectful work with deterministic decisions.
- **“`val` makes an object immutable.”** It prevents rebinding that reference. The referenced object and anything it exposes may still be mutable.
- **“An immutable interface makes concurrent access safe.”** A read-only view can wrap shared mutable storage; publication, aliases, and nested state still matter.
- **“Pure functions eliminate every race condition.”** They remove mutation from that computation, but the application still has effectful boundaries, shared resources, and ordering requirements. Pure output values can also be fed into an incorrectly synchronized mutable consumer.
- **“`map` is pure.”** `map` is a higher-order operation. Its callback can log, mutate, or throw; purity is a property of the function and callback behavior, not the method name.
- **“A sequence is always faster than a collection.”** Lazy evaluation can avoid intermediate results and short-circuit, but it adds overhead and may traverse the whole source. Measure the actual workload.
- **“Every failure should be an `Either`, or every failure should be an exception.”** Model expected alternatives with the type and recovery policy the caller needs. Do not turn cancellation or defects into ordinary user errors just to make a chain look uniform.
- **“FP replaces object-oriented design.”** The styles combine well. Objects can protect state and identity; pure transformations can describe decisions and policies. Choose boundaries that make change and testing easier.
- **“A monad is just a wrapper.”** The useful part is lawful sequencing of computations whose next step depends on the previous value. A familiar `flatMap` name does not establish the laws for an arbitrary custom type.

## 10. A practical design sequence

When designing a feature, start by naming its inputs and the decision it must make. Write a transformation with explicit dependencies: the current time, configuration, and user context should be parameters when the decision depends on them. Represent meaningful alternatives with types, then compose validation and transformation steps. Finally, place database, network, file, clock, and logging operations at boundaries where failures, retries, and cancellation can be handled deliberately.

The diagram separates policy from integration. An expected invalid input can become a domain response without a database write; a valid decision crosses into an effectful adapter, where an operational failure needs its own policy. The boundary is a design choice, not a requirement to put every line into a “functional core” module.

```mermaid
flowchart LR
    A[Request, clock, and configuration] --> B[Parse explicit input]
    B --> C[Pure validation and decision]
    C --> D{Outcome}
    D -->|Expected invalid| E[Create domain response]
    D -->|Valid| F[Effect boundary: persist or send]
    F --> G[Map success or operational failure]
    E --> H[Return response]
    G --> H
```

Ask who owns each mutable value, whether another reference can mutate it, and what must be true before and after a state change. Use immutable values when they simplify sharing and snapshots. Use local mutation when it keeps an algorithm clear and contained. If a lazy pipeline is involved, identify its terminal operation, re-traversal behavior, and expected workload before choosing it over an eager collection.

A practical code review can ask: can this decision be tested without the network? Are environmental values explicit? Does a return type distinguish “missing” from “invalid”? Are independent validation errors accumulated only when useful? Does the callback perform a side effect? Is an abstraction hiding the order of operations? These questions are more useful than counting lambdas or banning a language feature.

| Situation | Functional tool that may help | Important limit |
|---|---|---|
| Normalize or classify a value | A small pure transformation | Its signature does not guarantee purity; inspect dependencies and effects. |
| Apply the same rule to a collection | `map`, `filter`, or `fold` | Eager operations allocate results; choose an initial accumulator with a clear meaning. |
| Stop when a match appears | `Sequence` with a terminal operation | Laziness adds overhead and does not guarantee a faster complete traversal. |
| Represent one missing value | Nullable type or a small option type | Absence does not explain the reason or express an operational failure. |
| Chain a step that can fail | `Either`/`flatMap` or an equivalent result type | Dependent steps short-circuit; this is different from independent validation. |
| Share a snapshot across readers | Immutable values and explicit ownership | Read-only interfaces, aliases, publication, and nested mutable values still matter. |
| Integrate with a service | Keep I/O at an explicit boundary | The boundary still needs timeout, cancellation, retry, redaction, and recovery policy. |

## 11. Check your understanding

1. If `normalizeLabel` receives the same input twice but writes a different timestamp to a log each time, which part of the behavior prevents referential substitution?
2. Why does `val items: List<String>` not prove that no one can change the list's contents?
3. Which should you use when the second operation needs the successful value from the first: `map`, `flatMap`, or an accumulating validation? Explain the dependency.
4. Why can `Sequence.first` stop before processing the entire source, and when might a sequence still be slower?
5. What information does `String?` express? What additional distinction might a typed error result provide?
6. Why is it misleading to claim that pure functions eliminate race conditions across a whole system?
7. In the Arrow example, why can the name and age checks accumulate errors, while loading a dependent record usually should not?

## 12. Key distinctions to keep

| Do not collapse | Keep the distinction |
|---|---|
| Pure vs. total | Purity concerns observable effects; totality concerns defined behavior over the input domain. |
| `val` vs. immutable object | `val` prevents rebinding one reference; it does not freeze the object graph. |
| `map` vs. `flatMap` | `map` transforms a value inside a structure; `flatMap` sequences a transform that returns the same kind of structure. |
| Nullable vs. typed failure | `T?` can say “a value may be absent”; a typed result can say which expected alternatives occurred. |
| Eager collection vs. sequence | Eager operations materialize each stage; sequences defer intermediate work until a terminal operation. |
| Independent validation vs. dependent computation | Independent checks may accumulate; a dependent step requires the previous value and commonly short-circuits. |
| Functional style vs. no effects | The goal is explicit, manageable effects, not pretending a real application has none. |

## 13. Connections and further reading

- [[programming-overview]] places FP alongside imperative and object-oriented styles. Learn the shared vocabulary before choosing a paradigm for a whole codebase.
- [[type-systems-fundamentals]] develops product/sum types, generics, and the guarantees and limits of static checking.
- [[solid-principles]] and [[design-patterns-overview]] show how functional composition and object-oriented boundaries can support each other. Strategy can be represented as a function; that does not make every Strategy object redundant.
- [[error-handling]] distinguishes expected domain outcomes from operational failures and explains Kotlin `Result`, typed alternatives, and coroutine cancellation.
- [[concurrency-fundamentals]] discusses how immutable state can reduce shared-mutation hazards, while still requiring explicit ownership and effect boundaries.
- [[android-mvi-deep-dive]] connects pure reducers to one specific UI architecture; it is an application of the ideas, not the only functional UI design.

## Sources and further reading

### Kotlin language and library contracts

- [Kotlin lambdas and higher-order functions](https://kotlinlang.org/docs/lambdas.html) and [functions](https://kotlinlang.org/docs/functions.html) — function values, receivers, parameters, and higher-order APIs.
- [Collection operations](https://kotlinlang.org/docs/collection-operations.html), [collection transformations](https://kotlinlang.org/docs/collection-transformations.html), and [sequences](https://kotlinlang.org/docs/sequences.html) — eager transformations, lazy evaluation, and terminal operations.
- [Kotlin null safety](https://kotlinlang.org/docs/null-safety.html), [sealed classes](https://kotlinlang.org/docs/sealed-classes.html), and [scope functions](https://kotlinlang.org/docs/scope-functions.html) — nullable types, exhaustive alternatives, and standard block/receiver behavior.
- [Inline functions](https://kotlinlang.org/docs/inline-functions.html) — `inline`, `noinline`, `crossinline`, and reified type parameters.
- [Kotlin `Result`](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin/-result/) and the [Kotlin type-system specification](https://kotlinlang.org/spec/type-system.html) — current standard-library and language contracts.
- [Arrow typed errors](https://arrow-kt.io/learn/typed-errors/working-with-typed-errors/) and [validation](https://arrow-kt.io/learn/typed-errors/validation/) — current `Either`/`Raise` patterns and independent error accumulation. The former historical route for “Either and Ior” returned 404; it is not used as evidence.
- Arrow Core API pages for [`Either`](https://apidocs.arrow-kt.io/arrow-core/arrow.core/-either/index.html) and [`NonEmptyList`](https://apidocs.arrow-kt.io/arrow-core/arrow.core/-non-empty-list/index.html) — the types used by the runnable example.
- [Maven Central metadata for Arrow Core](https://repo.maven.apache.org/maven2/io/arrow-kt/arrow-core/maven-metadata.xml), the [Kotlin Gradle plugin](https://repo.maven.apache.org/maven2/org/jetbrains/kotlin/kotlin-gradle-plugin/maven-metadata.xml), and [JUnit Jupiter](https://repo.maven.apache.org/maven2/org/junit/jupiter/junit-jupiter/maven-metadata.xml) — publication checks for versions pinned in the companion lab, not compatibility guarantees.
- The pinned [Gradle 9.0 compatibility matrix](https://docs.gradle.org/9.0.0/userguide/compatibility.html) and [official distribution checksum](https://services.gradle.org/distributions/gradle-9.0.0-bin.zip.sha256) — the tested JDK range and wrapper-integrity check; neither guarantees that every project dependency is compatible.

### Foundations and books

- Church, A. (1936), [“An Unsolvable Problem of Elementary Number Theory”](https://doi.org/10.2307/2371045), *American Journal of Mathematics*, 58(2), 345–363. Crossref metadata confirms this citation; the JSTOR response during this review was a client-challenge shell, not the article text.
- Turing, A. M. (1936), [“On Computable Numbers, with an Application to the Entscheidungsproblem”](https://www.cs.virginia.edu/~robins/Turing_Paper_1936.pdf), author-hosted paper copy. Read it as a historical account of Turing's machine model, not as a source for the modern Church–Turing thesis's interpretation.
- Wadler, P. (1992), [“The Essence of Functional Programming”](https://homepages.inf.ed.ac.uk/wadler/papers/essence/essence.ps), author-hosted manuscript. A foundational treatment of monads for structuring effectful computation.
- Hughes, J. (1989), [“Why Functional Programming Matters”](https://www.cs.kent.ac.uk/people/staff/dat/miranda/whyfp90.pdf), author-hosted paper copy. A classic argument for how higher-order functions and lazy evaluation can support modularity.
- [Haskell 2010 Language Report](https://www.haskell.org/onlinereport/haskell2010/) — a language specification that illustrates a lazy, purely functional design and its treatment of effects.
- Abelson and Sussman, [*Structure and Interpretation of Computer Programs*](https://mitpress.mit.edu/9780262510875/structure-and-interpretation-of-computer-programs/), MIT Press — a foundational text on procedures, abstraction, interpreters, and program structure. It is further reading, not evidence for the Kotlin-specific API claims above.
- [Arrow API documentation](https://apidocs.arrow-kt.io/) — use the API reference that matches the version selected by your project.

---

*Last substantively reviewed: 2026-11-06.*
