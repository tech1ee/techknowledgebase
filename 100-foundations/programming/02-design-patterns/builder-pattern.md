---
title: "Builder: Assemble a Valid Object in Steps"
aliases:
  - "Builder: пошаговое создание сложных объектов"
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
  - "[[factory-pattern]]"
  - "[[kotlin-advanced-features]]"
  - "[[dry-kiss-yagni]]"
  - "[[adapter-pattern]]"
  - "[[oop-fundamentals]]"
---

# Builder: Assemble a Valid Object in Steps

Object creation is easy when every value is known at one call site and can be checked together. It becomes harder when a caller must select among optional pieces, append repeated values, follow a meaningful sequence, or describe a nested structure. A **Builder** gives that construction process a clear place to accumulate choices and produce a finished value.

The pattern is a design option, not a parameter-count rule. In Kotlin, named arguments and default values often make a constructor clear enough. A builder earns its extra type and state when it makes a real construction constraint easier to express: for example, several headers may be added, mutually dependent options must be validated together, or a nested document is easier to describe as a DSL. A builder can also be a useful Java-facing API. The choice depends on the contract and its callers, not on a claim that one language feature replaces a fixed percentage of patterns.

## Prerequisites and the original shape

It helps to understand [[oop-fundamentals]] and [[factory-pattern]]. A factory answers a question such as “which implementation should I create?” A builder focuses on “which parts and choices make up this product, and when is it valid?” The patterns can be combined, but neither name dictates a particular number of classes.

In the classic GoF description, a **Director** specifies the order of construction steps, a **Builder** describes those steps, a **Concrete Builder** accumulates a representation, and the **Product** is the result. Many practical fluent builders omit a separate Director: the caller performs the steps directly. Do not confuse the historical diagram with a mandatory implementation template.

```mermaid
flowchart LR
    C[Caller or Director] -->|selects construction steps| B[Builder contract]
    CB[Concrete builder] -. implements .-> B
    CB -->|accumulates and validates| S[Private construction state]
    CB -->|builds a representation| P[Product]
```

The useful boundary is between **incomplete construction state** and a **finished product**. The builder may be mutable; the product need not be. `build()` is a natural validation point when no valid product should escape until related values have been checked together. Some builders intentionally produce intermediate or mutable products instead, so state the actual guarantee rather than inferring it from the method name.

```mermaid
flowchart LR
    Caller[Caller] -->|adds choices| Builder[Builder state]
    Builder -->|build: validate and copy| Product[Finished product<br/>independent snapshot]
    Builder -. later changes stay here .-> Builder
```

## Start with the simplest construction that preserves the contract

For a fixed set of inputs, a constructor with descriptive parameter names is usually the least surprising choice. Kotlin named arguments make call sites readable, and default arguments handle genuinely optional values:

```kotlin
import java.net.URI
import java.util.ArrayList
import java.util.Collections

data class ServiceConfig(
    val baseUri: URI,
    val timeoutMillis: Long = 5_000,
    val maxAttempts: Int = 3
) {
    init {
        require(baseUri.scheme == "https" && baseUri.host != null)
        require(timeoutMillis in 1..60_000)
        require(maxAttempts in 1..10)
    }
}

fun configExample(): ServiceConfig = ServiceConfig(
    baseUri = URI.create("https://api.example.test"),
    timeoutMillis = 2_000
)
```

Required information remains required; defaults do not make an invalid configuration valid. Validation lives beside the value whose invariant it protects. The constructor is a good fit when the caller knows all choices at once, there is no meaningful sequence, and a single function call keeps the valid state visible.

A long positional call is harder to review, especially when neighboring parameters share a type or one value is `null`. Named arguments address that reading problem. Adding a required parameter can still affect callers, and default values do not guarantee binary compatibility for published JVM APIs. Check source and binary compatibility needs separately before changing a public signature.

`data class.copy()` is another useful tool when the desired operation is “make a value like this one, with these fields changed.” It is not a general construction protocol. Kotlin's generated `copy()` is shallow: reference-valued properties are passed to the new object as they are.

```kotlin
data class Team(val name: String, val members: List<String>)

fun copyExample(): Pair<Team, Team> {
    val input = mutableListOf("Ada")
    val original = Team("Core", input)
    val renamed = original.copy(name = "Platform")
    input += "Grace"
    check(renamed.members == listOf("Ada", "Grace"))

    val snapshot = Team("Snapshot", input.toList())
    input += "Lin"
    check(snapshot.members == listOf("Ada", "Grace"))
    return renamed to snapshot
}
```

