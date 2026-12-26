---
title: "SOLID: Five Design Principles for Changeable Software"
aliases:
  - "SOLID: пять принципов объектно-ориентированного проектирования"
created: 2026-02-19
modified: 2026-11-05
type: deep-dive
tags:
  - topic/programming
  - topic/oop
  - topic/solid
  - topic/kotlin
related:
  - "[[oop-fundamentals]]"
  - "[[clean-code]]"
  - "[[dry-kiss-yagni]]"
  - "[[coupling-cohesion]]"
  - "[[kotlin-oop]]"
  - "[[kotlin-best-practices]]"
  - "[[design-patterns-overview]]"
---

# SOLID: Five Design Principles for Changeable Software

SOLID is a mnemonic for five object-oriented design principles: **Single Responsibility, Open/Closed, Liskov Substitution, Interface Segregation, and Dependency Inversion**. Robert C. Martin's 2000 paper discusses several of these principles in the context of managing dependencies; his later writing refines the Single Responsibility Principle. The principles have different authors and histories, and the mnemonic is a teaching aid rather than a formal theory or a checklist that certifies good architecture.

The useful question is not “Does every class obey all five rules?” Ask instead: **What kind of change is likely here, which parts of the program should know about it, and what contract should remain stable?** SOLID offers lenses for answering that question. It can help keep a volatile detail from spreading through a system, but extra interfaces and classes also create concepts that someone must understand and maintain.

The five principles do not say that every class should be tiny, that every dependency needs an interface, or that existing code must never change. They help explain the shape of a design and its likely change costs. Start with [[oop-fundamentals]] if class contracts, subtyping, or Kotlin's `sealed` and `final` features are unfamiliar.

## Prerequisites

| Topic | Why it helps | Review |
|---|---|---|
| Classes, interfaces, and subtyping | Several principles concern what an API promises to a caller. | [[oop-fundamentals]] |
| Kotlin classes and functions | The examples use constructors, interfaces, and sealed types. | [[kotlin-oop]] |
| Change coupling | Helps tell a real boundary from a new layer of indirection. | [[coupling-cohesion]] |

## A map of the five questions

| Principle | Ask | Design concern |
|---|---|---|
| **SRP** | Which source of change does this module serve? | Keep responsibilities that change for unrelated reasons from becoming entangled. |
| **OCP** | Where do we expect a new variation, and what stable seam should contain it? | Add a variation without scattering edits through stable code. |
| **LSP** | Can this implementation keep every promise of the contract it replaces? | Preserve behavior, not just method signatures. |
| **ISP** | Which operations does this caller actually need? | Avoid forcing a client to depend on an unrelated capability. |
| **DIP** | Does important policy depend directly on a volatile implementation detail? | Let policy and implementation meet through a deliberate contract. |

```mermaid
flowchart LR
    Change[Requirement changes] --> SRP[SRP: identify who owns the rule]
    SRP --> Port[Stable contract or module boundary]
    Port --> OCP[OCP: contain expected variation]
    Port --> ISP[ISP: expose only needed operations]
    Port --> DIP[DIP: policy points to abstraction]
    Implementation[Adapter or subtype] -->|must keep its promises| LSP[LSP: behavioral compatibility]
    Port --> Implementation
```

The arrows show one possible design conversation, not a required implementation order. A function, data type, module, process boundary, or configuration format may be a better seam than an interface. The right boundary is the smallest one that isolates a meaningful reason for change without hiding the behavior readers need to see.

## S — Single Responsibility Principle

