---
title: "Variance: safe substitution for producers, consumers and callbacks"
created: 2026-01-04
modified: 2026-10-30
type: deep-dive
area: cs-foundations
confidence: high
reading_time: 32
difficulty: 7
status: published
tags:
  - topic/cs-foundations
  - type/deep-dive
  - level/advanced
related:
  - "[[generics-parametric-polymorphism]]"
  - "[[type-erasure-reification]]"
prerequisites:
  - "[[type-systems-fundamentals]]"
  - "[[generics-parametric-polymorphism]]"
---

# Variance: safe substitution for producers, consumers and callbacks

Variance describes how changing a type argument affects substitutability of the resulting type. A source of dogs can satisfy a caller expecting a source of animals, because each returned dog is an animal. A consumer that accepts every animal can satisfy a caller that only supplies dogs. A mutable cell that accepts and returns its element type cannot generally support either substitution without restricting its interface.

The useful question is what a caller is allowed to do through the substituted view. Reading, replacing an element, supplying a callback and clearing a collection are different operations. “Read-only,” “immutable,” “unknown element type” and “covariant” describe different properties, even when an introductory example happens to combine them.

[[type-systems-fundamentals]] introduces subtyping and checking, while [[generics-parametric-polymorphism]] explains parameters and projections. This chapter derives the substitution directions, follows nested function positions, compares Kotlin projections with Java wildcards, and tests an intentional variance-check escape. The [Kotlin/Java lab](examples/check_variance_contracts.py) retains complete [Kotlin contracts](examples/VarianceContracts.kt), [Java collection contracts](examples/VarianceJava.java) and specific compiler refusals.

## Follow the direction of the required operation

Write `Dog <: Animal` to mean Dog is a subtype of Animal. For a covariant constructor F, the relationship extends in the same direction: F-of-Dog can be used as F-of-Animal. For a contravariant constructor, the relationship reverses. An invariant declaration does not generally permit changing the argument merely because that argument has a subtype relationship.

```mermaid
flowchart LR
    D[Dog] -->|assignable to| A[Animal]
    SD[Source of Dog] -->|covariant substitution| SA[Source of Animal]
    KA[Sink accepting Animal] -->|contravariant substitution| KD[Sink accepting Dog]
    CD[Mutable cell of Dog] --x CA[Mutable cell of Animal]
```

The normal arrows describe the stated assignments, while the crossed edge marks refused mutable-cell widening. These relationships do not imply object copying or that every type constructor follows the same rule. A function can return an Animal value that happens to be a Dog, but this alone does not establish an arbitrary mutable collection conversion.

Imagine that a mutable dog list could be widened to a mutable animal list. Through the animal view, another caller could replace its first element with a Cat. Reading that same position through the original dog view would then demand a Dog from storage containing a Cat. The conflict is between the capabilities of two aliases; it is not solved by placing a different label on the same object.