`List` exposes read-only operations through this Kotlin reference; it does not promise that no other reference can mutate the underlying list. `toList()` makes a shallow snapshot of this list, which is sufficient here because its elements are immutable strings. If the elements themselves are mutable, copying the outer list does not copy them. Choose a copying or ownership policy that matches the object’s data, rather than calling every `val` or `data class` deeply immutable. See [[dry-kiss-yagni]] for the broader question of whether another abstraction is worth maintaining.

`apply {}` is useful for configuring a mutable object with several setters. It is a scope function, not a separate Builder object and not a validation boundary:

```kotlin
data class Attachment(val fileName: String)

class EmailDraft {
    var from: String = ""
    var to: String = ""
    var subject: String = ""
    val attachments = mutableListOf<Attachment>()

    fun attach(item: Attachment) {
        attachments += item
    }
}

fun scopeFunctionExample(): EmailDraft = EmailDraft().apply {
    from = "noreply@example.test"
    to = "reader@example.test"
    subject = "Receipt"
    attach(Attachment("receipt.pdf"))
}
```

The object exists before the block finishes, and callers can still mutate it afterwards. That can be entirely appropriate for an internal draft. If the finished value must satisfy invariants or must not share mutable construction state, use a constructor or builder that owns those guarantees.

## A fluent builder for accumulated choices

A builder becomes more useful when one operation can be repeated, choices need joint validation, or a caller should not receive the mutable accumulator. This small request example supports repeated headers, checks the URL at `build()`, and copies the header list into the finished product:

```kotlin
data class RequestHeader(val name: String, val value: String)

class HttpRequest private constructor(
    val uri: URI,
    headers: List<RequestHeader>
) {
    val headers: List<RequestHeader> =
        Collections.unmodifiableList(ArrayList(headers))

    class Builder(private val uri: URI) {
        private val headers = mutableListOf<RequestHeader>()

        fun addHeader(name: String, value: String) = apply {
            require(name.isNotBlank())
            headers += RequestHeader(name, value)
        }

        fun build(): HttpRequest {
            require(uri.scheme == "https" && uri.host != null)
            return HttpRequest(uri, headers)
        }
    }
}

fun requestBuilderExample(): HttpRequest {
    val builder = HttpRequest.Builder(URI.create("https://api.example.test/users"))
        .addHeader("Accept", "application/json")
        .addHeader("X-Trace", "one")
    val request = builder.build()
    builder.addHeader("X-Trace", "two")
    check(request.headers.size == 2)
    return request
}
```

The copy makes later builder changes invisible to the already built request, and the unmodifiable wrapper prevents mutation through the returned Java collection API. Other builders may intentionally share references; inspect or test the ownership contract instead of assuming every `build()` creates a deep immutable value. The list elements contain immutable strings. This is a deliberately small ownership guarantee, not a claim about the lifecycle of a real HTTP client, request body, or network call. Production APIs must also define how duplicate headers, sensitive values, and request bodies behave.

The same idea helps when a builder gathers a query from controlled choices. SQL values must remain bound parameters; never concatenate untrusted text into a SQL fragment. Identifiers such as column names generally cannot be bound as values, so select them from an allowlist rather than interpolating caller-provided strings:

```kotlin
enum class UserField(val sql: String) {
    ID("id"), EMAIL("email"), STATUS("status")
}

data class PreparedQuery(val sql: String, val parameters: List<Any?>)

class UserQueryBuilder {
    private var fields: List<UserField>? = null
    private var hasUsersTable = false
    private var status: String? = null
    private var rowLimit: Int? = null

    fun select(vararg columns: UserField) = apply {
        require(columns.isNotEmpty())
        fields = columns.toList()
    }

    fun fromUsers() = apply { hasUsersTable = true }
    fun withStatus(value: String) = apply { status = value }
    fun limit(value: Int) = apply {
        require(value in 1..1_000)
        rowLimit = value
    }

    fun build(): PreparedQuery {
        check(hasUsersTable) { "Choose a source table" }
        val projection = fields ?: error("Choose at least one column")
        val parameters = mutableListOf<Any?>()
        val sql = buildString {
            append("SELECT ")
            append(projection.joinToString(", ") { it.sql })
            append(" FROM users")
            status?.let {
                append(" WHERE status = ?")
                parameters += it
            }
            rowLimit?.let { append(" LIMIT ").append(it) }
        }
        return PreparedQuery(sql, Collections.unmodifiableList(ArrayList(parameters)))
    }
}

fun queryBuilderExample(): PreparedQuery {
    val query = UserQueryBuilder()
        .select(UserField.ID, UserField.EMAIL)
        .fromUsers()
        .withStatus("' OR 1=1 --")
        .limit(20)
        .build()
    check(query.sql == "SELECT id, email FROM users WHERE status = ? LIMIT 20")
    check(query.parameters == listOf("' OR 1=1 --"))
    return query
}
```

