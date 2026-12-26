---
title: "Factory Functions, Factory Method, and Abstract Factory"
aliases:
  - "Factory: создание объектов без привязки к конкретным классам"
created: 2026-02-19
modified: 2026-11-06
type: concept
tags:
  - topic/programming
  - topic/design-patterns
  - topic/kotlin
  - pattern/creational
related:
  - "[[design-patterns-overview]]"
  - "[[singleton-pattern]]"
  - "[[builder-pattern]]"
  - "[[solid-principles]]"
  - "[[oop-fundamentals]]"
  - "[[kotlin-oop]]"
  - "[[android-dependency-injection]]"
---

# Factory Functions, Factory Method, and Abstract Factory

“Factory” is used for several related ideas: a function that returns a value, a class that selects a product, an inheritance hook in the GoF Factory Method pattern, and an interface that creates a family in Abstract Factory. The shared concern is construction, but the structures and trade-offs differ. Naming the exact intent prevents an ordinary constructor helper from inheriting the obligations of a much larger pattern.

A factory is useful when it makes a decision or contract visible: validate and normalize input, choose among implementations, keep a product family consistent, hide an implementation boundary, or give callers a stable creation API. It adds little when it merely forwards the same arguments to one obvious constructor. In that case the extra type, indirection, and tests cost more than the problem they solve.

This note starts with the small factory function most Kotlin developers encounter, then builds the two classic GoF patterns from their participants and concrete behavior. The examples are deliberately small and compile together in [FactoryExamples.kt](FactoryExamples.kt). They demonstrate API and selection contracts, not production payment, UI, plugin-security, or performance behavior.

## Prerequisites and a useful distinction

You should be comfortable with classes, constructors, interfaces, inheritance, and Kotlin functions. If pattern names are new, begin with [[design-patterns-overview]]. For construction that accumulates choices before validation, see [[builder-pattern]]. For one globally shared instance and its lifetime, compare [[singleton-pattern]].

A **factory function** is any function whose purpose is to return a constructed value. It may be a top-level Kotlin function, a companion-object function, or a method on a provider. “Static factory” is common terminology in Java literature; Kotlin companion functions are not Java static members unless exposed or generated that way. The exact language mechanism is less important than the construction contract.

The GoF **Factory Method** is narrower: a creator defines an operation that uses a product, and a subclass overrides the method that creates that product. The choice is an extension point inside an algorithm. The GoF **Abstract Factory** is different again: a client receives a factory interface with several creation operations, and one selected implementation creates products that belong together. These names describe design intent and participant relationships; they do not mean every helper named `Factory` is that pattern.

| Name | Minimum useful description | Typical form |
|---|---|---|
| Factory function | A named construction operation with a deliberate contract | `Email.parse(raw)` or `makeClient(config)` |
| Simple factory | Informal name for a function/object that selects a concrete type | `parserFor(format)` |
| GoF Factory Method | A creator’s overridable method supplies a product used by the creator’s workflow | `ExportJob.export()` calls `createExporter()` |
| GoF Abstract Factory | One interface creates multiple compatible product types | `ThemeFactory.button()` and `ThemeFactory.field()` |
| Dependency-injection provider | A composition mechanism supplies dependencies or lifecycle-scoped instances | Container/module binding or constructor parameter |

A factory function can be perfectly useful without being a GoF pattern. Conversely, a method called `create()` is not Factory Method merely because it constructs an object. Look at the caller, the variation point, and the role that owns the decision.

## Begin with the concrete pressure

Suppose several call sites parse the same identifier. If every call repeats trimming and validation, a named constructor-like function can centralize the invariant. No inheritance hierarchy is needed:

```kotlin
@JvmInline
value class UserId private constructor(val value: String) {
    companion object {
        fun parse(raw: String): UserId? {
            val normalized = raw.trim()
            return normalized.takeIf { it.isNotEmpty() }?.let(::UserId)
        }
    }
}
```

