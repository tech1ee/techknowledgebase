---
title: "Type systems: guarantees, inference and runtime boundaries"
created: 2026-01-04
modified: 2026-10-30
type: concept
area: cs-foundations
confidence: high
reading_time: 34
difficulty: 5
status: published
tags:
  - topic/cs-foundations
  - type/concept
  - level/intermediate
related:
  - "[[generics-parametric-polymorphism]]"
  - "[[variance-covariance]]"
  - "[[type-erasure-reification]]"
prerequisites:
  - "[[compilation-pipeline]]"
  - "[[memory-model-fundamentals]]"
---

# Type systems: guarantees, inference and runtime boundaries

A type system assigns types to expressions and declarations, then uses rules to decide which combinations are permitted. A parameter of type `CustomerId` can prevent an order identifier from being passed accidentally. A nullable return type requires a caller to account for absence. A function type can constrain how a callback may be called. These guarantees are useful because they make particular mistakes visible before an affected operation runs.

The guarantee depends on the language, the rules being checked and the boundaries that introduce values. A well-typed division can still divide by zero. A Java platform method can return null to Kotlin. A string accepted as a customer identifier can refer to the wrong tenant. Types describe some constraints; validation, authorization, lifetime management and effects supply others.

Read [[compilation-pipeline]] for where checking fits into a compiler and [[memory-model-fundamentals]] for why a semantic type is not a universal object-layout diagram. This chapter builds the vocabulary needed for [[generics-parametric-polymorphism]], [[variance-covariance]] and [[type-erasure-reification]]. Its [Kotlin/Java contracts](examples/check_type_contracts.py), [Python exercise](examples/type_runtime.py) and [JavaScript coercion exercise](examples/type_coercions.cjs) distinguish compiler refusals from defined runtime behavior.

## A type classifies permitted uses of a value

A type can describe a set of possible values, supported operations, relationships with other types or a more specific domain role. `Boolean` supports logical operations; a function type describes arguments and results; `String?` permits a string or null in Kotlin. A user-defined customer identifier can distinguish two values that share the same underlying string representation.

A useful formal notation is `Γ ⊢ e : T`: under the assumptions in context Γ, expression e has type T. If Γ states that x is an integer and the literal 1 is an integer, an integer-addition rule can conclude that x + 1 is an integer. The conclusion follows from rules and assumptions; it does not mean the checker executes every possible addition in the program.

```mermaid
flowchart LR
    A[Context says x has type Int] --> R[Apply integer addition typing rule]
    B[Literal 1 has type Int] --> R
    R --> C[Conclude x plus 1 has type Int]
    U[Untrusted input text] --> V[Parse and validate before establishing an Int value]
    V --> B2[Value enters typed program boundary]
```

