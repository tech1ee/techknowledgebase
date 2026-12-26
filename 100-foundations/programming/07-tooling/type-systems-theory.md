---
title: "Type systems: what they guarantee and where they stop"
created: 2026-01-09
modified: 2026-11-06
aliases:
  - "Type Systems: теория и практика систем типов"
type: concept
status: reviewed
confidence: high
lang: en
sources_checked: 2026-11-06
tags:
  - topic/programming
  - programming/types
  - cs-foundations/type-theory
  - type/concept
  - level/intermediate
related:
  - "[[type-systems-fundamentals]]"
  - "[[generics-parametric-polymorphism]]"
  - "[[variance-covariance]]"
  - "[[type-erasure-reification]]"
  - "[[memory-safety-ownership]]"
reading_time: 12
difficulty: 4
---

# Type systems: what they guarantee and where they stop

A type system gives a language rules for classifying values and deciding which operations are permitted. If a function expects a `CustomerId`, a checker can reject a call that passes an `OrderId`. If a result is declared nullable, a caller may have to handle absence before dereferencing it. These are practical guarantees: they make selected mistakes visible at selected boundaries.

They are not a general proof that a program is correct. A well-typed function can divide by zero, return the wrong customer's record, loop forever, or make an unauthorized change. Whether a type catches an error depends on the language's rules, the code being checked, and what entered the program. To understand a particular type system, ask four separate questions: **when are checks made, how is compatibility decided, how much is inferred, and which values cross unchecked boundaries?** The labels “strong” and “weak” do not answer these precisely.

This chapter is an orientation. For formal typing judgments, inference, nullability, and runnable contracts, continue to [[type-systems-fundamentals]]. Run its [Kotlin/Java contract suite](../../cs-foundations/04-type-systems/examples/check_type_contracts.py), [Python runtime exercise](../../cs-foundations/04-type-systems/examples/type_runtime.py), and [JavaScript coercion exercise](../../cs-foundations/04-type-systems/examples/type_coercions.cjs); those labs distinguish compiler refusals from observed runtime behavior. Later chapters develop [[generics-parametric-polymorphism]], [[variance-covariance]], and [[type-erasure-reification]].

## A type is a rule about permitted use

A type can express the values a variable may hold, operations available on those values, or relationships between declarations. A `String` supports string operations; a function type constrains how a callback is called; a domain wrapper can make two identifiers distinct even when both contain text.

```kotlin
@JvmInline value class CustomerId(val value: String)
@JvmInline value class OrderId(val value: String)
fun findCustomer(id: CustomerId) = id.value
fun broken() = findCustomer(OrderId("O-7"))
```

The last line is intentionally ill-typed: the [diagnostic fixture](../../cs-foundations/04-type-systems/examples/type-rejections/domain_id.kt) shows the compiler rejecting an `OrderId` where a `CustomerId` is expected. The wrapper prevents that particular mix-up at a statically checked call site. It does not establish that the customer exists, that `value` was parsed from a trustworthy source, or that the caller has permission to access the customer. Input validation, database constraints, and authorization remain separate responsibilities.

A type also is not a universal diagram of physical memory. A source-level value may be boxed or unboxed depending on its use and target. Object layout, ABI, optimization, and runtime representation are questions for the specific platform and compiler; they cannot be inferred from a name such as `Int` alone. See [[memory-model-fundamentals]] for the boundary between programming-language meaning and storage.

## Four questions that keep the vocabulary precise

### 1. When does the check happen?

A static checker reasons about source code before the affected operation executes. It can reject an incompatible call even if that branch is not reached in a particular run. A dynamic check examines actual values while a program runs. Many languages use both: statically checked code can still perform runtime casts, bounds checks, or validation of external input.

**Static versus dynamic is not compiled versus interpreted.** A dynamically typed language may be compiled or JIT-optimized; a statically typed program may execute on a virtual machine. The distinction is about when and what the type rules check, not how machine instructions are produced.

### 2. What makes two types compatible?

With **nominal typing**, compatibility follows declared identity and relationships: a type implements an interface, extends a class, or is the declared type itself. Kotlin and Java use nominal declarations for classes and interfaces.