Here `UserId.parse` is a factory function. It names a parsing operation, normalizes input once, and represents invalid input as absence. The intentionally small example checks only that the normalized value is nonempty; it does not claim to validate a real identity format. A domain with a stronger grammar should encode and test that grammar. Returning `null` is one possible failure contract; a sealed result type, `Result`, or an exception may better communicate the caller’s needs. The important decision is not “factory or no factory,” but who validates and how callers observe failure.

A top-level `fun userId(raw: String)` or companion function would have the same basic role. Kotlin `object` and companion declarations provide language mechanisms for singleton objects and class-associated members, while ordinary functions provide named operations. None automatically creates the GoF Factory Method structure. Likewise `listOf(...)` and `mapOf(...)` are familiar standard-library construction functions; they do not imply that application code should wrap every constructor in a separate factory class.

## GoF Factory Method: a creator-owned workflow

The classic pattern matters when a reusable workflow should stay in a creator while subclasses choose the product used by that workflow. The creator is not only a container for a constructor call: it owns an operation that calls the extension point and then works with the product through its contract.

```mermaid
flowchart LR
    Workflow[Creator workflow] --> Hook[Factory Method]
    Hook --> Contract[Product contract]
    ConcreteA[Concrete creator A] -. overrides .-> Hook
    ConcreteB[Concrete creator B] -. overrides .-> Hook
    ProductA[Product A] -. implements .-> Contract
    ProductB[Product B] -. implements .-> Contract
    Workflow -. uses .-> Contract
```

`ExportJob.export` defines the stable workflow. A specialized job chooses a renderer, and the workflow depends on `Exporter`, not on a concrete renderer. A client can use the same operation for JSON or plain text. The example compiles in `FactoryExamples.kt`:

```kotlin
interface Exporter {
    fun render(document: String): String
}

class JsonExporter : Exporter {
    override fun render(document: String) = "{\"document\":\"$document\"}"
}

class TextExporter : Exporter {
    override fun render(document: String) = document
}

abstract class ExportJob {
    protected abstract fun createExporter(): Exporter

    fun export(document: String): String = createExporter().render(document)
}

class JsonExportJob : ExportJob() {
    override fun createExporter(): Exporter = JsonExporter()
}

class TextExportJob : ExportJob() {
    override fun createExporter(): Exporter = TextExporter()
}
```

This is a direct illustration of the pattern’s inheritance-based extension point. It does not show schema-safe JSON encoding: the JSON renderer is intentionally illustrative and does not escape arbitrary document content. A real serializer should use a maintained serialization library and its documented contract.

Do not reach for inheritance just to preserve the pattern name. If the caller already knows which renderer to use, constructor injection or a function parameter may express the dependency more directly. If creation only transforms one input, a companion or top-level factory function may be enough. Factory Method earns its structure when the creator’s workflow is reusable while the product selection is intentionally specialized.

## Abstract Factory: keep a product family coherent

Now suppose a screen needs more than one related component, and all components must follow one theme. Selecting a button and field independently creates a family-mixing risk. Abstract Factory gives the client one family-specific creation boundary:

```mermaid
flowchart LR
    Client[Login screen] --> Factory[ThemeFactory]
    Factory --> Button[Button]
    Factory --> Field[Text field]
    Light[Light theme factory] -. creates .-> Button
    Light -. creates .-> Field
    Dark[Dark theme factory] -. creates .-> Button
    Dark -. creates .-> Field
    Factory -. selected implementation .-> Light
    Factory -. or .-> Dark
```

The abstractions are the product interfaces and the family factory. Concrete factories return compatible implementations. This can be useful for themes, platform bindings, storage backends, or other families that vary together. It does not by itself guarantee that a concrete family is visually correct, accessible, secure, or safe to mix; those are product and application contracts that still require validation.