The deliberately hostile-looking status is still data in the parameter list; it does not alter the SQL string. The column set and table name come from code-controlled choices, and the integer limit is range-checked before it is rendered. A production query layer must also account for the target database’s dialect, schema, permission model, null semantics, and execution API. A builder is not a substitute for parameter binding or an authorization check.

`build()` here verifies the required table and selected projection at runtime. When a required step must be impossible to skip at compile time, staged builder interfaces can encode states such as `NeedsTable → NeedsFilter → Ready`. That improves call-site guarantees but adds types and can make optional paths awkward. Use it when the sequence is part of the public contract, not as a reflex.

```mermaid
flowchart TB
    Needs[Need required construction steps?] -->|No: all values now| Constructor[Named constructor or factory]
    Needs -->|Yes: accumulate repeated or conditional values| Fluent[Fluent builder with build validation]
    Needs -->|Describe a nested tree| DSL[Receiver DSL with explicit scope]
    Fluent -->|Order must be compile-time enforced| Staged[Staged builder interfaces]
```

## Builder-style standard-library functions

Kotlin's `buildString`, `buildList`, and `buildMap` accept a receiver action in which callers append or insert values. They are convenient for conditional or repeated accumulation; each returns the corresponding value after the action finishes.

```kotlin
fun stdlibBuilderExample(
    isProduction: Boolean,
    title: String,
    includePremium: Boolean,
    premiumItems: List<String>
): Triple<Map<String, String>, String, List<String>> {
    val settings = buildMap<String, String> {
        put("host", "localhost")
        if (isProduction) put("tls", "required")
    }

    val summary = buildString {
        append("Environment: ")
        append(if (isProduction) "production" else "development")
        append("; page title: ")
        append(title)
    }

    val items = buildList {
        add("base")
        if (includePremium) addAll(premiumItems)
    }
    return Triple(settings, summary, items)
}
```

These APIs are builder-style construction functions, but using one does not mean an application has implemented the GoF Builder object with a Director and Concrete Builder. The standard-library API also limits the lifetime of its mutable receiver to the builder action. Do not retain and mutate that receiver after construction; the documented behavior does not promise a supported lifetime outside the action.

## Nested DSLs are a related construction style

A type-safe DSL can make a nested object graph read like a small language. Receiver function types let functions inside a block operate on an explicit receiver, while `@DslMarker` helps prevent accidental implicit calls to an outer receiver that uses the same marker. A DSL still needs ordinary validation and safe output handling.

```kotlin
sealed interface PageNode {
    data class Heading(val text: String) : PageNode
    data class Paragraph(val text: String) : PageNode
}

data class Page(val title: String, val body: List<PageNode>)

@DslMarker
annotation class PageDsl

@PageDsl
class PageBuilder {
    private var titleValue: String? = null
    private val nodes = mutableListOf<PageNode>()

    fun title(value: String) {
        require(value.isNotBlank())
        titleValue = value
    }

    fun body(block: BodyBuilder.() -> Unit) {
        nodes += BodyBuilder().apply(block).finish()
    }

    fun build(): Page {
        val title = titleValue ?: error("A page title is required")
        return Page(title, Collections.unmodifiableList(ArrayList(nodes)))
    }
}

@PageDsl
class BodyBuilder {
    private val nodes = mutableListOf<PageNode>()

    fun heading(text: String) {
        require(text.isNotBlank())
        nodes += PageNode.Heading(text)
    }

    fun paragraph(text: String) {
        nodes += PageNode.Paragraph(text)
    }

    fun finish(): List<PageNode> = Collections.unmodifiableList(ArrayList(nodes))
}

fun page(block: PageBuilder.() -> Unit): Page =
    PageBuilder().apply(block).build()

fun pageExample(): Page = page {
    title("Request help")
    body {
        heading("Create a request")
        paragraph("Choose a category and describe the issue.")
        // title("Wrong receiver") is rejected as an implicit outer DSL call.
    }
}
```