A source type also does not determine one physical size in every context. Kotlin `Int` has specified numeric semantics, but boxing, nullable representation, arrays, fields, optimization and platform ABI affect storage. The [Kotlin numeric documentation](https://kotlinlang.org/docs/numbers.html) explains numeric types and conversions, while the [JVM specification](https://docs.oracle.com/javase/specs/jvms/se27/html/jvms-2.html) distinguishes computational types and representation choices. “Every Boolean occupies exactly one byte on the JVM” is not a sound general layout rule.

Types help documentation, tool-assisted navigation, error detection and optimization because they constrain possible interpretations. They do not make a signature complete documentation of business meaning, prove a refactor preserves all behavior, or impose one universal productivity advantage over another language. Those outcomes require the actual codebase, workload and evidence.

## Static checking and dynamic checks can coexist

Static checking reasons about a program without executing that program's ordinary operations. A checker can reject an incompatible argument even on a branch not taken in the current run. Dynamic checks examine actual values or operations during execution. A runtime might reject a missing method, an invalid array store or a cast even though other parts of the program were checked statically.

This is not equivalent to compiled versus interpreted execution. A dynamically typed language can be compiled and optimized, while a statically checked language can execute bytecode through an interpreter. Nor does static checking simulate every path or prove arbitrary assertions. It applies a tractable rule system that intentionally leaves many properties outside its scope.

The [Python typing documentation](https://docs.python.org/3.14/library/typing.html) explicitly states that runtime Python does not enforce function and variable annotations. A separate checker can use them, but its analysis is a different action from running the function. This complete Python example exposes that boundary:

```python
def add(left: int, right: int) -> int:
    return left + right

assert add(2, 3) == 5
assert add("a", "b") == "ab"  # Deliberately violates the annotation.
try:
    add("5", 3)
except TypeError:
    print("executed addition rejects this operand combination")
else:
    raise AssertionError("expected unsupported operand combination")
```

The second call executes string concatenation despite the integer annotations. The third fails because the executed operation lacks that string/integer combination. These are actual Python 3.14.4 observations; no mypy or pyright result is implied. The [Python data model](https://docs.python.org/3.14/reference/datamodel.html) defines how operations are dispatched and unsupported operands handled.

Gradual typing studies systems that combine static and dynamic regions with explicit rules for their interaction. Jeremy Siek's [author introduction](https://jsiek.github.io/home/WhatIsGradualTyping.html) explains the motivation and his work with Walid Taha. Adding optional annotations alone does not automatically provide every guarantee of a formal gradual type system. The behavior of casts, unknown values and unchecked escape hatches matters at the boundary.

## Explain conversions instead of ranking “strong” and “weak” languages

“Strong typing” and “weak typing” have no single definition that supplies a universal ordering of languages. Different discussions use them for implicit coercion, unchecked casts, representation reinterpretation or memory safety. Those properties deserve their own names. A table that ranks Python, Kotlin, C and JavaScript along one line hides the precise operation a learner needs to understand.

JavaScript defines `"5" + 3` as string concatenation, while `"5" - 3` uses numeric conversion. Those results are specified rather than unpredictable. Mixed BigInt/Number addition can still throw. The [ECMAScript expression specification](https://tc39.es/ecma262/multipage/ecmascript-language-expressions.html#sec-addition-operator-plus) defines the conversion and operator rules; the Node 25.4.0 fixture executes these cases, including explicit conversion and object-to-primitive behavior in a declared expression context.

Kotlin also permits `"5" + 3`, producing `"53"`, through its [string concatenation operation](https://kotlinlang.org/docs/strings.html). This does not make Kotlin dynamically typed. The expression is accepted according to a statically known operation. Python rejects that particular operand combination, but it accepts other combinations according to its own operation protocols.

Integer literals need another distinction. Kotlin accepts `val wide: Long = 42` because an integer literal can be interpreted using its expected type. It does not follow that an already typed Int variable can be assigned to Long without conversion. The lab accepts the contextual literal, rejects `val wide: Long = integer` when integer is Int, and accepts `integer.toLong()`.

| Question | Precise property to examine |
|---|---|
| Will an incompatible argument be diagnosed before this code executes? | The static checker's rules and configured escape hatches. |
| Does this operation convert a string to a number? | The particular operator's coercion/overload semantics. |
| Can a pointer be reinterpreted without validation? | The language's unsafe operations and memory model. |
| Can an unexpected runtime value cross this interface? | Interop, deserialization, casts, annotations and runtime guards. |
| Does accepted code preserve the intended business rule? | Which rule is encoded in types, and which still needs validation. |

## Compatibility can follow declarations or structure

Nominal compatibility follows declared type identity and relationships such as implementing an interface. In Kotlin, a class with a `name: String` property does not implement a `Named` interface merely because its shape looks suitable. The declaration must establish that relationship. Identity means the relevant declaration, not just two types having the same short spelling in different modules or loaders.

Structural compatibility follows the required members and their compatible types under the language's rules. A source object can have additional members; “the structures must be identical” is too restrictive. The [TypeScript compatibility handbook](https://www.typescriptlang.org/docs/handbook/type-compatibility.html) uses this model and documents deliberately permitted unsound operations. It also describes exceptions and special rules, so structural typing should not be reduced to a check that property names happen to match.

```mermaid
flowchart LR
    A[Object has a name member] --> N{Nominal Named parameter}
    N -->|declared implementation| Y[Compatible under declaration rules]
    N -->|shape alone| X[Not sufficient in Kotlin]
    A --> S{Structural name requirement}
    S -->|member type is compatible| Z[May satisfy structural contract]
    S -->|name exists but type differs| W[Shape spelling alone is insufficient]
```

Duck-typed code attempts the operation on the value it receives and relies on the runtime protocol succeeding. The Python fixture passes two unrelated objects with `speak()` methods, then observes AttributeError for an object without that operation. That is a useful programming style, but the presence of one member does not establish every semantic expectation of the caller.

Python [Protocols](https://typing.python.org/en/latest/spec/protocol.html) can describe structural requirements for static tools. A runtime-checkable Protocol performs limited runtime membership checks; it does not fully validate annotated member types or call signatures. The fixture accepts an object whose `name` exists but contains an integer, then shows that a string operation on that member fails. Runtime membership and static compatibility are separate evidence.

Nominal and structural choices offer different ways to express intent and reuse, rather than one universal winner. Nominal wrappers can distinguish customer and order identifiers even when both contain strings. Structural interfaces can let an existing implementation satisfy a consumer without modifying the original declaration. Language interoperability and the desired abstraction boundary influence which design is useful.

## Inference solves constraints under the language's rules

Type inference finds types that satisfy constraints generated from expressions and their expected contexts. In Kotlin, `listOf(1, 2, 3)` can infer a statically usable integer list. An expected function type `(String) -> Int` provides the parameter type for `{ it.length }`. Neither case turns the variable into a dynamically typed value.

A simple equality-based inference example begins with a function's unknown argument type α. Applying integer addition to its argument constrains α to Int, and the result is Int. More expressive languages add subtyping, overload resolution, variance, nullability and constraints from lambda bodies. Solving those constraints is not always just replacing equal variables with one concrete type.

The [Kotlin inference specification](https://kotlinlang.org/spec/type-inference.html) describes local inference, expected information, constraint solving and builder-style inference. Hindley–Milner inference provides an important theoretical route, including principal types for its language fragment. Kotlin's full type system is not simply Algorithm W with different syntax, and a checker for one language fragment should not be assumed to infer every feature of another language.

Mixed-value expressions can infer a type broader or more intricate than the programmer intended. An explicit public signature documents the intended abstraction and can keep inference changes from silently changing an API. An annotation should constrain a useful contract; it should not merely repeat every local type when the expression is already clear.

This complete Kotlin example combines expected-type information, explicit conversion, nominal domain roles and nullable handling. It runs under the same Kotlin/JVM compiler as the main lab.

```kotlin
@JvmInline
value class CustomerId(val text: String) {
    init { require(text.isNotBlank()) }
}

fun customerLabel(id: CustomerId): String = id.text

fun main() {
    val integer: Int = 42
    val literal: Long = 42
    check(literal == integer.toLong())
    val length: (String) -> Int = { it.length }
    check(length("hello") == 5)
    val nickname: String? = null
    check((nickname?.length ?: 0) == 0)
    check("5" + 3 == "53")
    check(customerLabel(CustomerId("C-7")) == "C-7")
    println("typed operations and boundary checks passed")
}
```

The constructor checks a value-level condition before creating the wrapper through this ordinary API. Its type then preserves the distinction between customer and order identifiers in typed calls. It does not establish that the customer exists, belongs to the caller or is authorized for an operation; [[authentication-authorization]] and [[auth-authorization-models]] develop those separate checks. [[generics-parametric-polymorphism]] extends these abstractions across types, while [[variance-covariance]] examines compatibility when a type appears inside another type.

## Flow-sensitive narrowing depends on stable evidence

Kotlin smart casts use facts learned from control and data flow. Inside `if (value is String)`, a stable parameter can be used as a string. After excluding null, a stable nullable reference can be treated as non-null in the relevant path. The [smart-cast documentation](https://kotlinlang.org/docs/typecasts.html) and inference specification state when those facts remain usable.

A mutable property or custom getter can change between the check and the access. The compiler therefore rejects some apparent narrowing opportunities. The lab includes a property checked as String and immediately accessed as though it were stably narrowed; Kotlin refuses it with a specific smart-cast diagnostic. Reading a suitable value into a local snapshot can establish a different, stable fact, though it does not synchronize a multi-field concurrent invariant.

Kotlin distinguishes nullable types from non-nullable types, but its [null-safety documentation](https://kotlinlang.org/docs/null-safety.html) still lists possible causes of runtime null failures, including explicit assertions and interoperation. The [Java interop guide](https://kotlinlang.org/docs/java-interop.html) explains platform types and their flexibility. A non-null Kotlin expectation at a platform boundary can require a runtime check.

The Java fixture returns either a string or null without nullability annotations. Kotlin accepts assignment of that platform result to String; the non-null case succeeds and the null case throws at the boundary. This illustrates why an external declaration's apparent static convenience is not evidence that foreign code cannot return an invalid value.

## Soundness names a theorem and its permitted outcomes

Type soundness is relative to a specified language, typing rules and operational semantics. A common proof divides the argument into **progress**, meaning a closed well-typed term is already a value or can take an allowed step, and **preservation**, meaning an evaluation step preserves the appropriate typing judgment. The [Software Foundations types chapter](https://softwarefoundations.cis.upenn.edu/plf-current/Types.html) develops such arguments for a small language.

“Cannot go wrong” therefore needs a definition of going wrong. A language can permit a typed arithmetic operation to throw a specified exception, rather than permit it to interpret arbitrary storage as an incompatible object. A well-typed computation can also fail a business assertion, run out of resources or fail to terminate. A theorem about a small calculus should not be silently extended to unsafe code, FFI, reflection or a different runtime.

Java array covariance is a useful counterexample to an oversimplified soundness claim. Assigning a String array to an Object-array variable is permitted, but the runtime checks stores against the array's actual component type. An incompatible store throws ArrayStoreException before inserting that value. The [Java array specification](https://docs.oracle.com/javase/specs/jls/se27/html/jls-10.html) makes this runtime obligation explicit.

```java
public final class ArrayStoreBoundary {
    public static void main(String[] args) {
        String[] names = {"safe"};
        Object[] objects = names;
        try {
            objects[0] = Integer.valueOf(7);
            throw new AssertionError("expected checked store rejection");
        } catch (ArrayStoreException expected) {
            if (!names[0].equals("safe")) {
                throw new AssertionError("invalid value reached array");
            }
            System.out.println("runtime guard preserved array constraint");
        }
    }
}
```

This complete Java 17 example demonstrates a dynamic check in a statically checked language. It does not show that arbitrary integers can successfully inhabit String-array elements. Raw types and unchecked casts introduce other boundaries, but their consequences also need precise analysis rather than a blanket “Java is unsound” label. The TypeScript handbook, by comparison, explicitly documents unsound allowances in its own static model.

```mermaid
flowchart LR
    A[Statically accepted reference conversion] --> B[Runtime array retains String component type]
    B --> C[Attempt to store Integer]
    C --> D[Runtime component check rejects store]
    D --> E[ArrayStoreException and original String remains]
```

A sound checker can be conservative. Under a simple rule requiring both branches of an if-expression to share a type, it rejects `if true then 0 else false`, even though a human can see which branch runs. Completeness would require stating exactly which semantic property the checker is expected to recognize. Decidable checking for a practical language does not amount to a complete decision procedure for every property of arbitrary programs.

## Types as propositions need a suitable logical setting

The Curry–Howard correspondence relates types to propositions and well-typed terms to proofs in an appropriate calculus. A function type A → B corresponds to implication, a product to conjunction, and a tagged alternative to disjunction. Philip Wadler's [Propositions as Types](https://homepages.inf.ed.ac.uk/wadler/papers/propositions-as-types/propositions-as-types.pdf) develops the relationship and its historical roots.

A total function constructing B from A can represent an implication proof in the corresponding setting. A general-purpose function that can loop forever, throw or invoke an unchecked escape hatch does not establish that a usable B will be produced. The Kotlin fixture calls a Nothing-returning function that throws; accepting its type does not turn the exception into a constructive proof of every proposition.

Kotlin `Nothing` has no ordinary returning values and is useful for expressions that do not complete normally, while Unit supplies an ordinary result value for operations without an interesting result. The [Kotlin type-system specification](https://kotlinlang.org/spec/type-system.html) explains top, bottom, nullable, function and flexible types. Keep these language meanings separate from a claim that every Kotlin program is a total proof term.

## Historical sources and a practical learning route

Benjamin Pierce's [Types and Programming Languages author page](https://www.cis.upenn.edu/~bcpierce/tapl/main.html) gives a route through operational semantics, simple types, reconstruction, subtyping and polymorphism. Its contents and dependencies help organize study; this review does not claim to have read the complete textbook. The linked Software Foundations chapter offers an executable proof-oriented next step, though its proof assistant was not run in this chapter's native checks.

Cardelli and Wegner's [On Understanding Types, Data Abstraction, and Polymorphism](https://lucacardelli.name/Papers/OnUnderstanding.A4.pdf) develops distinctions needed to discuss abstraction and polymorphism more carefully than a strong/weak language ranking. Selected classification sections were checked here. Wadler supplies a route into Church, Curry, Howard and the connections with logic; Siek's author article introduces the gradual-typing problem. Use their definitions in context rather than assigning every modern feature one unqualified inventor or date.

The local exercises pass **15 Kotlin assertions, four Java conditions, eight Python conditions and six Node conditions**, plus **seven specific Kotlin compiler refusals**. They distinguish contextual literals, defined concatenation, inferred/static contracts, domain identity, smart-cast stability, nullable access, exhaustive alternatives, checked platform nulls and array stores, annotation boundaries and runtime protocol limits. The Java fixture also compiles and executes a Java 17 pattern variable; the old claim that Java always requires a repeated explicit cast is obsolete. Current [Java statement rules](https://docs.oracle.com/javase/specs/jls/se27/html/jls-14.html) provide the language context.

The three complete examples above are compiled or executed independently, repeating overlapping contracts rather than adding unique cases. The [verification record](../../../900-system/_audits/type-systems-checks-2026-10-30.json) retains compiler diagnostics, versions, exact artifacts and source scope. Actual execution uses Kotlin 2.4.21/JVM 17, Python 3.14.4 and Node 25.4.0; TypeScript compatibility is documented from its handbook, with no TypeScript checker execution claim.

> [!question]- Why is an accepted integer division not proof that the function returns normally?
> Its operand and result types constrain the operation, while division by zero has a separate specified failure behavior. Normal termination is a stronger property.

> [!question]- Why does Kotlin accept a Long-context literal but reject assigning an Int variable to Long?
> The literal receives type information from its expected context. The variable already has an Int type and requires an explicit conversion for that assignment.

> [!question]- Why does a runtime-checkable Python Protocol not prove the member has its annotated type?
> Its membership check is limited. The fixture's integer-valued name passes the attribute check while a later string operation still fails.

> [!question]- What should you ask before treating a typed identifier as authorized input?
> Determine what construction validated, what authority supplied the value, which tenant/resource it identifies and which permission check the operation requires.

Continue to [[generics-parametric-polymorphism]] for abstraction across types, then [[variance-covariance]] for substitutability and [[type-erasure-reification]] for runtime evidence. Connect [[memory-safety-ownership]] when a type must also constrain lifetime or access, and [[cs-foundations-overview]] when crossing into an ABI or foreign-language boundary.