With **structural typing**, compatibility can follow whether a value has members with types acceptable to the consumer. TypeScript is structurally typed: an object may satisfy an interface without declaring that it implements the interface. This does not mean every member must be identical; the language defines assignability and special cases. Its documentation also describes places where compatibility is deliberately permissive.

Python offers another variation. Ordinary duck-typed code may simply attempt an operation and handle failure. A `Protocol` can describe a structural contract for static type checkers. Marking a protocol `runtime_checkable` allows a limited runtime membership test; that test does not fully validate annotated attribute types or method signatures.

Neither nominal nor structural typing is universally safer or more flexible. A nominal domain type can keep identifiers distinct. A structural interface can let an existing object satisfy a new consumer without changing its declaration. Choose the rule that makes the intended relationship clear at the boundary.

### 3. How much does the programmer write?

A language may require explicit annotations, infer types from expressions, or combine both. In Kotlin, `val names = listOf("Ada", "Lin")` has a statically inferred type. The compiler has not abandoned types; it derived one under Kotlin's rules. An expected function type can also provide context for a lambda's parameter.

Inference solves constraints, and the precise algorithm differs by language and language feature. The [Kotlin specification](https://kotlinlang.org/spec/type-inference.html) describes local inference, expected information, and constraint solving. Hindley–Milner is an influential model, but modern languages add subtyping, overload resolution, nullability, generics, and other rules. Do not assume that every language implements the same inference algorithm or that every expression has one obvious type.

Use an explicit type when it clarifies an API, preserves a useful abstraction, or makes a surprising inference visible. Avoid annotation as decoration: repeating an obvious local type can add noise without strengthening the contract.

### 4. Where can values evade the rules?

Types describe values inside a particular checking system. Values often arrive from outside it: JSON, a database, Java code, native libraries, reflection, unchecked casts, or a dynamically typed component. A type annotation does not automatically parse or validate those values.

Python's official documentation states that annotations are not enforced by the Python runtime. A separate checker such as mypy or pyright may analyze them, but merely running the program does not perform that static analysis. For example:

```python
# Python 3.14: annotations do not enforce the argument types at runtime.
def add(left: int, right: int) -> int:
    return left + right

assert add("a", "b") == "ab"  # Runs, despite the annotations.
try:
    add("5", 3)                 # This executed operation raises TypeError.
except TypeError:
    pass
```

The first call succeeds because Python defines string concatenation. The second fails because the executed `+` operation does not define that string/integer combination. A static checker may flag both calls, but this example does not run one; it demonstrates Python runtime behavior only. See the [Python typing documentation](https://docs.python.org/3/library/typing.html) and [Python data model](https://docs.python.org/3/reference/datamodel.html).

Kotlin is statically typed, but interoperation still matters. A Java method may expose a platform type whose nullability Kotlin cannot fully know from the Java signature. The Kotlin compiler can insert checks at some boundaries, but that does not mean external data was validated against the application's business rules. Consult the [Kotlin Java interop guide](https://kotlinlang.org/docs/java-interop.html) and [null-safety guide](https://kotlinlang.org/docs/null-safety.html).

A safe boundary makes the transition explicit:

```mermaid
flowchart TB
    INPUT[Untrusted bytes or platform value] --> PARSE[Parse syntax and basic shape]
    PARSE -->|malformed| REJECT[Reject input]
    PARSE -->|parsed value| VALIDATE[Validate domain rules and authorization]
    VALIDATE -->|valid and permitted| STATIC[Static rules constrain permitted uses]
    VALIDATE -->|invalid or forbidden| REJECT
    STATIC -->|incompatible expression| REFUSE[Checker refuses before affected operation runs]
    STATIC -->|accepted expression| EXEC[Execute with runtime semantics]
    EXEC -->|defined result| RESULT[Result]
    EXEC -->|allowed failure or external effect| EFFECT[Exception, I/O, state change, or nontermination]
    CONTRACT[Types and declarations] -. constrain .-> STATIC
    POLICY[Business rules and access policy] -. govern .-> VALIDATE
```

A `CustomerId` constructor might reject an empty string, but only a lookup can establish existence and an authorization check can establish access. A type can carry evidence that a validation step occurred if the program's constructors and access boundaries enforce that discipline. It cannot vouch for assumptions that were never checked.

## Why “strong” and “weak” are poor rankings

“Strong typing” and “weak typing” have no single definition that orders all languages consistently. Some writers mean implicit coercion; others mean unchecked casts, representation reinterpretation, or memory safety. Those are different properties. Instead of ranking languages on one scale, describe the operation and its rule.

For example, Kotlin defines the standard-library extension `String?.plus(other: Any?): String`, so `"5" + 3` produces string concatenation ([standard-library API](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin/plus.html)). It does not therefore become dynamically typed. The compiler resolves a defined operation from the static types. Kotlin also does not silently widen an already typed `Int` variable to `Long`; use an explicit conversion such as `integer.toLong()`. An integer literal can be interpreted in an expected numeric type, which is a different rule from widening an existing variable. The [Kotlin type-system specification](https://kotlinlang.org/spec/type-system.html), [type-cast documentation](https://kotlinlang.org/docs/typecasts.html), and [JLS type chapter](https://docs.oracle.com/javase/specs/jls/se25/html/jls-4.html) and [conversion chapter](https://docs.oracle.com/javase/specs/jls/se25/html/jls-5.html) illustrate why specific rules are more informative than a slogan.

Similarly, JavaScript's `"5" + 3` produces a string, while `"5" - 3` performs numeric conversion. Those are specified operator semantics, not random behavior ([ECMAScript expression specification](https://tc39.es/ecma262/multipage/ecmascript-language-expressions.html)). The useful question is whether this operator's conversion matches the intent. If a value comes from a boundary, parse it once, validate it, and use a representation that makes later operations unambiguous.

## What type safety can—and cannot—mean

A type-safety result is relative to a formal language and its semantics. Informally, a soundness argument connects what a checker accepts with properties of execution under the model being studied. It does not establish that accepted code meets a product requirement, that an API call is authorized, or that a program terminates. Nor does one runtime exception automatically refute a theorem: the theorem may allow specified effects or state exactly which failures it excludes.

In everyday engineering, types can prevent classes of accidental misuse, make alternatives explicit, improve navigation, and let tools check refactors. Their value depends on which mistakes the domain actually has and how consistently values cross the checked boundary. Tests, runtime validation, code review, security policy, and operational monitoring answer different questions.

A practical design review can ask:

1. Which invalid states or mistaken substitutions should be rejected?
2. Which declarations express those differences clearly—nullable versus non-null, `CustomerId` versus `OrderId`, or a closed result type?
3. Which inputs bypass the checker, and where are they parsed and validated?
4. Which important properties remain behavioral, such as authorization, database consistency, or termination?
5. What concrete diagnostic, runtime check, or test demonstrates each claimed guarantee?

This approach avoids the false choice between “safe types” and “flexible types.” It replaces a vague ranking with specific, inspectable contracts.

## Continue from the model to the mechanisms

The deeper [[type-systems-fundamentals]] chapter introduces typing judgments, soundness boundaries, flow-sensitive facts and inference examples. [[generics-parametric-polymorphism]] explains how one implementation can operate over many types. [[variance-covariance]] asks when a generic value can be used through a related type. [[type-erasure-reification]] follows those source-level contracts into JVM and JavaScript runtime representations. For representation and ownership constraints, continue to [[memory-safety-ownership]]. Use [[programming-moc]] to browse the wider programming-practice section.

Primary references: [Kotlin type-system specification](https://kotlinlang.org/spec/type-system.html), [Kotlin null safety](https://kotlinlang.org/docs/null-safety.html), [Kotlin type checks and casts](https://kotlinlang.org/docs/typecasts.html), [Python typing](https://docs.python.org/3/library/typing.html), [PEP 544—Protocols](https://peps.python.org/pep-0544/), [TypeScript type compatibility](https://www.typescriptlang.org/docs/handbook/type-compatibility.html), and [Software Foundations: Types](https://softwarefoundations.cis.upenn.edu/plf-current/Types.html). The chapter uses these sources for the specific language rules cited; it does not claim to review entire language manuals or prove a formal soundness theorem.
