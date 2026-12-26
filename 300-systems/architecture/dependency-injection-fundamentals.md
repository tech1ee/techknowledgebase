---
title: "Dependency Injection: Construction, Contracts, and Lifetimes"
created: 2026-01-29
modified: 2026-10-29
technical_review: 2026-10-29
lang: en
type: deep-dive
status: published
area: architecture
cs-foundations:
  - dependency-inversion-principle
  - inversion-of-control
  - strategy-pattern
  - factory-pattern
  - composition-root
tags:
  - dependency-injection
  - solid
  - design-patterns
  - topic/architecture
  - ioc
  - type/deep-dive
  - level/beginner
related:
  - "../../100-foundations/programming/01-principles/solid-principles.md"
  - "../../100-foundations/programming/02-design-patterns/design-patterns-overview.md"
  - "../../200-platforms/android/06-di/android-dependency-injection.md"
  - "microservices-vs-monolith.md"
  - "../../100-foundations/programming/04-testing/testing-fundamentals.md"
---

# Dependency Injection: Construction, Contracts, and Lifetimes

A quote service needs prices and a way to obtain the current time. It could open a database and read the system clock whenever it runs. Those choices would then be part of the service itself: a test would have to accommodate them, and another application would inherit them. Dependency injection moves the choice of collaborators to the code that assembles the service. The service receives a price source and a clock, then uses their agreed behavior.

Passing those objects is the elementary mechanism. Designing a useful system also requires decisions about their contracts, ownership, lifetime and failure behavior. An injected database connection can still belong to the wrong tenant. A correctly typed service can still retain a resource after it closes. This chapter develops the construction technique first, then follows those consequences through manual assembly, containers and platform lifecycles.

You need basic functions, classes and object references. Interfaces and unit tests help, but familiarity with every SOLID principle is unnecessary. The Python exercise runs with the standard library; the framework comparison connects the same ideas to Java, Kotlin, .NET and web applications. Continue to [Android Dependency Injection](../../200-platforms/android/06-di/android-dependency-injection.md) for Android-specific implementation and [Testing Fundamentals](../../100-foundations/programming/04-testing/testing-fundamentals.md) for a broader testing strategy.

## What is being supplied, and who supplies it?

A **dependency** is something a component needs to perform its work. A price repository, a clock function, configuration and a network client can all be dependencies. A **consumer** uses them. A **composition root** is the application boundary where concrete collaborators are selected and connected. A **container** automates some of that assembly using registrations, generated code or framework conventions. No container is necessary to pass an argument.

Dependency injection means supplying a collaborator from outside its consumer instead of making that consumer obtain the collaborator through an embedded construction or lookup policy. `QuoteService(prices, clock)` is constructor injection. Supplying a clock to an individual function is parameter injection. The injected value can be a concrete object or function; inheritance and a named interface are optional.

The useful boundary is between configuration and use. A price repository knows its SQL, and assembly code knows which database to open. The quote calculation needs the operation “obtain this product's price.” Putting hostnames, credentials, connection ownership and price arithmetic into the same class makes changes to those concerns interfere. Injection lets each concern have a smaller contract. It does not make all changes local: replacing a SQL repository with a remote service may introduce latency, partial failure and weaker transaction guarantees that require changes to the consumer's design.