Kotlin MutableList is therefore invariant in its element parameter. Kotlin read-only List declares a covariant element parameter. The [generics guide](https://kotlinlang.org/docs/generics.html) defines these relationships, and the native lab verifies both useful substitutions and the refused mutable-list assignment. A read-only list view can still reflect mutations performed through another alias, as demonstrated in the preceding chapter.

## Producers preserve direction, consumers reverse it

For `Source<out T>` with an operation returning T, a Source-of-Dog supplies everything a Source-of-Animal caller requires from that operation. The caller can use the result as Animal without being allowed to insert arbitrary animals into the source. Other methods can take unrelated parameters, such as an index, without violating that relationship.

For `Sink<in T>` with an operation accepting T, a sink accepting any Animal can accept every Dog the narrower caller will provide. The reverse substitution fails because a dog-only sink is not required to accept a Cat. The lab gives an animal sink a dog-specific view and verifies the actual received object, then separately compiles the unsafe reverse assignment and observes refusal.

An `in T` interface may return values whose types do not expose T covariantly, such as a fixed String label. An `out T` source may update a private integer counter when producing a result. The lab checks both. Variance constrains the exposed type relationship; it is not a general ban on return values, state changes or internal mutation.

Kotlin's [type-parameter variance rules](https://kotlinlang.org/spec/declarations.html#type-parameter-variance) govern declaration-site `out` and `in`. Constructors can receive values used to create an instance before callers use its variant interface; the familiar producer shorthand does not prohibit creating a source from a T value.

## Function inputs reverse and results preserve direction

Suppose a caller needs a function from Dog to Animal. A replacement that accepts any Animal and returns a Dog is suitable: every supplied Dog is accepted, and each returned Dog satisfies the Animal expectation. A replacement that accepts only a narrower argument would not accept all the calls the caller is entitled to make.

In the ordinary function subtyping rule, inputs are contravariant and results are covariant. For compatible arity and the relevant language's function kinds, `(Animal) -> Dog` can satisfy `(Dog) -> Animal`. The [Kotlin function-type specification](https://kotlinlang.org/spec/type-system.html#function-types) defines its function-type relationships, and the lab executes the accepted assignment while compiling the reverse one as an expected refusal.

This complete Kotlin example also introduces a nested callback position. The same Dog source can be viewed through an Animal source contract, and its visitor safely passes the produced value to a supplied callback.

```kotlin
open class Animal(val name: String)
class Dog(name: String) : Animal(name)
class Source<out T>(private val item: T) {
    fun next(): T = item
    fun visit(action: (T) -> Unit) { action(item) }
}

fun main() {
    val dogs = Source(Dog("Ada"))
    val animals: Source<Animal> = dogs
    check(animals.next().name == "Ada")
    val visited = mutableListOf<String>()
    dogs.visit { visited += it.name }
    check(visited == listOf("Ada"))
    val acceptsAnimal: (Animal) -> Dog = { Dog(it.name) }
    val needsDog: (Dog) -> Animal = acceptsAnimal
    check(needsDog(Dog("Bea")).name == "Bea")
    println("producer, callback and function substitutions checked")
}
```

This rule must be checked against the language in use. TypeScript's [strictFunctionTypes option](https://www.typescriptlang.org/tsconfig/strictFunctionTypes.html) documents stricter checks for function syntax while retaining compatibility exceptions for method syntax. The same variance vocabulary does not imply identical acceptance rules in every compiler or configuration. TypeScript behavior here is source-checked, separate from actual Kotlin/JVM execution.

## Nested positions compose rather than following word order

A direct method result is a positive position; a direct method parameter is negative. A function's parameter reverses position again, while its result preserves it. In `visit(action: (T) -> Unit)`, T appears inside a callback parameter that is itself a method parameter. The two reversals make its overall occurrence positive, so it is compatible with the source's `out T`.

| Exposed shape | Overall occurrence of T | Consequence for a suitable declaration |
|---|---|---|
| Method returns T | Positive | Compatible with out T. |
| Method accepts T | Negative | Compatible with in T. |
| Method accepts a T-to-Unit callback | Positive: two reversals | A covariant source can pass its T to that callback. |
| Method returns a T-to-Unit callback | Negative | A contravariant consumer can expose that consuming callback. |
| Method returns an invariant MutableList-of-T | Invariant use inside the result | A top-level return position alone does not make it covariant. |

The lab implements both callback directions and a nested producer function. It also verifies that returning MutableList-of-T from an out-T interface is refused: the recipient of that mutable list would gain element-input capabilities. “T never appears anywhere inside an argument” is therefore an incorrect way to memorize covariance.

When an API needs both roles, an invariant implementation can expose separate variant interfaces. The native Cell implementation has a dog-specific writing view and an animal-producing reading view. The views describe different permitted operations on the same object. They do not widen the underlying cell into a writable cell of every Animal.

## Declaration-site variance and use-site projections solve related problems

Declaration-site variance makes a relationship part of a type's API. Kotlin's read-only List can be covariant for all its ordinary uses because its interface does not expose arbitrary element insertion. Use-site projection instead restricts one use of a type whose declaration may remain invariant.

A `MutableList<out Animal>` view can read elements as Animal while denying an insertion that would require knowing the original argument. A `MutableList<in Dog>` view can accept a Dog, but an existing element might be a Cat if the underlying list is a MutableList-of-Animal. The lab constructs that exact case: reading through the in-projected view has an Any? upper bound, and the first actual value is a Cat.

A projection restricts a view; it does not rebuild the collection or make it immutable. The out-projected mutable view in the fixture can clear the backing dog list. A star projection applies the safe unknown-argument rules described in [[generics-parametric-polymorphism]], including Kotlin's refusal of null insertion through MutableList<*>.

The standard [Comparable interface](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin/-comparable/) declares its comparison argument contravariantly. An object capable of comparing itself with any Animal can satisfy a contract that only passes Dogs to `compareTo`. This concerns the method's argument, not a claim that Comparable itself is a two-input comparator; Comparator and a comparison function are different API shapes.

## PECS describes how a method uses an argument

The Java mnemonic **Producer Extends, Consumer Super** helps choose bounded wildcard views. Read source values through `? extends T`; supply T values to a destination through `? super T`. The [Kotlin guide](https://kotlinlang.org/docs/generics.html) attributes the mnemonic and its discussion to Joshua Bloch's *Effective Java*, third edition, Item 31. That is a reading route, not a claim of a complete book review here.

A producer view still permits operations that do not consume the unknown element type, such as clearing a mutable list. A consumer view can still be read, but its safe static result is generally Object. In Java, null can be passed through an extends wildcard because it is compatible with the captured reference type; actual storage can still reject null or mutation under its own API policy. The lab uses a mutable ArrayList that accepts it. This differs from Kotlin's projected Nothing input rule.

The [Java type specification](https://docs.oracle.com/javase/specs/jls/se27/html/jls-4.html) defines wildcard capture, subtyping and null-type relationships. The fixtures compile both an attempted integer insertion through an extends view and an attempted Number read through a super-Integer view as specific refusals. These are static capability limits, not evidence that the underlying objects never contain integers or numbers.

## Collections.copy replaces existing slots; an append helper has another contract

A type-correct signature does not determine an operation's effect. Java [Collections.copy](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/util/Collections.html#copy%28java.util.List,java.util.List%29) copies each source element to the corresponding existing destination index. The destination must have sufficient size and support the needed replacement operation. Extra destination elements remain untouched.

An ArrayList constructed with a capacity argument can still have size zero, so reserving capacity alone does not satisfy that precondition. A fixed-size list can support replacement and therefore support copy while refusing append. The native Java fixture checks both cases, as well as a nonempty copy into an unmodifiable destination that refuses the required replacement.

```mermaid
flowchart LR
    S["Source: [1, 2]"] --> C[Collections.copy]
    D["Destination: [0, 0, 99]"] --> C
    C --> R["Result: [1, 2, 99], size remains 3"]
    S --> A[Separately named append helper]
    P["Destination prefix: [100]"] --> A
    A --> AR["Result: [100, 1, 2]"]
```

This complete Java 17 example demonstrates the replacement contract. It uses explicit checks because ordinary Java assert statements require a separate runtime flag to be enabled.

```java
import java.util.*;

public final class CopyContract {
    public static void main(String[] args) {
        List<Integer> source = List.of(1, 2);
        List<Number> destination = new ArrayList<>(Arrays.asList(0, 0, 99));
        Collections.copy(destination, source);
        if (!destination.equals(Arrays.asList(1, 2, 99))) {
            throw new AssertionError("replacement or untouched tail differs");
        }
        if (destination.size() != 3) throw new AssertionError("copy appended");
        List<Number> capacityOnly = new ArrayList<>(10);
        try {
            Collections.copy(capacityOnly, source);
            throw new AssertionError("expected insufficient-size refusal");
        } catch (IndexOutOfBoundsException expected) {
            System.out.println("copy requires size, not reserved capacity");
        }
    }
}
```

An explicitly named append helper can use the same producer/consumer type relationships while retaining old elements and adding new ones. In Kotlin, a source parameter can simply be `List<T>` because List already declares covariance; repeating `out` on that use is unnecessary. The lab's Kotlin and Java append helpers have that distinct effect and test that the old destination prefix remains.

## A variance annotation cannot prove behavioral substitutability

Type compatibility ensures the operations fit the declared type relationships. Behavioral substitutability additionally concerns the specifications clients rely on: accepted inputs, promised results, invariants, effects and history. Liskov and Wing's [A Behavioral Notion of Subtyping](https://www.cs.cmu.edu/~wing/publications/LiskovWing94.pdf) develops this distinction using specifications, rather than treating every syntactically compatible implementation as behaviorally interchangeable.

A replacement must respect the preconditions clients were promised and preserve the required postconditions, invariants and relevant history constraints. These are safety and state/history obligations; a progress requirement needs additional reasoning. A compatible function type can still hide a violation of a documented ordering, authorization rule or progress promise. Conversely, an exception permitted by the contract is not automatically a substitution violation. State the client-visible obligation before deciding whether an implementation meets it. [[synchronization-primitives]] shows why types also do not establish progress under every schedule or preserve a multi-field invariant without the required protocol.

Kotlin's [UnsafeVariance annotation](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin/-unsafe-variance/) and [annotation specification](https://kotlinlang.org/spec/annotations.html#kotlin.unsafevariance) let a declaration suppress particular variance diagnostics. The name does not describe an automatic runtime repair. The fixture deliberately uses it on a replacing method of an out-T box, widens a dog box to an animal box, stores a Cat through that alias, then observes ClassCastException when the original dog view demands Dog behavior.

That bounded counterexample identifies which proof obligation was bypassed. It is not a recommended container design. Prefer an invariant mutable implementation, a properly projected use, or separate source/sink interfaces when those express the required operations. If a low-level library suppresses variance checks, its author must justify why the actual exposed operations remain safe.

## Verification and deeper study

The local fixtures pass **18 Kotlin assertions and 11 Java conditions**, plus **eight specific Kotlin compiler refusals and two Java compiler refusals**. They cover source/sink and function direction, nested polarity, mutable state behind covariance, projected reads/writes/clear, safe split interfaces, Comparable's input, the explicit UnsafeVariance failure, Java wildcard null behavior, copy/append semantics, capacity versus size and fixed-size versus unmodifiable destinations. The [verification record](../../../900-system/_audits/variance-checks-2026-10-30.json) retains exact versions, diagnostics, sources and artifacts.

Both complete chapter examples compile and run separately as overlapping checks. Execution uses Kotlin 2.4.21/JVM 17 and javac/Java 17; current Java 27 and TypeScript documents are source evidence, not engine execution claims. Compiler outputs are temporary, existing public jars remain unchanged, and no shared service is used.

For the next level, derive the sign of a nested callback type before asking the compiler, then compare its diagnostic with the capabilities you expected a caller to gain. Trace a replacement through both aliases of an invariant mutable object, and explain why splitting its interfaces can safely expose a narrower set of operations. Finally, inspect an unfamiliar collection API's actual mutation and sizing contract instead of inferring it from PECS alone.

Use the Liskov–Wing paper for behavioral specifications and Pierce's [type-system learning route](https://www.cis.upenn.edu/~bcpierce/tapl/main.html) for structural subtyping and function types. Selected introductory specification criteria from the paper were checked here; neither a full book read-through nor a theorem-prover execution is claimed. Continue to [[type-erasure-reification]] to understand the runtime evidence behind casts and generic type checks.

> [!question]- Why can an Animal consumer be used where a Dog consumer is required?
> Every Dog the narrower caller supplies is an Animal the broader consumer can accept. Reversing the substitution would allow calls the dog-only consumer does not support.

> [!question]- Why may out T appear inside a visitor callback parameter?
> The callback's input reverses position, and placing that callback in a method parameter reverses it again. The overall occurrence is positive.

> [!question]- Why does reserved ArrayList capacity not make Collections.copy succeed?
> Capacity is allocated storage, while copy replaces existing indexed elements. A destination with size zero has no such elements even when its capacity is large.

> [!question]- Does a successful variance check prove the object is immutable or behaviorally correct?
> No. It establishes the checked type-parameter relationships. Mutation policy, effects, invariants and behavioral specifications require their own contracts.

Return to [[generics-parametric-polymorphism]] for bounds and star projections, or follow [[cs-foundations-overview]] into the runtime type-evidence and interop sequence.