The model above stores text; it does not render or sanitize HTML. If a renderer later inserts user-controlled text into markup, escaping belongs at that output boundary. Likewise, `@DslMarker` controls a class of implicit receiver resolution; it does not validate the page, sanitize values, or make the model immutable by magic. Kotlin's official type-safe-builder guide shows how receiver lambdas and DSL markers can be used in nested DSLs.

This style appears in configuration and UI APIs, but similar-looking syntax does not make all of them the same GoF pattern. Ktor's routing block describes nested routes and handlers. Gradle's Kotlin DSL configures a build model. AndroidX `NotificationCompat.Builder` is a builder-shaped library API. Jetpack Compose is a declarative UI toolkit whose composable functions describe UI; it should not be taught as though every `Card { ... }` call constructs a GoF Builder product. Name the API and explain its contract rather than inferring intent from curly braces.

```mermaid
flowchart LR
    Outer[Page receiver] -->|body block creates nested builder| Inner[Body receiver]
    Inner -->|same DSL marker| Scope[Implicit outer calls restricted]
    Outer -. explicit receiver label may name outer scope .-> Inner
```

## Choosing among constructor, factory, builder, and DSL

| Situation | A fitting starting point | What to verify |
|---|---|---|
| All values are known at one call site; defaults are truly optional. | Constructor with named/default arguments. | Does construction validate all required invariants? |
| The caller asks for a particular representation by name or input format. | Factory function or factory object. | Is the main decision which implementation/value to create? |
| Several choices accumulate, repeated operations are natural, or joint validation belongs at the end. | Fluent Builder. | Is the mutable state private and the finished product well defined? |
| The input is a nested tree with a small domain vocabulary. | Receiver-based type-safe DSL. | Are receiver scope, invalid states, and output escaping explicit? |
| Required steps must be enforced before a value can be obtained. | Staged builder or another type-state API. | Does the compile-time constraint justify extra public types? |
| A library already exposes a builder. | Use its documented API. | What does `build()` guarantee about copying, reuse, and thread safety? |

A fluent method chain is not automatically safer or clearer than named arguments. Likewise, a two-field object can deserve a builder if its API must enforce a real protocol, while a large configuration can remain a simple data class when all choices are independent and validated together. Avoid hard parameter-count cutoffs.

## Boundaries and common mistakes

A Kotlin constructor's default values are not automatically exposed as Java overloads. Java normally sees a callable constructor with all parameters; `@JvmOverloads` can generate overloads for trailing optional parameters. Use and inspect the generated Java-facing signatures, and consider API compatibility before publishing them. Named arguments themselves are a Kotlin call-site feature, so a Java API may still choose a builder even when Kotlin callers also use it.

```kotlin
data class ClientConfig @JvmOverloads constructor(
    val endpoint: String = "https://api.example.test",
    val timeoutSeconds: Int = 5,
    val retries: Int = 2
)
```

The generated overloads can then be called from Java without manually declaring each constructor: 

```java
public final class BuilderJavaInterop {
    private BuilderJavaInterop() {}

    public static void main(String[] args) {
        ClientConfig defaults = new ClientConfig();
        ClientConfig endpointOnly = new ClientConfig("https://staging.example.test");
        ClientConfig configured = new ClientConfig("https://prod.example.test", 8, 4);
        if (!defaults.getEndpoint().equals("https://api.example.test")) throw new AssertionError();
        if (endpointOnly.getTimeoutSeconds() != 5) throw new AssertionError();
        if (configured.getRetries() != 4) throw new AssertionError();
        System.out.println("Builder Java interop checks: 3");
    }
}
```

Do not assume `data class.copy()` deeply clones nested state. The earlier `Team` example intentionally shows a shared mutable list; copying it with `members.toList()` produces a shallow snapshot for strings. For nested mutable objects, define ownership or deep-copy semantics explicitly.

Do not label subclassing every builder an anti-pattern. Fluent inheritance can fail when a base method returns the base builder type, breaking a subclass's chain. Self-referential generic types or covariant overrides can address that, but add complexity. Prefer composition or a DSL when they make the API easier to understand; preserve inheritance when its contract is clear and tested.

Builders with mutable internal state are usually not safe for concurrent mutation unless designed for it. Keep each builder local to one construction flow, or synchronize and document shared use. This is separate from whether the built product is thread-safe. A builder can also be reused; then document whether each `build()` returns an independent snapshot and how later builder mutations behave.

Finally, a builder that merely copies every constructor parameter into setters can be unnecessary ceremony. Use it when its accumulation, staged choices, validation boundary, or Java-facing API solves a concrete problem. YAGNI is a reason to defer an unneeded abstraction, not a reason to skip a known validation or ownership requirement.