[Martin Fowler's January 2004 article](https://martinfowler.com/articles/injection.html) explains constructor, setter and interface injection, and compares them with service lookup. It presents separation of configuration from use as the central concern. It is a useful historical source for the vocabulary, rather than proof that one person invented all external construction or inversion of control.

## DI, dependency inversion, and inversion of control

**Dependency inversion** concerns the direction of source dependencies. If a pricing policy imports a vendor-specific database client, the policy's source depends on that infrastructure detail. An application-owned `Prices` contract can reverse that relationship: the policy uses the contract, and an adapter implements it. Runtime calls still travel from the service to the adapter. Reversing a source dependency does not reverse the direction of every function call.

**Dependency injection** concerns assembly. Passing `SqlitePrices` directly into a constructor is DI even if the consumer still imports that concrete class. It has external construction without necessarily achieving the dependency-inversion goal. Conversely, an abstraction can exist while a consumer constructs a concrete implementation internally. An interface declaration alone does not establish a useful architecture. See [Solid Principles](../../100-foundations/programming/01-principles/solid-principles.md) for the wider design principles.

**Inversion of control** is broader and depends on which control is being discussed. A framework may call your request handler or lifecycle callback, while an assembler decides which collaborators it receives. Manual DI can keep the application's top-level control flow in `main()` while moving collaborator selection outside a service. Callback scheduling, service lookup and object assembly should not be treated as interchangeable operations merely because they appear in IoC discussions.

```mermaid
flowchart LR
    R[Composition root] -->|constructs| S[Quote service]
    R -->|constructs| A[SQLite adapter]
    S -->|uses contract| P[Application-owned Prices contract]
    A -->|implements contract| P
    A --> D[(Tenant-scoped price data)]
```

The diagram represents construction and source relationships, not a network topology. The service and adapter can run in the same process. Moving the adapter to a remote service is a separate architectural decision with the failure and compatibility costs discussed in [Microservices Vs Monolith](microservices-vs-monolith.md) and [Architecture Resilience Patterns](architecture-resilience-patterns.md).

## A working example without a container

The [complete exercise](examples/composition_lifetime_lab.py) defines a `Prices` protocol with `get(sku)`, a validated `Price` value, and a `QuoteService` that receives a price source, clock and optional discount function. A protocol describes the operations expected by static type checkers; it does not automatically validate arbitrary runtime objects. A `Quote` is a materialized result containing quantity, total, currency and generation time.

Run this from `300-systems/architecture/examples`:

```python
from datetime import datetime, timezone
from composition_lifetime_lab import Price, QuoteService, RecordingPrices

class TestPrices:
    def get(self, sku):
        if sku != "book":
            raise LookupError(sku)
        return Price(500, "USD")

now = datetime(2026, 1, 1, tzinfo=timezone.utc)
observed = RecordingPrices(TestPrices())
service = QuoteService(
    prices=observed,
    clock=lambda: now,
    discount=lambda subtotal: subtotal * 9 // 10,
)
quote = service.quote("book", 3)
assert quote.total == Price(1350, "USD")
assert quote.generated_at == now
assert observed.reads == ["book"]
```

The price is 500 minor units, so three items cost 1,500 before the supplied ten-percent discount and 1,350 afterwards. The fixture uses integer minor units and floor division under this declared policy. Real tax, discount allocation and rounding rules depend on the domain; this example does not establish an accounting standard. The fixed aware timestamp makes the result deterministic without changing the machine's clock.

`RecordingPrices` is a decorator: it observes a read and forwards it to another price source. The discount function is a strategy: it supplies an interchangeable calculation. Injection wires these collaborators into the service. Strategy selects behavior, decorator wraps behavior, and DI supplies collaborators; they work together but are distinct concepts. A factory, considered later, creates collaborators when their construction must happen after startup.

An in-memory test price source proves that the calculation can use that contract. It does not prove that a real SQL adapter uses the right tenant, closes its connection or handles a database error. The [22 tests](examples/test_composition_lifetime_lab.py) therefore combine calculation tests with actual temporary SQLite scopes and deliberate failure cases. No external payment, email delivery or provider credentials are involved.

## Choosing an injection point

| Form | What the consumer receives | Useful consequence and tradeoff |
|---|---|---|
| Constructor | Collaborators needed for the object's useful lifetime | Makes requirements visible at construction; argument and domain validation still need implementation |
| Method or function parameter | A collaborator or context for one operation | Avoids retaining request-specific state in a longer-lived object; can make repeated call signatures larger |
| Setter or configuration method | A collaborator assigned after construction | Can support deliberate reconfiguration or optional defaults; creates another state transition to control |
| Field or property injection | A framework assigns a member | Fits objects whose construction the platform owns; direct construction may leave the object incomplete |
| Interface injection | Consumer implements a method-bearing contract through which an assembler supplies a collaborator | Makes the injection protocol explicit, but couples the consumer to that protocol |

Constructor injection is a good default for required, stable collaborators. [Spring's documentation](https://docs.spring.io/spring-framework/reference/core/beans/dependencies/factory-collaborators.html) recommends it while describing setter injection for suitable optional dependencies. “Optional” does not require a setter: a constructor default, overload, builder or explicit no-op implementation may be clearer. If an audit record is required for correctness, substituting a silent no-op logger is not a harmless optional default.

A constructor does not automatically enforce non-null values or correct configuration in every language. Java needs explicit validation where null must be rejected; Python annotations alone do not enforce a protocol. The exercise rejects invalid prices, quantities, discount results and naive timestamps where it uses them. Passing `object()` as a price source still constructs a Python service and fails when `get()` is called. Static checking, constructor validation, graph validation and behavioral tests establish different properties.

An immutable reference also differs from an immutable collaborator. Java `final`, Kotlin `val` and the exercise's frozen dataclass restrict reassignment of a binding under their respective language rules. The referenced repository can still contain mutable state. The tests change a fake price source after constructing a frozen service and observe a changed quote. Thread safety requires a separate argument about all shared state and operations.

Field injection is not inherently implemented with reflection. [Hilt's Android guide](https://developer.android.com/training/dependency-injection/hilt-android) uses generated integration and requires injected fields not to be private. A publicly assignable field can be set directly in a test. The broader concern is whether an object is valid before injection and whether its required collaborators are visible through its construction API. For Hilt ViewModels, [the documented pattern](https://dagger.dev/hilt/view-model.html) uses an injected constructor with `@HiltViewModel`; arbitrary field injection is not a replacement for that lifecycle integration. Unsupported “tests become 10–100 times slower” multipliers tell us nothing about a specific project.

## Composition roots assemble graphs and own resources

A composition root is a place in the application's design, not necessarily one source file or one enormous constructor. Startup configuration, feature registration and request factories can collaborate while keeping concrete selection out of business operations. A command-line entry point, server host and Android application have different entry points; an application with multiple processes has multiple assembly boundaries.

Creating values inside a consumer is usually appropriate. A quote service can create a `Quote`, arithmetic intermediates or a local list without asking a container for them. The relevant question is whether construction embeds an environmental policy, expensive resource or replaceable collaboration that belongs elsewhere. A blanket ban on `new` or class construction obscures this distinction. Tiny programs may need only a few explicit function arguments and direct construction.

Resource ownership needs an answer beyond “the container creates it.” Who closes a connection? What happens if construction fails halfway through? Can a returned iterator still access the resource? The exercise's `request_service()` is an explicit factory and context manager. It opens a connection, immediately registers its closure in an [`ExitStack`](https://docs.python.org/3/library/contextlib.html#contextlib.ExitStack), creates a tenant-bound repository, and yields the service. Leaving the scope closes the connection on success, an operation exception or later construction failure. The supplied clock, policy and connection-opening function remain caller-owned.

Here is a complete local composition using that factory. It creates a private database, stores the same SKU for two tenants, then returns a value that no longer needs a live connection:

```python
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import sqlite3
from composition_lifetime_lab import Price, request_service

with TemporaryDirectory() as directory:
    database = str(Path(directory) / "prices.sqlite")
    with closing(sqlite3.connect(database)) as connection:
        with connection:
            connection.execute(
                "CREATE TABLE prices(tenant TEXT, sku TEXT, minor INTEGER, "
                "currency TEXT, PRIMARY KEY(tenant, sku))"
            )
            connection.executemany(
                "INSERT INTO prices VALUES (?, ?, ?, ?)",
                [("a", "book", 500, "USD"), ("b", "book", 900, "EUR")],
            )
    clock = lambda: datetime(2026, 1, 1, tzinfo=timezone.utc)
    with request_service(database, "b", clock) as service:
        quote = service.quote("book", 2)
    assert quote.total == Price(1800, "EUR")
```

The outer `closing()` is intentional. A SQLite connection's transaction context commits or rolls back a transaction; it does not close the connection. The tests demonstrate that a connection still executes SQL after its transaction context exits. Correct transaction handling and correct resource disposal are separate responsibilities.

Tenant `b` is a trusted input supplied by an already authenticated and authorized caller in this fixture. Parameter binding keeps it a SQL value and the repository includes it in the query, but DI does not authenticate it. Allowing a client to choose any tenant string would defeat that trust boundary. Connect this example to [Auth Authorization Models](../security/auth-authorization-models.md), rather than treating injected context as automatically trustworthy.

## Lifetimes and the captive-dependency failure

A lifetime describes how long an instance is retained and which operations share it. A transient registration usually creates an instance per resolution; it does not promise that a consumer releases it quickly. A request scope normally shares an instance inside one request boundary. A singleton is retained within a particular container, component or application boundary. None of those labels guarantees one instance across a cluster or safe access from multiple threads.

```mermaid
flowchart TB
    App[Application lifetime] --> Clock[Shared clock or stateless policy]
    App --> Factory[Request composition factory]
    Factory --> A[Request A scope]
    Factory --> B[Request B scope]
    A --> RA[Tenant A repository and connection]
    B --> RB[Tenant B repository and connection]
    RA --> CA[Close when A exits]
    RB --> CB[Close when B exits]
```

The diagram shows ownership, not that the requests must execute sequentially. The test opens both scopes together and checks separate connections and different results for the same SKU. A stateless clock or immutable configuration can be shared under its own contract. Each tenant-bound repository belongs to its request scope.

A **captive dependency** arises when an object retains a dependency beyond the lifetime or context for which it is valid. Suppose startup caches a `QuoteService` built for tenant A and uses it for tenant B. All method calls can succeed while returning A's price and currency. If the service escapes the request after closure, its next query instead fails against a closed SQLite connection. The tests demonstrate both failures. Constructor injection reveals the reference but cannot prevent this composition mistake by itself.

A long-lived worker can receive a factory that creates and disposes a fresh operation scope for each job. That factory should express the intended operation or resource boundary. Passing a universal container into every business method merely moves lookup back inside the consumer. If a task outlives a web request, give it an independently owned scope and durable job identity; do not retain the request's connection or mutable user context. See [Agent Production Deployment](../../400-ai-ml/04-agents/agent-production-deployment.md) and [Event Driven Architecture](event-driven-architecture.md) for background work and delivery semantics.

Connection pools and connections deserve separate names. A supported pool may be shared for an application lifetime; an individual connection, transaction or ORM context often has narrower ownership and concurrency rules. Registering a database connection as singleton does not turn it into a pool. The same distinction applies to a reusable HTTP client and an individual response stream: sharing the client does not remove the obligation to finish or close each response.

## Service lookup, factories, and hidden requirements

A service locator lets a consumer request a dependency from a registry, often by type or string key. If `QuoteService` has an empty constructor but calls `global_services.get("prices")`, its public construction API no longer shows its price requirement. Missing registrations may surface only when a path executes. A process-global registry also makes tests contend over configuration unless isolation is deliberately provided.

[Mark Seemann's service-locator critique](https://blog.ploeh.dk/2010/02/03/ServiceLocatorisanAnti-Pattern/) explains this loss of visible requirements. Fowler's comparison gives the wider historical argument. A locator is not necessarily global, and injection does not universally move every error to compilation. A local typed registry may improve lookup visibility while still leaving runtime selection. State the actual mechanism rather than assigning all possible problems to the pattern's name.

Infrastructure sometimes needs to resolve a framework-created scope, plugin or message handler at runtime. Keep that resolution at an assembly boundary and expose a narrow factory or operation to the business layer. [.NET's documented background-worker pattern](https://learn.microsoft.com/en-us/dotnet/core/extensions/dependency-injection) creates an explicit scope through `IServiceScopeFactory`; this has a lifecycle purpose rather than licensing arbitrary service-provider access everywhere.

A class with ten constructor parameters deserves investigation, but parameter count alone does not prove that it has ten unrelated responsibilities. Look for groups of operations with separate reasons to change, duplicated orchestration or a missing domain concept. Replacing ten visible arguments with one generic container hides the same requirements. Conversely, adding an interface and factory for every tiny deterministic helper creates real complexity. DI can expose coupling while an overbuilt configuration layer can add more.

## Cycles, deferred construction, and failure timing

For eager constructor assembly, A requiring an already constructed B while B requires an already constructed A has no construction order. An object graph needs a usable ordering, or a deliberate indirection that changes when an edge is followed. A provider, lazy handle or setter can defer construction. It does not prove the eventual operation terminates, or that a partially initialized object is safe to publish.

Spring documents some setter-based circular wiring while warning about incomplete initialization. That is not a general recommendation to turn constructor cycles into mutable objects, and support depends on the host's configuration. Often the better design is to extract a shared policy, make one operation call an explicit orchestrator, or publish an event where asynchronous semantics are actually appropriate. Events change ordering and delivery requirements; they are not a cost-free way to erase every cycle.

Failure timing also depends on which graph is inspected. A compiler can verify generated bindings but cannot establish that a password is correct or a server is reachable. A runtime container may eagerly create some services at startup and discover others on first resolution. Lazy services, plugins and conditional registrations need tests of their actual assembly paths. Prefer startup errors for configuration defects when feasible, while retaining runtime handling for environmental failures.

## Containers and current platform choices

The following comparison was checked against official documentation on October 29, 2026. It separates graph checking from object execution; it is not a benchmark or a recommendation based on fashion.

| Approach | How assembly works | What still requires attention |
|---|---|---|
| Manual DI | Ordinary constructors and factory functions build the graph | Composition paths, disposal, duplicated setup and lifetime mistakes need review and tests |
| [Dagger](https://dagger.dev/dev-guide/basic-usage) | Generated bindings and component roots provide compile-time graph checking | Provider behavior, external resources and component-scoped ownership still execute at runtime |
| [Hilt](https://developer.android.com/training/dependency-injection/hilt-android) | Dagger-based Android integration supplies predefined component lifecycles | Choose the component that matches the object; ViewModel scope differs from application scope |
| [Koin compiler plugin](https://insert-koin.io/docs/intro/koin-compiler-plugin) | The current documentation describes generated definitions and compile-time checks while retaining Koin's runtime container | Check the plugin's enabled options and analyzable entry points; this is not equivalent to no runtime resolution |
| [Spring](https://docs.spring.io/spring-framework/reference/core/beans/dependencies/factory-collaborators.html) | Bean definitions and lifecycle facilities assemble collaborators; [AOT processing](https://docs.spring.io/spring-framework/reference/core/aot.html) performs selected work at build time | AOT constrains dynamic configuration; eager, lazy and scoped beans have different behavior |
| [.NET built-in DI](https://learn.microsoft.com/en-us/dotnet/core/extensions/dependency-injection-guidelines) | Registrations and service scopes manage object creation and applicable disposal | Avoid captive scoped services, unsafe shared state and ambiguous ownership of supplied instances |
| [FastAPI dependencies](https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-with-yield/) | Callable dependencies supply request operations; yield dependencies can manage cleanup | Cleanup timing depends on declared scope and response use, particularly with streaming |

A binary “compile-time Dagger versus runtime Koin/Spring” table now loses relevant distinctions. Koin's [compile-safety documentation](https://insert-koin.io/docs/reference/koin-compiler/compile-safety) describes missing-binding, qualifier and cycle checks, but also limitations for dynamically built module lists, hand-written lambda edges and values supplied at runtime. A module without an entry point does not have a complete application graph to validate on its own. Check what the selected build configuration actually analyzes.

Dagger's [component hierarchy](https://dagger.dev/dev-guide/subcomponents) ties scoped instances to component instances. Spring's [singleton scope](https://docs.spring.io/spring-framework/reference/core/beans/factory-scopes.html) is per container and bean, while prototype destruction is not automatically managed like singleton destruction. In .NET, scope validation can detect configured lifetime mistakes, but it is not proof of tenant isolation or thread safety. A service that stores the wrong request context may still be perfectly resolvable.

Generated code also has runtime work: allocations, provider calls, cached references and the service's own behavior remain. “No reflection” does not imply zero runtime overhead, and a runtime container does not imply that every call uses reflection. Measure startup, resolution, memory retention and application throughput under a relevant workload before choosing on performance grounds. See [Performance Optimization](performance-optimization.md) for that investigation.

These platform entries are documentation-reviewed guidance. The local exercise executes manual Python composition and real SQLite resource lifetimes; it does not compile Hilt, Dagger, Koin, Spring or .NET applications, or run FastAPI streaming scenarios.

## Testing the graph as well as the components

A calculation test with fixed prices and time checks policy without external variability. An adapter contract test checks SQL selection, currency interpretation and failure behavior. A composition test checks that the intended adapter, tenant context and lifecycle are actually wired together. An application test then checks the entry point's authentication, configuration and behavior. Passing the first category cannot substitute for the others.

Prefer assertions about meaningful results and effects. A test that verifies only “repository method was called” can pass while the quote uses the wrong quantity or currency. Interaction assertions are useful when a required ordering, prohibited effect or delivery count is part of the contract. Avoid mocking every intermediate object simply because injection makes that possible. Test doubles should expose the relevant contract, including refusal and failure cases, without pretending to certify a real provider.

Run the chapter's tests with:

```bash
python3 -m unittest discover -s 300-systems/architecture/examples -p 'test_composition_lifetime_lab.py' -v
```

The tests cover fixed-time calculation, strategy/decorator behavior, missing arguments versus unenforced annotations, mutable collaborators behind frozen bindings, value constraints, actual tenant-scoped queries, independent connections, normal/exceptional disposal, partial construction failure, escaped services and materialized results. They also demonstrate the intentionally wrong shared-tenant composition and the SQLite transaction-context closure trap. No invented timing multiplier is needed to explain why these cases matter.

## Practice, counterexamples, and further reading

Start by replacing a hard-coded clock in a small calculation with a callable parameter. Keep value construction local. Next, compose the same calculation with an in-memory price source and the SQLite adapter, and explain which tests establish policy behavior and which establish adapter behavior. Then deliberately retain the scoped service after its `with` block and observe why returning a materialized `Quote` avoids that ownership error.

Before marking a collaborator singleton, identify its mutable fields, concurrent operations and resource owner. A stateless validator may be shareable; a validator that stores the current form or user may not be. Before adding a setter for an optional dependency, decide whether changing it after the first operation is allowed. Before wrapping a dependency in a provider to break a cycle, trace the eventual calls and show why resolution and execution terminate.

For a deeper treatment, [Steven van Deursen and Mark Seemann's *Dependency Injection Principles, Practices, and Patterns*](https://www.manning.com/books/dependency-injection-principles-practices-patterns) was published in March 2019. Its patterns, composition and lifetime discussions provide a vocabulary for reasoning about tradeoffs; the current framework manuals supply the APIs. [Seemann's composition-root article](https://blog.ploeh.dk/2011/07/28/CompositionRoot/) develops the entry-point assembly idea. Read those alongside Fowler's original comparison rather than treating disputed invention timelines or a framework release number as the conceptual foundation.

Continue through [Design Patterns Overview](../../100-foundations/programming/02-design-patterns/design-patterns-overview.md) for strategy, factory and decorator; [Android Hilt Deep Dive](../../200-platforms/android/06-di/android-hilt-deep-dive.md) and [Android Koin Deep Dive](../../200-platforms/android/06-di/android-koin-deep-dive.md) for platform examples; [Database Design Optimization](../databases/database-design-optimization.md) for connection and transaction boundaries; and [Architecture Overview](architecture-overview.md) for the broader map. An object graph answers how collaborators are assembled. [Microservices Vs Monolith](microservices-vs-monolith.md) answers a different question about deployment and ownership boundaries, while [Auth Authorization Models](../security/auth-authorization-models.md) explains why a supplied identity still needs a trustworthy origin and permission checks.