```kotlin
interface Button {
    val theme: String
    fun label(): String
}

interface TextField {
    val theme: String
    fun placeholder(): String
}

interface ThemeFactory {
    fun button(text: String): Button
    fun textField(hint: String): TextField
}

private data class LightButton(private val text: String) : Button {
    override val theme = "light"
    override fun label() = text
}

private data class LightTextField(private val hint: String) : TextField {
    override val theme = "light"
    override fun placeholder() = hint
}

object LightThemeFactory : ThemeFactory {
    override fun button(text: String): Button = LightButton(text)
    override fun textField(hint: String): TextField = LightTextField(hint)
}

private data class DarkButton(private val text: String) : Button {
    override val theme = "dark"
    override fun label() = text
}

private data class DarkTextField(private val hint: String) : TextField {
    override val theme = "dark"
    override fun placeholder() = hint
}

object DarkThemeFactory : ThemeFactory {
    override fun button(text: String): Button = DarkButton(text)
    override fun textField(hint: String): TextField = DarkTextField(hint)
}

class LoginForm(private val components: ThemeFactory) {
    fun description(): String {
        val email = components.textField("Email")
        val submit = components.button("Sign in")
        check(email.theme == submit.theme) // a small family-contract check
        return "${email.theme}: ${email.placeholder()} / ${submit.label()}"
    }
}
```

The `ThemeFactory` interface groups two creation operations because the products share a family decision. `LoginForm` does not select concrete classes. A composition root can select `LightThemeFactory` or `DarkThemeFactory` once and pass it in. The test checks a deliberately explicit `theme` property; a production system would more likely validate behavior and visual output through platform-level tests rather than expose theme strings on every component.

Adding a new **family** can be straightforward: implement both operations in a new factory. Adding a new **product kind** changes the factory contract and every family implementation. That asymmetry is part of the trade-off. If the product set changes often but families do not, another representation may be easier to evolve.

## A registry is a separate, runtime selection technique

When a format or key is selected from configuration, a registry maps known keys to creators. The registry can make a dynamic extension point explicit, but it introduces key normalization, unknown-key behavior, registration ownership, lifecycle, and potentially concurrency concerns. This small immutable registry avoids global mutable registration:

```kotlin
fun interface Parser {
    fun parse(input: String): String
}

class ParserRegistry(constructors: Map<String, () -> Parser>) {
    private val constructors: Map<String, () -> Parser>

    init {
        val normalized = linkedMapOf<String, () -> Parser>()
        for ((name, constructor) in constructors) {
            require(name.isNotBlank()) { "Format name must not be blank" }
            require(normalized.put(name.lowercase(), constructor) == null) {
                "Duplicate format after case normalization: $name"
            }
        }
        this.constructors = normalized.toMap()
    }

    fun create(format: String): Parser =
        requireNotNull(constructors[format.lowercase()]) {
            "Unsupported format: $format"
        }.invoke()

    companion object {
        fun defaults() = ParserRegistry(
            mapOf(
                "json" to { Parser { input -> "json:$input" } },
                "csv" to { Parser { input -> "csv:$input" } }
            )
        )
    }
}
```

A registry is not inherently a GoF pattern, plugin system, or dependency-injection container. It is a particular way to locate a creator by a key. The map is copied during construction, so later mutation of the caller’s input map does not alter its entries. The example does not promise thread safety for arbitrary creator closures: a registered closure may capture mutable state. A production extension point should decide who can register providers, when configuration freezes, how duplicate keys are handled, and whether factories create a fresh object or return a shared one.

The JDK `ServiceLoader` is a platform mechanism for locating service providers. It can support provider-based extension, but discovery is only one part of a plugin boundary: the application still owns provider compatibility, configuration, trust, error reporting, and lifecycle. Do not call every registry or service locator “Abstract Factory”; classification follows the intent and product-family contract, not the data structure used to find a provider.

## Kotlin choices: use syntax to clarify the contract

Kotlin gives several convenient ways to write factory functions. Choose the one that makes the operation easy to understand at the call site.

| Form | Useful when | A reason to avoid it |
|---|---|---|
| Constructor | The value can be created directly and inputs already express the invariant | Constructor arguments conceal a parsing or selection operation |
| Top-level function | Construction is not naturally owned by one class | A very generic name makes domain meaning hard to find |
| Companion function | The operation creates or parses the associated type | A class boundary adds no ownership or discoverability |
| `operator fun invoke()` | Calling a configured callable object as a function is already clear | It makes different modes or failures look like ordinary construction |
| Sealed input + `when` | The alternatives are finite and belong in one exhaustive decision | Every new option must intentionally touch this central branch |
| Immutable registry | Keys or provider sets are configured at runtime | Registration, scope, unknown keys, or shared state are unclear |
| DI provider/binding | Dependencies and lifetime belong to the application composition root | The container hides dependencies or creates no useful scope boundary |

