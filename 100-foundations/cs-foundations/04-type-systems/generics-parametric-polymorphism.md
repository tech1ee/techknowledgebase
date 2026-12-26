---
title: "Generics and parametric polymorphism: reusable code with explicit constraints"
created: 2026-01-04
modified: 2026-10-30
type: deep-dive
area: cs-foundations
confidence: high
reading_time: 31
difficulty: 5
status: published
tags:
  - topic/cs-foundations
  - type/deep-dive
  - level/intermediate
related:
  - "[[type-systems-fundamentals]]"
  - "[[variance-covariance]]"
  - "[[type-erasure-reification]]"
prerequisites:
  - "[[type-systems-fundamentals]]"
  - "[[compilation-pipeline]]"
---

# Generics and parametric polymorphism: reusable code with explicit constraints

A generic declaration names a type parameter so that an operation can express the same relationship across several types. A box can store and return the same element type. A lookup can connect a key type with a result type. A transformation can relate an input type to a different output type without reducing everything to an unconstrained object and requiring callers to recover the relationship manually.

The type parameter supplies a contract, not a complete implementation strategy. It does not promise that every argument produces a separate machine-code body, that every type argument is available at runtime, or that a factory can construct an arbitrary value merely from its type. Those are separate questions about compilation, runtime evidence and value construction.

[[type-systems-fundamentals]] provides the vocabulary for constraints and guarantees. This chapter develops type parameters, bounds, nullability, unknown arguments, explicit construction and typed outcomes. [[variance-covariance]] then examines substitutability, and [[type-erasure-reification]] studies which type facts survive into runtime operations. The [complete Kotlin lab](examples/GenericContracts.kt) and [runner](examples/check_generic_contracts.py) test accepted contracts, eight compiler refusals and a nested-runtime-check counterexample.

## Preserve a relationship instead of replacing it with Any

A container storing Any can legitimately hold unrelated objects. That is useful when heterogeneity is intended, but it does not tell a caller that the next item will be a String. Casting the retrieved value transfers that obligation to a runtime check. Separate string-only and integer-only container classes would express the relationship but duplicate much of the implementation.

A generic mutable box instead uses one declaration, `MutableBox<T>`, with a stored value of T. For a `MutableBox<String>`, reading produces String and writing requires String. A caller can still choose `MutableBox<Any>` for a heterogeneous box; the generic API preserves the type argument selected for that box rather than forbidding every heterogeneous use.

The T in a declaration is a **type parameter**. String in `MutableBox<String>` is a **type argument**. This resembles the difference between a function's value parameter and the value passed to it, but a type argument participates in type checking and may have a different runtime representation from an ordinary function argument.

```mermaid
flowchart LR
    D[Declaration: MutableBox of T] --> S[Use: MutableBox of String]
    D --> I[Use: MutableBox of Int]
    S --> SR[Read String and accept String writes]
    I --> IR[Read Int and accept Int writes]
    S --> N[Does not imply a separate runtime class or deep immutability]
    I --> N
```

A generic function such as `identity(value: T): T` expresses that its result has the same type as its argument. In the lab, identity returns the same reference passed to it, and a single source declaration also accepts integer and string calls. More useful generic operations express richer relationships, such as mapping a collection of A with an A-to-B function to produce a collection of B.

## Bounds provide capabilities; they do not discover them magically