The Single Responsibility Principle is often shortened to “one reason to change.” Martin's later explanation connects that reason to the people or groups whose requirements a module serves. [Read Martin's article on SRP](https://blog.cleancoder.com/uncle-bob/2014/05/08/SingleReponsibilityPrinciple.html).

This does **not** mean “one verb,” “one method,” or “one noun per class.” A type can have several operations and still serve one cohesive responsibility. Conversely, a class with one public method can coordinate persistence, pricing, notification, and formatting—several concerns that may change for different reasons.

Suppose an invoice workflow validates line items, calculates a total, stores the invoice, and formats a report. If tax rules change, a storage implementation changes, and a report layout changes for unrelated reasons, putting all three decisions in one class makes each change risky for the others. A clearer separation gives each policy a visible owner:

```kotlin
data class InvoiceLine(val description: String, val cents: Long)
data class Invoice(val id: String, val lines: List<InvoiceLine>)

class InvoiceTotal {
    fun cents(invoice: Invoice): Long =
        invoice.lines.fold(0L) { sum, line -> Math.addExact(sum, line.cents) }
}

class InvoiceText {
    fun render(invoice: Invoice, totalCents: Long): String = buildString {
        appendLine("Invoice ${invoice.id}")
        invoice.lines.forEach { appendLine("${it.description}: ${it.cents}") }
        append("Total: $totalCents")
    }
}
```

`Math.addExact` is a Java/JVM library call: it throws if a signed `Long` sum overflows. This snippet targets Kotlin/JVM; Kotlin Multiplatform code should use a platform-neutral checked-arithmetic policy instead of assuming `java.lang.Math` is available everywhere.

The example separates totaling from presentation; it intentionally omits tax, currency, validation, and persistence rules so the responsibility boundary stays visible. A real invoice model needs those domain contracts explicitly.

The split is useful only if those decisions really evolve separately. `InvoiceTotal` does not need to become an interface with several implementations until variation justifies that contract. `InvoiceText` might remain a small formatting function. The invoice data itself can stay a data class; SRP does not ban data types from owning validation or small domain operations.

### A poor split and a useful split

Imagine placing each calculation in its own class solely to reach a target class size. Navigation and wiring grow, but no independent reason for change has been isolated. That is not a win. A useful split makes an actual dependency visible: for example, changing how an invoice is persisted no longer requires editing the tax rule or report renderer.

Use SRP as a prompt to trace changes:

1. Name the business rule or policy this module owns.
2. Identify who asks for changes to that rule. There may be one stakeholder, a team, or an external standard.
3. Compare those change requests with the other rules in the same module.
4. Split only when the responsibilities have different owners, lifecycles, or reasons to change—and the boundary makes those changes easier to follow.

This reasoning links SRP to **cohesion**. Related operations and state belong together when they support the same promise; unrelated reasons to change are candidates for separate modules. See [[coupling-cohesion]] and [[dry-kiss-yagni]].

## O — Open/Closed Principle

The Open/Closed Principle concerns extension without forcing changes throughout code that should remain stable. Bertrand Meyer's original framing treats a module as extendable while remaining usable through a stable description. Martin's later object-oriented approach emphasizes abstractions and polymorphism as ways to add behavior. These are design choices for containing changes, not a literal requirement that source files never be edited. [Read Martin's discussion of OCP](https://blog.cleancoder.com/uncle-bob/2014/05/12/TheOpenClosedPrinciple.html) and his [2000 paper on design principles and patterns](https://objectmentor.com/resources/articles/Principles_and_Patterns.pdf).

An extension point is valuable when a variation is reasonably likely and the contract is clear. If two cases are fixed and easy to see, a `when` expression may be better than a plugin framework. In a closed set of domain states, adding a new case may intentionally require updating exhaustive consumers. That compile-time work is not a failure: the design is saying every consumer should reconsider the new state.

Here a checkout policy varies while the service uses the policy contract:

```kotlin
fun interface DiscountPolicy {
    fun discountCents(subtotalCents: Long): Long
}

class NoDiscount : DiscountPolicy {
    override fun discountCents(subtotalCents: Long) = 0L
}

class TenPercentDiscount : DiscountPolicy {
    override fun discountCents(subtotalCents: Long): Long {
        require(subtotalCents >= 0)
        return subtotalCents / 10
    }
}

class PriceCalculator(private val policy: DiscountPolicy) {
    fun finalCents(subtotalCents: Long): Long {
        require(subtotalCents >= 0)
        val discount = policy.discountCents(subtotalCents)
        require(discount in 0..subtotalCents)
        return subtotalCents - discount
    }
}
```

This demonstrates an extension seam; it does not prove that every possible discount has the same meaning or that the type checks every business invariant. Integer division truncates. Real money policies need explicit currency, bounds, rounding, tax and eligibility rules. The example stays small so the design relationship is visible.

Adding a new `DiscountPolicy` implementation does not require changing `PriceCalculator`, but the application still has to decide which policy to construct, configure it, and test the new behavior. “Closed for modification” is therefore a goal for selected stable modules, not a claim that the whole application changes without edits.

### Where Kotlin features fit—and where they do not

Kotlin classes are `final` by default. This makes inheritance an explicit choice; it does not implement OCP by itself. An interface, a function parameter, configuration data, or a sealed set may be a more suitable extension point. Extension functions add callable behavior without changing the receiver class, but Kotlin resolves them statically from the declared receiver type. They do not override a member method or add virtual dispatch. See [Kotlin's extension-function documentation](https://kotlinlang.org/docs/extensions.html).

A sealed type is useful when alternatives are intentionally closed. An exhaustive `when` makes clients revisit handling when a new case is added. That is the opposite trade-off from an open plugin contract: a closed set favors complete handling at compile time; an open set favors adding implementations without enumerating every case.

### When to use an extension point

Before adding one, ask:

- Is this variation already present, required by a committed need, or only imagined?
- Are the cases likely to grow independently?
- Can the contract describe the important behavior without flags for each caller?
- Will a new implementation be discovered, configured, tested, and observed?
- Would a small conditional be easier to maintain than an interface and registration path?

OCP is especially useful at boundaries where policies, formats, providers, or algorithms genuinely vary. It is not a reason to make every helper swappable.

## L — Liskov Substitution Principle

The Liskov Substitution Principle (LSP) concerns **behavioral subtyping**. If code accepts a base type, a valid subtype should preserve the promises that code relies on. Matching method names and types is necessary for many subtyping systems, but signatures alone do not prove compatible behavior. Martin's 2000 treatment illustrates the issue with geometric types and relates LSP to the Open/Closed Principle. Liskov and Wing's later paper gives a formal account of behavioral subtyping; its bibliographic details and retrieval limits are recorded in the review audit.

In contract terms, a subtype must not reject inputs the base type promised to accept, must preserve required invariants, and must provide at least the guarantees callers expect. This is often summarized as: do not strengthen preconditions or weaken postconditions. Real contracts may also include error behavior, ordering, side effects, timing, resource ownership, or consistency guarantees.

### A counterexample: a square and a mutable rectangle

The phrase “a square is a rectangle” is true in geometry. It does not guarantee that a mutable rectangle API is a safe behavioral base for a square. A rectangle contract may promise that width and height can be changed independently; a square must keep them equal.

```kotlin
open class MutableRectangle(width: Int, height: Int) {
    private var w = width
    private var h = height

    open fun setWidth(value: Int) { w = value }
    open fun setHeight(value: Int) { h = value }
    open fun area(): Int = w * h
}

class MutableSquare(side: Int) : MutableRectangle(side, side) {
    private var currentSide = side

    override fun setWidth(value: Int) { currentSide = value }
    override fun setHeight(value: Int) { currentSide = value }
    override fun area(): Int = currentSide * currentSide
}

fun resizeRectangle(rectangle: MutableRectangle) {
    rectangle.setWidth(10)
    rectangle.setHeight(5)
    check(rectangle.area() == 50)
}
```

`resizeRectangle(MutableRectangle(2, 3))` satisfies the contract. `resizeRectangle(MutableSquare(2))` fails its final assertion because the second operation changes the square's only side. The problem is not that squares are incorrectly described by geometry; it is that the mutable base contract promised independent dimensions.

One alternative is to expose immutable shapes through a common operation. Their measurements can then be substituted without promising independently mutable dimensions:

```kotlin
sealed interface Shape {
    fun area(): Double
}

data class RectangleShape(val width: Double, val height: Double) : Shape {
    override fun area() = width * height
}

data class SquareShape(val side: Double) : Shape {
    override fun area() = side * side
}

fun describe(shape: Shape): String = when (shape) {
    is RectangleShape -> "rectangle: ${shape.area()}"
    is SquareShape -> "square: ${shape.area()}"
}
```

`sealed` makes the alternative set visible to the compiler; it does **not** prove that every implementation preserves the semantic contract. The contract is simple here, and tests can check the area behavior. For more complex subtypes, write tests against the base contract and run the same contract tests for every implementation.

### How to check a subtype

Use examples and boundary cases that represent what callers may do through the base API:

1. Can the subtype accept every input the base contract accepts?
2. Does it preserve the base invariants after each operation and sequence of operations?
3. Does it deliver every result, side effect, and error guarantee callers expect?
4. Do callers need `is` checks or special instructions such as “do not call this method” to use it safely?

An `UnsupportedOperationException`, empty override, or type check can be a warning that the abstraction joins types that do not share the promised behavior. It is not an automatic proof: a contract may explicitly allow an operation to be unsupported, or a closed sum type may intentionally require callers to branch.

## I — Interface Segregation Principle

The Interface Segregation Principle asks designers to avoid making a client depend on operations that are irrelevant to that client. In Martin's design paper, ISP is connected to the way clients and components depend on interfaces. It is not a rule to make every interface one method long.

Suppose a print workflow needs printing, while a scanning workflow needs scanning. A single hardware interface that mixes printing, scanning, faxing, network setup, and email can force a basic printer to implement capabilities it does not have. One answer is to expose capabilities by role:

```kotlin
interface Printer {
    fun print(document: String)
}

interface Scanner {
    fun scan(): ByteArray
}

class BasicPrinter : Printer {
    override fun print(document: String) {
        println("Printed ${document.length} UTF-16 units")
    }
}

class PrintService(private val printer: Printer) {
    fun printReport(report: String) = printer.print(report)
}
```

`PrintService` can only call `print`; it does not depend on scanning. A multi-function device can implement both contracts. That is useful when distinct clients need different capabilities. If every client always needs the same cohesive operations, splitting them creates ceremony without reducing dependency.

The phrase “interface segregation” is about **dependency shape**, not line count. A role-specific interface may still have several methods when those operations belong together. Consider an iterator: `hasNext()` and `next()` often form one usable protocol. Splitting them may make the client harder to use.

### Kotlin delegation is a tool, not the principle

Kotlin's `by` syntax can forward an interface to a delegate, which may reduce boilerplate for a wrapper. It does not decide whether the interface is cohesive, and it does not excuse a type from a contract it claims to implement. First define the capability a client needs; then consider delegation if forwarding the rest is the right behavior. See [Kotlin's delegation documentation](https://kotlinlang.org/docs/delegation.html).

## D — Dependency Inversion Principle

The Dependency Inversion Principle (DIP) says that important policy should not be tied directly to low-level details. Both sides can depend on a contract suited to the policy. Martin's original discussion describes interfaces and abstractions as a way to manage source-code dependencies, especially when concrete details are more likely to vary.

“Inversion” refers to the direction of the **design dependency**, not necessarily the direction of runtime calls. At runtime, a checkout service may call a database adapter. In the source graph, the service can define or depend on a `OrderStore` contract, and the adapter implements that contract:

```mermaid
flowchart TB
    Checkout[Checkout policy] --> Store[OrderStore contract]
    Memory[In-memory adapter] -. implements .-> Store
    Database[Database adapter] -. implements .-> Store
    Composition[Application wiring] --> Checkout
    Composition --> Memory
    Composition --> Database
```

The example has both checkout policy and storage implementations meet at `OrderStore`. The composition code chooses which implementation the application uses. A dependency injection framework can automate that assembly; the architectural boundary does not require one.

```kotlin
data class Order(val id: String, val totalCents: Long)

fun interface PaymentAuthorizer {
    fun authorize(totalCents: Long): Boolean
}

fun interface OrderStore {
    fun save(order: Order)
}

class CheckoutService(
    private val payments: PaymentAuthorizer,
    private val orders: OrderStore
) {
    fun place(order: Order): Boolean {
        require(order.totalCents >= 0)
        if (!payments.authorize(order.totalCents)) return false
        orders.save(order)
        return true
    }
}

class MemoryOrderStore : OrderStore {
    val saved = mutableListOf<Order>()
    override fun save(order: Order) { saved.add(order) }
}
```

`CheckoutService` describes the policy it needs: authorize the amount and save an accepted order. It does not mention JDBC, a specific database, or a payment vendor. A test can pass a fake `PaymentAuthorizer` and `MemoryOrderStore`; production wiring can pass real adapters.

The example is intentionally not a real payment workflow. Authorizing a payment and saving an order involve failure, retries, idempotency, atomicity, and reconciliation. DIP does not solve those distributed-systems concerns; it makes the boundary explicit so those contracts can be designed separately.

### DIP is not the same as dependency injection

**DIP** is a design principle about which abstractions depend on which details. **Dependency injection** is one way to provide an object's collaborators from the outside, commonly through a constructor. A container such as Koin or Dagger can manage construction, but a container does not guarantee DIP. A constructor can inject a concrete database type and remain tightly coupled; conversely, a small application can depend on an interface without any container.

The simple composition step might be:

```kotlin
val memoryOrders = MemoryOrderStore()
val checkout = CheckoutService(
    payments = PaymentAuthorizer { cents -> cents <= 50_000 },
    orders = memoryOrders
)
```

This constructor call performs injection directly. Introduce a framework only when managing object lifetimes, scopes, or large dependency graphs justifies it.

## How the principles work together

Imagine an application that produces invoice reports. A coherent design might use:

- **SRP** to keep price policy, persistence, and report presentation from changing as one unit when their owners differ.
- **OCP** to isolate a genuinely variable report format behind a small contract if new formats are expected.
- **LSP** to require each renderer or storage adapter to honor its contract.
- **ISP** to keep a read-only report client from depending on write and delete operations it never uses.
- **DIP** to let report policy use an invoice-store contract rather than a specific database client.

These are not five mandatory classes. A small command-line report with one known format and no persistence boundary may be clearest as a few functions. A long-lived application with independent teams, changing formats, and multiple storage adapters may benefit from clearer seams. The context decides which abstractions repay their cost.

```mermaid
flowchart LR
    Need[New requirement] --> Owner[Identify its owner and rule]
    Owner --> Change{Expected variation?}
    Change -->|rare or closed set| Match[Keep explicit branch]
    Change -->|likely and independent| Contract[Define a narrow contract]
    Contract --> Impl[Add implementation]
    Impl --> Verify[Run the same contract tests]
    Verify --> Wire[Choose implementation at composition point]
```

## Costs, counterexamples, and when to stop

An abstraction is not free. It adds a name, a contract, a point of construction, a test surface, and sometimes an extra jump when tracing behavior. It is worthwhile when it contains a real source of change or protects a useful invariant. It is wasteful when it predicts variation the program never has or makes a simple operation harder to follow.

For example, a factory, strategy interface, and registry are unnecessary for a function that adds two numbers. They may be appropriate for a tax-rule engine with multiple jurisdictional policies, explicit selection, and separate ownership. The difference is the variation requirement, not an arbitrary project size or class-count threshold.

Use these counterexamples to question mechanical applications:

| Mechanical rule | Better question |
|---|---|
| “One class, one method.” | Do the operations change for different reasons or serve different clients? |
| “Every dependency gets an interface.” | Is the dependency volatile, independently owned, or difficult to test through its real boundary? |
| “Never edit tested code.” | Can a local change be clearer and safer than adding a speculative extension point? |
| “Every type needs a subtype.” | Is there a real behavioral contract and a caller that benefits from substitution? |
| “Every interface must be tiny.” | Is this one cohesive capability the client can use correctly? |
| “A fixed number of copies proves an abstraction is due.” | Do the concepts have the same rule, owner, and expected direction of change? |

The number of implementations can be evidence, but it is not a law. You can extract an abstraction before a second implementation when the boundary is already clear and important. You can also keep two similar implementations separate when their rules are likely to evolve independently. Compare that decision with [[dry-kiss-yagni]].

## A practical review sequence

When a change exposes design friction, follow the change path rather than scanning for classes to split:

1. Describe the requested behavior in domain language.
2. Find every module that must change and why.
3. Identify whether two edits share one rule or only share similar code.
4. State the caller contract and test its edge cases.
5. Choose an open extension seam or a closed exhaustive model deliberately.
6. Limit each client to the operations it needs.
7. Invert dependencies only where policy should outlive a replaceable detail.
8. Trace construction, failures, retries, and deployment after adding the seam.
9. Compare the new design with the simplest alternative and keep the clearer one.

This sequence links SOLID with [[coupling-cohesion]], [[design-patterns-overview]], and the Kotlin language model in [[kotlin-oop]]. It also leaves room for procedural or functional design where those styles make the rules easier to express.

## Exercises

1. **SRP:** A `ReportService` loads rows, calculates totals, sends an email, and formats CSV. Which requirements could have different owners? Which operations might still belong together?
2. **OCP:** A program formats three fixed status values. Would an interface improve the change path? Now suppose users can install new formatters. What changes?
3. **LSP:** A `ReadOnlyList` implementation throws when `get()` is called but works for `size`. Which promise should the interface make, and where should partial capability be represented?
4. **ISP:** A client receives an interface with `read`, `write`, and `delete`, but only reads. Is the issue interface size, dependency ownership, or both? Propose a contract.
5. **DIP:** A business rule calls an SDK's static payment method. What contract would the policy need? Which code should choose the SDK adapter?
6. **Trade-off:** Add an interface around one stable pure function. List the benefit, construction cost, and navigation cost. Which one is visible in today's code?

## Key ideas

| Principle | Keep in mind |
|---|---|
| SRP | Group work that serves the same responsibility; separate rules that change for unrelated reasons. |
| OCP | Place likely variation behind a clear seam. Do not design for every imagined future. |
| LSP | A subtype must keep the base behavior callers rely on. The compiler cannot prove the whole contract. |
| ISP | Shape contracts around client needs and cohesive capabilities, not a method-count target. |
| DIP | Important policy should not be locked to replaceable implementation details. DI can help assemble dependencies but is not the principle. |
| All five | These are heuristics for reasoning about change, not a compliance score or architecture template. |

## Where to go next

| Goal | Continue with | Why |
|---|---|---|
| Explore contracts and object boundaries | [[oop-fundamentals]] | Reviews encapsulation, inheritance, polymorphism, and abstraction. |
| Understand responsibilities and dependencies | [[coupling-cohesion]] | Shows how dependencies and cohesive rules affect change. |
| Apply reuse patterns deliberately | [[design-patterns-overview]] | Connects pattern structures with their trade-offs. |
| Improve Kotlin APIs | [[kotlin-best-practices]] | Applies language-specific API and type-design guidance. |
| Reduce speculative abstraction | [[dry-kiss-yagni]] | Contrasts shared knowledge with identical-looking code. |
| Return to the programming map | [[programming-overview]] | Reorients the learning sequence. |

## References and further reading

### Primary sources

- Robert C. Martin, [“Design Principles and Design Patterns”](https://objectmentor.com/resources/articles/Principles_and_Patterns.pdf) (2000). Author-hosted paper discusses OCP, LSP, DIP, and ISP in the context of dependencies. It is a scoped design essay, not an empirical comparison of all architectures.
- Robert C. Martin, [“The Single Responsibility Principle”](https://blog.cleancoder.com/uncle-bob/2014/05/08/SingleReponsibilityPrinciple.html) (2014). Later explanation of reasons to change and the stakeholders behind them.
- Bertrand Meyer, *Object-Oriented Software Construction*, 2nd edition (1997), for the OCP and Design by Contract background. The book is cited bibliographically; this review does not reproduce its text.
- Barbara Liskov and Jeannette Wing, [“A Behavioral Notion of Subtyping”](https://doi.org/10.1145/197320.197383), *ACM Transactions on Programming Languages and Systems*, 16(6), 1811–1841 (1994). DOI metadata confirms the publication; the full paper was not retrieved through the local routes tried.
- David L. Parnas, “On the Criteria To Be Used in Decomposing Systems into Modules” (1972), as background on information hiding. A local source route was inaccessible, so no quotation is used.

### Current Kotlin documentation

- [Inheritance](https://kotlinlang.org/docs/inheritance.html) and [interfaces](https://kotlinlang.org/docs/interfaces.html)
- [Extensions](https://kotlinlang.org/docs/extensions.html) and [delegation](https://kotlinlang.org/docs/delegation.html)
- [Sealed classes and interfaces](https://kotlinlang.org/docs/sealed-classes.html)

These language documents describe available mechanisms. They do not prescribe when a design should use a principle.