## Worked review questions

1. A configuration has a required endpoint, an optional timeout, and two independent feature flags. Which construction form keeps its valid state clearest? What would change your answer?
2. A request allows any number of headers and validates an absolute HTTPS URL before use. Which responsibilities belong in `addHeader`, and which belong in `build()`?
3. A builder assembles `SELECT` and `WHERE` clauses. Which inputs can be represented by an enum or fixed code, and which values must remain bound parameters?
4. Why does `copy()` not isolate a mutable list? What guarantees does `toList()` provide for `List<String>`, and what does it not promise for a list of mutable objects?
5. What does `@JvmOverloads` change for Java callers? Does it provide Kotlin named arguments to Java?
6. In a nested DSL, what does `@DslMarker` restrict? What validation, escaping, and ownership questions remain?
7. Which part of a step-builder API genuinely needs compile-time ordering? Could runtime validation at `build()` express the same contract more simply?
8. Is a routing or UI DSL necessarily a classic GoF Builder? Identify the values it describes and the API contract that consumes them.

## Key ideas

- Builder separates incomplete construction state from the resulting product; the Director in the classic pattern is optional in many practical APIs.
- Use constructors and defaults when callers know the choices at once. There is no universal parameter-count threshold.
- `copy()` is shallow. Kotlin's read-only collection interfaces are not a deep-immutability guarantee.
- A useful builder makes accumulation, sequencing, validation, ownership, or a public API clearer.
- Bind SQL values and allowlist identifiers; a builder does not neutralize injection by itself.
- A type-safe DSL is a related way to describe nested values. `@DslMarker` narrows implicit receiver access; it does not supply validation or output escaping.
- Java-facing APIs do not inherit Kotlin named-argument syntax; overload generation is explicit.

## Where to go next

| Goal | Continue with | Connection |
|---|---|---|
| Choose which product to create | [[factory-pattern]] | Contrasts product selection with assembling a configured value. |
| Compare pattern intents | [[design-patterns-overview]] | Places creational patterns beside structural and behavioral patterns. |
| Review scope functions and receiver lambdas | [[kotlin-advanced-features]] | Grounds Kotlin DSL syntax in language features. |
| Decide whether the abstraction is worth its cost | [[dry-kiss-yagni]] | Connects construction ceremony to change and maintenance needs. |
| Translate one API contract to another | [[adapter-pattern]] | A contrasting boundary pattern; it translates an existing provider's contract. |
| Review class and interface guarantees | [[oop-fundamentals]] | Grounds the product contract and builder API in types and behavior. |

## References and further reading

### Primary language and platform documentation

- Kotlin documentation: [default arguments and named arguments](https://kotlinlang.org/docs/functions.html#default-arguments), [data classes](https://kotlinlang.org/docs/data-classes.html), [receiver function types](https://kotlinlang.org/docs/lambdas.html#function-types-with-receiver), and [type-safe builders and `@DslMarker`](https://kotlinlang.org/docs/type-safe-builders.html).
- Kotlin/JVM interoperability: [generating overloads for default parameters](https://kotlinlang.org/docs/java-to-kotlin-interop.html#overloads-generation).
- Kotlin standard library API references for [`buildList`](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin.collections/build-list.html), [`buildMap`](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin.collections/build-map.html), and [`buildString`](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin.text/build-string.html).
- [Gradle Kotlin DSL primer](https://docs.gradle.org/current/userguide/kotlin_dsl.html), [Ktor routing](https://ktor.io/docs/server-routing.html), [AndroidX `NotificationCompat.Builder`](https://developer.android.com/reference/androidx/core/app/NotificationCompat.Builder), and [Thinking in Compose](https://developer.android.com/develop/ui/compose/mental-model). These document different APIs and are not interchangeable examples of GoF intent.
- For query construction, see OWASP's [SQL Injection Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html) and PostgreSQL's [PREPARE documentation](https://www.postgresql.org/docs/current/sql-prepare.html). The Kotlin example only assembles a parameterized query; it does not execute or authorize one.

### Books and historical context

- Gamma, Helm, Johnson, and Vlissides, *Design Patterns: Elements of Reusable Object-Oriented Software* (1994), Builder chapter. Bibliographic recommendation; the book text was not retrieved for this review.
- Joshua Bloch, *Effective Java*, 3rd edition (2018), Item 2, for the Java fluent-builder recommendation. Bibliographic recommendation; the book text was not retrieved for this review.

*Technical review: 2026-11-06.*