Inside a generic declaration, the implementation may use operations justified by its bounds. Unconstrained Kotlin T has the default upper bound Any?, which permits nullable type arguments. It does not automatically have a length, a comparison operation or a public no-argument constructor. The [Kotlin generics guide](https://kotlinlang.org/docs/generics.html) and [declaration specification](https://kotlinlang.org/spec/declarations.html#type-parameters) define these rules.

A bound `T : CharSequence` makes CharSequence operations available. A bound `T : Comparable<T>` permits comparison with a suitable T. Multiple bounds state that the argument must satisfy all the constraints; they do not mean the implementation can choose whichever one happens to be convenient for a particular call.

This complete Kotlin example uses both text and comparison capabilities and checks ordinary generic inference. It compiles with Kotlin 2.4.21/JVM 17, like the main lab.

```kotlin
class MutableBox<T>(var value: T)
fun <T> identity(value: T): T = value

fun <T> shorterThenLexical(left: T, right: T): T
    where T : CharSequence, T : Comparable<T> {
    return if (left.length < right.length ||
        (left.length == right.length && left <= right)) left else right
}

fun main() {
    val text = MutableBox("first")
    text.value = "second"
    check(identity(text) === text)
    check(text.value == "second")
    check(shorterThenLexical("beta", "alpha") == "beta")
    check(shorterThenLexical("pear", "plum") == "pear")
    println("generic relationships and bounds checked")
}
```

The algorithm chooses the shorter value, then uses lexical order to break a length tie. Both capabilities contribute to the selection rule. The lab exercises a different-length pair and an equal-length pair so the example does not merely attach an unused bound to an otherwise unrelated operation.

`T : Any` excludes nullable type arguments. This differs from an unconstrained T whose caller happens to supply a non-null value on one invocation. The lab accepts an explicitly nullable box and a non-null-bound box, then rejects a nullable argument to the latter. Conversely, allowing T to be nullable does not mean a generic function can return null as an arbitrary T: some callers will choose a non-null T.

Kotlin also has [definitely non-nullable type expressions](https://kotlinlang.org/docs/generics.html#definitely-non-nullable-types), written `T & Any`, particularly for generic Java interoperation with a nullable upper bound. That is a refinement of a type parameter's usable value, not a universal replacement for declaring an appropriate upper bound. Follow the interop guide for the specific overridden contract.

## Parametric abstraction, subtyping and overloading are different tools

Parametric polymorphism abstracts over a type argument while maintaining relationships involving that argument. Subtype polymorphism accepts values through an established supertype and its supported operations. Overloading selects among declarations with different signatures. These mechanisms can coexist: a generic function can constrain T to a subtype and call an overloaded operation inside its body.

Cardelli and Wegner's [classification of types and polymorphism](https://lucacardelli.name/Papers/OnUnderstanding.A4.pdf) distinguishes parametric and inclusion forms from ad-hoc mechanisms such as overloading and coercion. Treat that as a vocabulary for specific relationships, rather than assuming every feature named generics has identical formal behavior.

System F provides a mathematical setting for universal type abstraction. An identity term can be described as taking a type T, then a value x of T, and returning x: the result type is universally quantified over T. The important idea for this chapter is that the type is an abstraction parameter, rather than a switch selecting unrelated hand-written implementations.

**Parametricity** is a stronger reasoning principle under an appropriate language model. Wadler's [author abstract for Theorems for Free](https://homepages.inf.ed.ac.uk/wadler/topics/parametricity.html) explains deriving properties from polymorphic types using Reynolds' abstraction theorem. Under a pure, total, uniformly parametric interpretation, a function of type “for every T, T to T” can only return the supplied value. The assumptions are part of that statement.

For a uniformly parametric, pure, total List-of-T to List-of-T function with no extra source of T values, the output can reorder, discard or duplicate input elements, or be empty. It cannot manufacture an unrelated new T by inspecting a type it knows nothing about. An element-repeating function is therefore a valid example under these assumptions.

Kotlin generic syntax alone does not establish those pure-total assumptions. Generic code can inspect an actual value with `is String`, perform effects, throw or fail to terminate; unsafe casts and reified operations add other capabilities. The lab observes an effect only for the string invocation of one generic function. Use the mathematical principle when its model applies, and use the language's actual contract when it does not.

## Variance follows how the parameter is used

A mutable box that both accepts and returns T is invariant by default. If a box of String could be used as a mutable box of Any, another caller could insert an integer and invalidate the original owner's expectation. The lab creates a specifically typed String box first, then verifies that assigning it to `Box<Any>` is refused.

A producer-only interface can expose a covariant `out T`, allowing appropriate substitution in the direction of produced values. A consumer-only interface can use contravariant `in T`. These are restrictions on type-parameter positions and capabilities in declarations, not rules saying an object with an out parameter can never mutate any internal state.

Kotlin's read-only List is covariant, while MutableList supports element input and has different substitution rules. A read-only view does not make the underlying object deeply immutable. The lab changes a backing mutable list and observes the change through its read-only view. The [collection overview](https://kotlinlang.org/docs/collections-overview.html) distinguishes read-only and mutable interfaces; the next [[variance-covariance]] chapter develops the substitution argument in detail.

## A star projection means unknown argument, not unrestricted access

A star projection lets an API use a generic instance while acknowledging that a type argument is unknown. For `List<*>`, values can be read through the applicable upper bound, commonly Any?. For a generic text box constrained to CharSequence, a star-projected box still supports reading its value as CharSequence. Unknown does not mean every known bound disappears.

Writing is more restrictive. A MutableList of unknown element type might actually be a list of non-null strings, so the caller cannot choose an arbitrary value to insert. In Kotlin, even `add(null)` through MutableList<*> is refused; the usable element-input type is Nothing. This is an API-specific rule and should not be copied from a Java wildcard example that allows null insertion.

```mermaid
flowchart LR
    U[MutableList with unknown element argument] --> R[Read using upper bound Any nullable]
    U --> W[Cannot choose a safe element input]
    W --> N[Input projection uses Nothing]
    N --> X[Adding null is also refused in Kotlin]
    U --> C[Operations independent of element input remain possible]
    C --> CL[Example: clear the list]
```

The lab reads a projected list, clears it successfully, and separately compiles an attempted null insertion to verify the refusal. The ability to mutate through `clear()` is another reason a star projection must not be described as an immutable container. It restricts the operations involving the unknown argument while leaving other operations available.

## Generic representation depends on the compilation strategy

On the JVM, ordinary Kotlin and Java generic instances generally do not retain each use-site type argument as an independently checkable runtime component type. In the lab, boxes instantiated with integer and string values have the same JVM class. This does not imply that all generic declaration metadata disappears or that every erased type is Object.

The [Java type specification](https://docs.oracle.com/javase/specs/jls/se27/html/jls-4.html) defines erasure, including erasure through a type variable's leftmost bound. Declarations can still carry generic signatures for reflection, and other kinds of runtime information can survive. The instance's erased argument and a declaration's reflective signature are different evidence sources. [[type-erasure-reification]] expands this distinction.

| Strategy or runtime | Useful distinction |
|---|---|
| Ordinary JVM generics | Static relationships can be checked while ordinary instance arguments are erased; bounds and declaration metadata still matter. |
| CLR generics | Constructed type arguments remain available to the runtime, while generated code can be shared or specialized according to runtime strategy. |
| Rust generics | The compiler uses monomorphization for concrete instantiations, followed by optimization. |
| C++ templates | Instantiation and specialization are language mechanisms; final machine-code duplication also depends on optimization and linking. |

Microsoft's [CLR generics explanation](https://learn.microsoft.com/en-us/dotnet/csharp/programming-guide/generics/generics-in-the-run-time) distinguishes value-type specialization from sharing for reference-type arguments. The [Rust book](https://doc.rust-lang.org/book/ch10-01-syntax.html) explains monomorphization, and the [C++ working draft](https://eel.is/c++draft/temp.inst) specifies implicit instantiation. These source-checked mechanisms are not executions of CLR, Rust or C++ in this chapter, and none by itself establishes a universal memory or performance ranking.

## Reified call sites provide specific evidence

Kotlin [inline functions](https://kotlinlang.org/docs/inline-functions.html) can declare reified type parameters, allowing operations such as `value is T` when the call site supplies suitable type information. A normal erased type parameter cannot support that check by itself; the lab verifies the compiler refusal and accepted reified checks separately.

Reified does not turn every nested generic argument inside an object into checked runtime evidence. A List whose elements are integers can pass an outer runtime List test requested through a reified List-of-String argument. In the lab, `filterIsInstance<List<String>>()` admits a list containing an integer, and a later String-specific element use throws ClassCastException.

```mermaid
flowchart LR
    A[Runtime value is a List containing Int] --> B[Reified requested argument: List of String]
    B --> C[Erased outer List check succeeds]
    C --> D[Nested element type has not been validated]
    D --> E[String-specific element use throws]
```

The distinction matters when decoding JSON or adapting foreign data. A class token can identify an outer runtime class without describing every nested payload constraint. A suitable serializer/type description and value validation must establish the intended structure and domain requirements. Passing one outer type check does not supply authorization, data freshness or a proof that every contained value is usable as the requested nested type.

## Explicit factories and outcomes make missing capabilities visible

A generic function cannot call a universally valid `new T()` merely because T is named. Supply an explicit factory, constructor reference or provider with the construction and lifecycle contract the application needs. The lab calls a factory three times and gets three distinct boxes because that factory constructs new boxes; another factory returns the same existing box twice. The generic wrapper promises neither cloning nor unique ownership automatically.

A repository can parameterize both key and value types so that unrelated identifiers are not interchangeable. Its operations still need domain semantics: lookup authorization, absent versus deleted data, transaction boundaries, tenant scope and ownership of returned resources. A generic CRUD shape is not evidence that every storage model has the same save or delete behavior. [[databases-transactions-acid]] and [[auth-authorization-models]] supply those separate obligations.

A nullable result can conflate absence with a present nullable payload. The lab's `Lookup.Found(null)` is distinct from `Lookup.Missing`, and a key type bounds how the index is called. This is one reason to introduce a tagged generic outcome instead of adding more casts or undocumented sentinel values.

Error outcomes also need an explicit policy. The following complete example converts only a selected domain failure into a result. Cancellation and unexpected failures keep their own control-flow behavior instead of being hidden in an undifferentiated success/error wrapper.

```kotlin
import java.util.concurrent.CancellationException

class DomainFailure(message: String) : Exception(message)
sealed interface Outcome<out T> {
    data class Success<T>(val value: T) : Outcome<T>
    data class Failure(val cause: DomainFailure) : Outcome<Nothing>
}
fun <T> captureDomain(action: () -> T): Outcome<T> =
    try { Outcome.Success(action()) }
    catch (failure: DomainFailure) { Outcome.Failure(failure) }

fun main() {
    check(captureDomain { 42 } == Outcome.Success(42))
    val domain = DomainFailure("expected")
    val result = captureDomain<Int> { throw domain }
    check(result is Outcome.Failure && result.cause === domain)
    try {
        captureDomain<Int> { throw CancellationException("owned cancellation") }
        error("cancellation should propagate")
    } catch (expected: CancellationException) {
        println("domain failure captured; cancellation propagated")
    }
}
```

Kotlin's standard [runCatching](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin/run-catching.html) catches Throwable by contract. That can be appropriate at a deliberate boundary, but using a similarly named catch-all wrapper inside coroutine work can accidentally swallow cancellation. [[async-models-overview]] and [[synchronization-primitives]] explain why result conversion and cancellation cleanup require separate decisions. A generic result type does not make all failures recoverable.

## Practice, sources and the next step

The native runner passes **23 Kotlin assertions and eight specific compiler refusals** under Kotlin 2.4.21/JVM 17. It covers type-parameter relationships, nullable and multiple bounds, projected reads and forbidden inputs, read-only aliasing, erased nested checks, JVM class identity, explicit factories, typed absence and selected error handling. The two complete examples above compile and run independently as overlapping checks. Exact evidence is retained in the [verification record](../../../900-system/_audits/generics-checks-2026-10-30.json).

To learn progressively, first predict the input and output types of a box and identity call. Next, explain why a projected list can be cleared but cannot accept your chosen element. Then trace the integer-containing list through the reified filter and identify the point where the unvalidated String assumption becomes observable. Finally, design a lookup result that distinguishes absent data from a present null payload without losing the key/value relationship.

For theory, read the previously introduced Cardelli–Wegner classification and Pierce's [type-system learning route](https://www.cis.upenn.edu/~bcpierce/tapl/main.html), then follow Wadler's author abstract into parametricity. The author index identifies Theorems for Free as a 1989 paper and links its original formats; only that abstract and attribution are checked here, not a complete proof read-through. Use current compiler documentation for Kotlin implementation behavior rather than projecting every System F property onto an effectful language.

> [!question]- Does a generic declaration guarantee pure parametric behavior?
> No. The stronger theorem depends on a language model and assumptions about effects, termination and available operations. Kotlin generic code can inspect values and perform effects.

> [!question]- Why can a generic list transformation duplicate elements under parametricity?
> Duplication reuses supplied T values. It does not require manufacturing an unrelated T or inspecting its hidden representation.

> [!question]- Does reified List-of-String validate every element?
> No. The runtime outer list check can succeed while nested elements remain unchecked, as the fixture's later ClassCastException demonstrates.

> [!question]- Why should a generic factory receive an explicit constructor function?
> A type parameter supplies constraints, not a universal construction or lifetime protocol. The factory states how values are obtained and can make sharing or ownership explicit.

Continue to [[variance-covariance]] for producer/consumer substitution, then [[type-erasure-reification]] for runtime type descriptions and validation. Return to [[type-systems-fundamentals]] for nominal roles and inference, or [[cs-foundations-overview]] to connect these contracts to the interop route.