A named operation such as `UserId.parse(raw)` tells the reader what happens. `UserId(raw)` says less, but may be appropriate if the constructor itself enforces the complete invariant. `Color(...)` through a companion `invoke` can look exactly like a constructor while hiding parsing, caching, or nullable failure. That is not forbidden Kotlin; it is a readability trade-off. Use the operator only when its call syntax makes the semantics clearer than a named function.

Sealed classes and interfaces can model a **closed** set of alternatives; `when` can then be exhaustive in the scope Kotlin documents for the sealed hierarchy. A factory that selects among those alternatives can keep a decision close to the type. This differs from a runtime registry, where providers may be configured independently. Pick the representation that matches whether the set should be closed at compile time or open to configuration.

Reified type parameters and extension functions are Kotlin features, not factory patterns. They can be ingredients in a construction API, but the design still needs a contract. A type-safe function that uses `reified T` may simply be a convenience wrapper around a class token or serializer; it does not become safer for free. See the official Kotlin references below for the exact language mechanisms.

## Choosing a form

This is a reasoning aid, not a rigid precedence rule. For instance, a constructor can accept an interface implementation selected in a composition root, and a factory function can return an interface family. The useful question is whether a distinct creation decision exists and who should own it.

| Situation | Likely starting point | Check before adding more structure |
|---|---|---|
| One value is created from already-valid arguments | Constructor | Does the constructor enforce the invariant? |
| Input needs parsing, normalization, or a named mode | Factory function | What does invalid input return or throw? |
| One reusable workflow varies by product through subclassing | Factory Method | Is inheritance a real extension point, or would injection be clearer? |
| Several related products must be selected as one configuration | Abstract Factory | Do products actually vary together? How often does a new product kind appear? |
| Runtime configuration selects one registered provider | Registry or provider map | Who owns registration, duplicate keys, provider lifecycle, and unknown keys? |
| Framework/container assembles dependencies and scopes | DI module/provider | Can a reader still see the application's dependencies and lifetime? |

## What factories do not guarantee

Factories can support separation of concerns or dependency inversion when clients depend on stable contracts. They do not automatically satisfy the Open/Closed Principle. A central `when` may still need editing for each new product. A registry can move the modification to configuration or provider registration, but the application still needs to compose and validate the new provider. Likewise, a Factory Method can isolate one variation while its creator remains tightly coupled elsewhere.

A factory does not automatically make code testable. Testability improves when callers depend on an interface or a creation seam that tests can control. A factory that reaches into global state, reads environment variables invisibly, or creates network connections during construction may make behavior harder to isolate. A factory does not automatically make objects singletons, thread-safe, immutable, cheap, or cached. Those are separate lifecycle and product contracts.

Do not assume a factory is always preferable because it can return a subtype, cache a value, or return `null`. Those are capabilities, not universal benefits. Caching adds eviction, ownership, and concurrency questions. A nullable result can collapse different errors into “not found.” A private constructor can prevent callers from bypassing validation, but can also make test fixtures or alternate implementations harder to provide. State the constraint and test the edge case that matters.

## Common counterexamples

**A one-line wrapper that adds no contract:** `class UserFactory { fun create(name: String) = User(name) }` merely renames the constructor if it does not validate, normalize, select, scope, or isolate anything.

If this class does not validate, normalize, select, scope, or isolate anything, `User(name, email)` is simpler. Do not add it solely to make the architecture diagram look uniform.

**A factory that centralizes every branch forever:** a large `when` over string names may become a bottleneck rather than an extension point. Replace an untyped string with a closed type if the options are compile-time known; use an explicitly owned registry if providers really are configured at runtime. A registry does not make a closed set open-ended just because it uses a map.

**An Abstract Factory for unrelated products:** bundling a logger, a payment gateway, and a date formatter because all are created during startup does not establish a product family. Shared construction time is not shared variation. Group products only when one configuration or invariant should keep them compatible.

**A factory that returns one concrete type but pretends to abstract it:** if clients immediately cast the result to `ConcreteEmailSender`, the interface may not represent the operations callers actually need. Either expose the true contract or make the concrete type explicit.

**A builder hidden behind a factory name:** when callers accumulate optional choices and validation occurs only at the end, [[builder-pattern]] may better name the staged construction problem. A factory may compose or invoke a builder internally; the pattern names need not be exclusive labels for an entire code path.

## Executable example and checks

The companion source compiles four construction choices together: a named factory function, a GoF Factory Method workflow, an Abstract Factory family, and an immutable runtime registry. Its checks cover valid and invalid parsing, subclass selection, both family implementations, unknown provider names, and a counterexample that keeps a simple constructor direct. Run it from the vault’s local Kotlin setup; no Android, Retrofit, Room, Ktor server, database, network service, or benchmark is involved.

## Review questions

1. What concrete choice, invariant, or family-compatibility rule does this factory own?
2. Is this a factory function, informal selector, GoF Factory Method, Abstract Factory, registry, or DI provider? What evidence in the code supports the label?
3. Would a direct constructor or injected interface communicate the dependency more clearly?
4. Is the alternative set closed at compile time or open to configuration? Who updates each option?
5. What should callers observe for invalid input, unknown keys, provider failure, or missing dependencies?
6. Which products must vary together? What prevents accidentally mixing two incompatible families?
7. Who owns the returned object’s lifecycle, configuration, cache, and mutable state?
8. What is the smallest counterexample that would show the abstraction is unnecessary or incomplete?

## Key ideas

- “Factory” covers several construction techniques; name the actual form and intent.
- A Kotlin top-level or companion function can be a useful factory without being GoF Factory Method.
- GoF Factory Method is an overridable creator hook used by a creator workflow. Abstract Factory provides multiple creation operations for one coherent product family.
- A registry handles key-based provider lookup; it does not by itself guarantee compatibility, safe plugins, lifecycle, or openness.
- Factories do not guarantee OCP, testability, caching, immutability, thread safety, lower coupling, or better performance.
- Prefer the direct form when it already states the invariant and no meaningful creation decision is hidden.

## Framework-specific continuations

The Kotlin examples above isolate language and pattern contracts. For application composition and lifecycle in an Android project, continue with [[android-dependency-injection]]. For how object creation sits inside broader platform boundaries, see [[android-clean-architecture]] and the Kotlin object model in [[kotlin-oop]]. Those notes cover platform choices that this dependency-free example intentionally does not simulate.

## References and further reading

### Primary language and platform references

- Kotlin documentation: [classes and constructors](https://kotlinlang.org/docs/classes.html), [object declarations and companion objects](https://kotlinlang.org/docs/object-declarations.html), [functions](https://kotlinlang.org/docs/functions.html), [sealed classes and interfaces](https://kotlinlang.org/docs/sealed-classes.html), [operator overloading](https://kotlinlang.org/docs/operator-overloading.html), and [collections](https://kotlinlang.org/docs/collections-overview.html). These pages support scoped language behavior, not claims that a particular pattern is best.
- Java SE 26: [`ServiceLoader`](https://docs.oracle.com/en/java/javase/26/docs/api/java.base/java/util/ServiceLoader.html), for the JDK provider-discovery API. Discovery does not decide application trust or lifecycle.

### Classic catalog and related reading

- Gamma, Helm, Johnson, and Vlissides, *Design Patterns: Elements of Reusable Object-Oriented Software* (1994), for the original GoF catalog and pattern descriptions. The full text was not retrieved for this review; no passage is quoted.
- Bloch, *Effective Java*, 3rd ed. (2018), Item 1, and Moskala, *Effective Kotlin* (2021), Item 30, are further reading about named factory functions; their text was not retrieved and no recommendation is attributed to them here.
- [[design-patterns-overview]] compares pattern intents and links to the detailed notes in this package.

*Technical and editorial review: 2026-11-06.*
