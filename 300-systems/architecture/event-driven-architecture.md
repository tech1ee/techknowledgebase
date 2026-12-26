---
title: "Event-Driven Architecture: Facts, Delivery, and Recoverable State"
created: 2025-11-24
modified: 2026-10-28
type: concept
status: published
tags:
  - topic/architecture
  - architecture/eda
  - architecture/messaging
  - tools/kafka
  - type/concept
  - level/intermediate
related:
  - "microservices-vs-monolith.md"
  - "../../100-foundations/programming/02-design-patterns/design-patterns-overview.md"
  - "../devops/observability.md"
  - "architecture-resilience-patterns.md"
prerequisites:
  - "../databases/databases-transactions-acid.md"
  - "api-design.md"
difficulty: 6
reviewed: 2026-10-28
reading_time: 27
lang: en
---

# Event-driven architecture: facts, delivery, and recoverable state

An order can be accepted before its confirmation email is sent. That separation lets a temporary email outage delay a notification without rejecting the order itself. It also creates a new obligation: the system must remember that the notification is owed and eventually attempt it, report failure, or reconcile the discrepancy. Asynchronous communication moves work across time; it does not make unfinished work disappear.

Event-driven architecture organizes some interactions around published facts and reactions to them. It can exist inside a modular application or across services. A broker is useful for buffering, routing, retention, and independent consumers, but installing one does not by itself make an architecture reliable or loosely coupled. Contracts, state ownership, and failure recovery determine what the arrangement actually guarantees.

Read [Api Design](api-design.md) for contracts, [Databases Transactions Acid](../databases/databases-transactions-acid.md) for local atomicity, and [Api Modern Patterns](api-modern-patterns.md) for the durable-webhook inbox. This chapter then follows a fact from its creation to publication, consumption, projection, and replay. Its executable event-history lab uses only Python's standard library and SQLite. Kafka and RabbitMQ behavior is checked against their current maintainer documentation; no broker deployment is implied by the local tests.

## Distinguish a fact from an instruction

![Transactional outbox, CDC relay, idempotent consumer deduplication, and fencing token protection](../figures/outbox-saga-idempotency-flow.png)

*(Run the local SQLite outbox and fencing lab in [outbox_idempotency_lab.py](../examples/outbox_idempotency_lab.py).)*

A command asks an owner to do something: `ReserveInventory`, `SpendCredits`, or `CancelShipment`. The owner can reject the command because its preconditions are not met. An event records something that already happened: `InventoryReserved` or `CreditsSpent`. Calling a message `OrderCreated` while expecting exactly one particular consumer to interpret it as “charge the customer now” can hide a command and its coordination requirements behind an event name.

A notification can still start a workflow, but the workflow must establish who owns decisions, failures, and completion. An analytics subscriber may independently count an order, whereas a payment decision belongs to an authorized business operation. An event does not grant every subscriber permission to perform every possible reaction.

Useful envelope fields include a stable event identifier, its source and type, a payload schema version, occurrence time when known, and identifiers for correlation and causation. A timestamp is context, not a total ordering proof. A correlation identifier groups related work; a causation identifier identifies the command or event that led to this event. Neither authenticates the producer.

[CloudEvents](https://github.com/cloudevents/spec/blob/main/cloudevents/spec.md) standardizes an interoperable envelope. Its required attributes are `id`, `source`, `specversion`, and `type`; occurrence time is optional. The combination of source and ID identifies a distinct event. This example follows that envelope shape:

```json
{
  "specversion": "1.0",
  "id": "evt-order-17-v3",
  "source": "https://orders.example.test",
  "type": "com.example.orders.shipped.v1",
  "subject": "orders/17",
  "datacontenttype": "application/json",
  "time": "2026-10-28T08:00:00Z",
  "data": {
    "orderId": "17",
    "revision": 3,
    "shipmentId": "shipment-42"
  }
}
```

The envelope helps tools describe and route events, but the producer and consumer must still agree on payload meaning. Does `revision` cover the whole order, only shipping, or a particular projection? Is the event a complete snapshot or a delta? These questions determine whether a late or missing event can be safely skipped.

## Four ideas that are often confused

Martin Fowler's [“What do you mean by ‘Event-Driven’?”](https://martinfowler.com/articles/201701-event-driven.html) distinguishes event notification, event-carried state transfer, event sourcing, and CQRS. They can be combined, but none is a synonym for all the others.

A notification says that something changed and often carries an identifier. A consumer can then fetch details. The message is small, but the consumer now depends on the source API's availability, permissions, and current interpretation. A fetch performed tomorrow may return tomorrow's state, not the historical state when the notification was created. Small messages do not automatically mean weaker coupling.

Event-carried state transfer includes the information a consumer needs to maintain a local view. A shipping consumer might receive the necessary order lines and delivery address rather than call back for each field. This trades fewer synchronous dependencies for schema coupling, duplication, access control, and storage obligations. Include data justified by the consumer contract instead of broadcasting every internal column.

Event sourcing makes an authoritative sequence of events the record from which an aggregate's state is reconstructed. Publishing an `OrderCreated` event after updating an ordinary orders table is not automatically event sourcing; the table may remain the source of truth. An event-sourced store also needs append concurrency rules, supported schema evolution, retention, and recoverable history.

CQRS separates the models or interfaces used for commands and queries. It does not require Kafka, separate physical databases, event sourcing, or asynchronous projections in every implementation. A read model may be a denormalized projection, but command-side normalization and query-side denormalization are design choices, not the definition. Fowler's [CQRS discussion](https://martinfowler.com/bliki/CQRS.html) also explains why the added complexity is inappropriate for many systems.

## State the acknowledgement boundary

“Delivered exactly once” is too vague to assess. It might refer to a producer record entering a broker log, a consumer receiving bytes, a handler running, a database effect committing, or an external service performing an action. A guarantee for one boundary does not automatically extend to the next.

| Boundary | Acknowledgement means | It does not establish |
|---|---|---|
| Publisher to broker | The broker accepted the message under its configured durability rules | A business consumer finished its work |
| Broker to consumer | A delivery was made available to the consumer | The consumer's effect committed |
| Consumer acknowledgement or offset commit | Consumption progress was recorded | An independent external effect happened exactly once |
| Local transaction | Its included writes commit together | Unrelated broker and provider operations share that transaction |

At-most-once processing can lose work when progress is recorded before the effect. At-least-once delivery permits repeated attempts, so the effect must tolerate them or detect duplicates. Even at-least-once claims need assumptions: retention must outlast the outage, storage and replication must survive the specified failures, and retry or recovery must actually continue.

It is also misleading to dismiss all exactly-once semantics as impossible. A system can provide precisely scoped atomic processing guarantees. Kafka transactions can coordinate consumed offsets with produced Kafka records; a database transaction can coordinate a local effect and its receipt. Neither automatically includes a payment API or an email provider. State the supported boundary and failure assumptions instead of using an impossibility slogan or an unrestricted promise.

## Close the producer's dual-write gap

Consider a service that inserts an order and then publishes `OrderCreated`. If it crashes after the insert, the order exists without a published event. Reversing the order merely creates another failure: the event may be visible while the database change rolls back. Two ordinary calls do not become atomic because they appear next to each other in code.

A transactional outbox stores the business change and the event to publish in the same local transaction. A relay later reads committed outbox records and publishes them. Polling and change data capture are two relay approaches. The [transactional-outbox pattern](https://microservices.io/patterns/data/transactional-outbox.html) describes the intended handoff; [Debezium's outbox router](https://debezium.io/documentation/reference/stable/transformations/outbox-event-router.html) documents one CDC implementation and its expected columns and routing behavior.

```mermaid
sequenceDiagram
  participant A as Application
  participant D as Database
  participant R as Relay
  participant B as Broker
  A->>D: Commit domain change and outbox row
  D-->>A: Committed
  R->>D: Read committed pending event
  R->>B: Publish stable event ID
  B-->>R: Acceptance confirmation
  Note over R,D: Crash before progress<br/>is recorded
  R->>D: Record publication progress
  Note over R,B: Recovery can publish<br/>the same event again
```

The outbox closes the atomicity gap between the domain change and the durable publication obligation. It does not remove the gap between the broker accepting an event and the relay recording progress. A relay that crashes in that interval may publish the same event again. Preserve the event ID across retries; generating a new ID on every attempt prevents downstream deduplication from recognizing the repeated fact.

A production relay needs ownership or leasing rules, bounded retry, handling for poison records, and a clear ordering scope. Multiple relay workers can reorder events for the same aggregate unless partitioning or sequencing prevents it. CDC needs retained source logs, connector recovery state, monitored lag, and tested restore procedures. Calling an outbox “lossless under every crash” ignores those operational assumptions.

## Make a consumer's local effect recoverable

The receiver has a corresponding gap. If it applies an effect and then records “processed,” a crash between the two causes a repeated effect on retry. If it writes “processed” first, a crash before the effect can suppress needed work forever. A Redis `SET NX` followed by a handler has that second problem even though setting the key itself is atomic. An expiring key adds another question: can a retry occur after the marker expires?

For local database effects, store a scoped event receipt and the effect in one transaction. A uniqueness constraint prevents two workers from independently creating the same receipt. The [durable-inbox lab](examples/webhook_inbox_lab.py) in [Api Modern Patterns](api-modern-patterns.md) demonstrates this with concurrent workers, rollback, and changed-content conflicts. A check followed by a separate write in an in-memory set is neither durable nor a safe race-control mechanism.

If the effect occurs outside the database, use the target's idempotency mechanism or a durable workflow that can discover an uncertain outcome. Overwriting a row with the latest payment result does not undo a second charge made at a provider. The receipt must be associated with the effect's real identity and scope, not just a convenient local key.

Consumer acknowledgement belongs after the durable processing boundary that the application promises. If processing fails, decide whether to retry, delay, quarantine, or reject the event. A dead-letter queue is an operational workflow, not a magical error handler: someone or something must classify the failure, apply a correction, and control replay without blindly repeating a dangerous action.

## Learn the broker models before comparing products

Kafka organizes topics into ordered partitions. Traditional consumer groups distribute partition ownership so each partition is assigned to one active consumer in that group at a time. Separate groups maintain independent progress and can process the same retained records for different purposes. Ordering is per partition, not global across the topic. A stable key can help route one aggregate's events together, but partitioner configuration, partition-count changes, relay ordering, and application concurrency still matter.

Offsets are positions within a partition. Retention and compaction policies determine what remains available; a topic is not an eternal archive simply because it is a log. A consumer that falls behind retention may be unable to replay the required history. Compaction can retain recent values by key while removing older versions, which is useful for some state-distribution tasks and unsuitable for reconstructing every historical transition without another retained source.

Kafka's idempotent producer suppresses particular duplicate writes caused by producer retries under its protocol. Transactional processing can atomically write output records and consumed offsets to Kafka, with the relevant consumer isolation configuration. Writing into an external database requires coordination between that database effect and consumption progress, or a sink contract that supplies it. These boundaries are described in the [Kafka 4.4 design documentation](https://kafka.apache.org/44/design/design/).

Current Kafka also documents share groups, whose consumers can share records more finely than traditional exclusive partition assignment. The number of share consumers can exceed the partition count, with different acknowledgement and ordering implications. Therefore “parallelism can never exceed partition count” is a statement about the traditional consumer-group model, not every current Kafka consumption API. Choose the consumer model deliberately and verify client and deployment support.

RabbitMQ commonly routes publications through exchanges into queues using bindings. Multiple consumers on one queue compete for work; broadcasting to independently owned consumers typically requires distinct queues with appropriate bindings. A topic exchange's routing patterns are not the same abstraction as a Kafka partitioned topic. RabbitMQ also provides [streams](https://www.rabbitmq.com/docs/streams): persistent replicated logs that support non-destructive reading and replay until data expires. A comparison table saying “RabbitMQ has no replay” omits that supported model.

| Requirement | Questions to investigate |
|---|---|
| Work distribution | Which consumer receives a task, and when can it be reassigned? |
| Independent projections | Can consumers retain independent progress and replay the needed history? |
| Per-entity ordering | What defines the ordering key, and what can reorder retries or parallel work? |
| Durability | Which failures survive under the configured acknowledgement and replication policy? |
| Recovery | What happens after retention expires, a consumer is restored, or a poison message appears? |
| Capacity | How do payload size, acknowledgement settings, partitions/queues, storage, and consumers affect throughput? |

Measure a workload with the chosen configuration. Fixed claims such as “RabbitMQ handles 50,000 messages per second” or “Kafka handles one million” omit hardware, payload, durability, batching, and latency targets. They are not a sound basis for choosing an architecture or estimating its cost.

## Do not confuse RabbitMQ confirms with consumer acknowledgements

Publisher confirms tell a producer about broker acceptance; consumer acknowledgements tell the broker about the consumer's processing boundary. They are independent mechanisms. A successful local `publish()` call or a writable-buffer result is not by itself a publisher confirmation. For important publications, configure the appropriate durable queue or stream behavior and wait for the confirmation semantics the client exposes. Also handle unroutable messages when routing is required; a message that reaches an exchange need not reach the intended queue.

The [RabbitMQ confirmation guide](https://www.rabbitmq.com/docs/confirms) describes the storage and replication boundaries for confirms. A durable queue and a persistent message flag alone do not tell the application whether its particular publication was accepted before a connection failed. An uncertain confirmation can require retry, which means stable message identity and consumer deduplication remain useful.

Prefetch limits outstanding unacknowledged deliveries according to the broker/client configuration. It is not the same thing as an application worker-pool size. The handler might execute serially, concurrently, or spawn uncontrolled tasks. [Consumer documentation](https://www.rabbitmq.com/docs/consumers) distinguishes these concerns; tune prefetch together with actual concurrency and per-message memory use.

Rejecting a message with requeue disabled does not automatically create a durable dead-letter record. Configure the dead-letter exchange and a destination route, and understand the queue type's dead-lettering guarantees. A missing target can discard work; default dead-letter republishing and quorum-queue at-least-once dead-lettering have different safety properties. The [dead-lettering guide](https://www.rabbitmq.com/docs/dlx) describes these conditions. A failed message is recoverable only when the deployed route actually retains it.

For a broker integration, test connection loss before and after confirmation, consumer death before acknowledgement, unavailable dead-letter destinations, poison messages, and shutdown while work is in flight. Reuse connections appropriately and close channels and clients on shutdown. The local Python exercises here demonstrate application-state boundaries; they do not replace those broker-specific tests.

## Event sourcing needs a concurrency rule

For an aggregate, an event sequence determines state through a reducer:

```text
state at version n = fold(apply, initial_state, events 1 through n)
```

A credit account opened at zero, credited with 100 units, debited by 30, credited with 50, and debited by 25 ends at 95. Use explicit integer units and domain rules rather than floating-point amounts with ambiguous currency or scale. The reducer should reject impossible sequences and unsupported event meanings; silently ignoring an unknown event can produce a plausible but incorrect state.

The reducer alone cannot prevent concurrent commands from violating an invariant. Two handlers can both read a balance of 100, each approve a spend of 80, and append two debits. The correct write boundary must check that the stream version still equals the version used to make the decision. One command appends the next event; the other receives a concurrency conflict, reloads state, and reevaluates. After the first spend, the remaining 20 cannot support another spend of 80.

An event store can provide expected-version append semantics; an implementation can also enforce an equivalent compare-and-append transaction. The lab uses a local SQLite write transaction and a unique `(account, sequence)` key. This is deliberately simple, not a claim that serializing every database writer is the most scalable event-store design.

Command idempotency is separate from stream concurrency. A retry of the same command should return its original event/result rather than append another event merely because the caller now has a newer version. Reusing the command ID for different intent should be rejected. The lab stores a command receipt with the event and outbox row, binds the receipt to the account and command content, and checks the receipt before deciding whether an expected version is stale.

## Rebuild projections without repeating side effects

Replaying history should reconstruct state or a read model, not resend every historical email or reissue every external payment. Keep the reducer deterministic and separate from adapters that perform new effects. If replay must consult an external service's current response, the reconstructed historical state can change with time. Store the information needed by the event contract or define a carefully controlled migration instead.

A snapshot records an aggregate state at a known version. Rebuilding can start from that snapshot and apply the suffix after it, reducing the work needed to load a long stream. The snapshot needs a compatible interpretation and version boundary; it is not permission to discard historical events that are still required for audits, new projections, or recovery. Test snapshot-plus-suffix against full replay.

A projection can be rebuilt into a separate store while the old one continues serving reads. Decide how the rebuild catches up, how progress is tracked, and how the switch avoids mixing incompatible versions. Unknown event types, missing sequence numbers, and schema migrations should cause explicit handling instead of silently skipping data. Fowler's [event-sourcing description](https://martinfowler.com/eaaDev/EventSourcing.html) develops replay, temporal queries, and the external-system complications.

Schema compatibility has both structural and semantic dimensions. Renaming `total` to `totalAmount` can break old readers; keeping the same name while changing from cents to dollars can be worse because parsing still succeeds. A registry can check selected schema compatibility rules but cannot prove that business meaning is unchanged. Version schemas deliberately, retain old readers or upcasters where needed, and test the full historical corpus before claiming replay works.

## Run the event-history and outbox laboratory

[event_log_lab.py](examples/event_log_lab.py) contains a pure reducer, expected-version command execution, scoped command receipts, and an outbox relay with an injected publication callback. Its [fourteen tests](examples/test_event_log_lab.py) verify the 95-unit example, replay of an existing command, changed-intent rejection, atomic rollback, concurrent stale spends, invalid amounts, unknown schemas, sequence gaps, snapshot equivalence, publication failures, and duplicated publication after a crash.

Run from the vault root:

```bash
python3 -m unittest discover \
  -s 300-systems/architecture/examples \
  -p 'test_event_log_lab.py' -v
```

The relay test deliberately appends an event to a test list, simulates failure before updating the outbox marker, and retries. The list then contains the same event twice with the same identifier. That is the expected counterexample: the local transaction preserved a publication obligation but did not make the database and transport one atomic system.

The callback is a teaching transport. It does not claim broker durability, publisher confirmation, Kafka transactions, CDC recovery, or distributed ordering. A real adapter must define what returning from `publish` means, preserve event identity, and expose uncertainty. Production relay coordination and retry scheduling are not implemented in this small fixture.

To extend the exercise, build a read projection with its own checkpoint and transaction. Stop it between updating the projection and storing progress, then verify recovery. Next, introduce a new event schema and rebuild from an old snapshot. Treat any repeated external effect or silently changed historical interpretation as a failed design, not an acceptable consequence of replay.

## Coordinate workflows explicitly with sagas

A saga coordinates a sequence of local transactions and compensating actions. Reserving inventory, authorizing payment, and requesting shipment may involve different owners. If a later step fails, the workflow can release inventory or request a refund, but those are new business operations. They are not a database rollback that erases the history or guarantees that an external observer never saw an intermediate state.

Choreography lets participants react to events and emit subsequent events. It can work well for a small, clear collaboration, but dependencies and completion rules can become difficult to see as more participants join. Orchestration gives a durable coordinator explicit steps and state transitions. That improves visibility of the workflow while adding responsibility for the coordinator's availability, recovery, and versioning. The [saga pattern](https://microservices.io/patterns/data/saga.html) describes both approaches.

A credible orchestrator must persist step intent, execution identity, returned resource identifiers, and the progress of compensation. A process-local array of completed steps disappears on restart. There is also a gap between a remote step succeeding and the coordinator recording its success: recovery must query or retry under the same operation identity, not assume the step never happened.

Compensation can fail, require human review, or be impossible after a physical action. A shipment already delivered cannot be made “never delivered” by calling a cancellation endpoint. Define terminal states such as completed, compensating, compensated, and intervention required, and make them visible to operators and clients. Retrying every exception indefinitely is not a workflow policy. [Distributed Transactions 2Pc Saga](distributed-transactions-2pc-saga.md) develops the coordination alternatives in more detail.

## Eventual consistency needs observable progress

Asynchronous projections can lag behind accepted commands. A user who submits an order and immediately reads a projection might not see it yet. Return an accepted-operation identity or version, show an honest pending state, and define how the client observes completion. Read-your-writes can use an authoritative read or wait for a projection to reach a required version, but it needs an actual protocol and timeout behavior.

Synchronous APIs do not automatically guarantee fresh reads either: a request may read a lagging replica or cache. Similarly, an event-driven system does not inevitably remain stale forever; its correctness depends on recovery and progress assumptions. “Eventually” is an operational obligation to detect and resolve stuck processing, not a deadline that the architecture supplies for free.

When incoming work exceeds processing capacity, backlog grows. In a simple steady-load model, an arrival rate of 120 events per second and a completion rate of 100 adds 20 events per second to the backlog. More retention buys time but does not fix an indefinitely overloaded system. Control admission where possible, scale the actual bottleneck, reduce unnecessary work, and define what may be coalesced or shed without corrupting the domain.

Observe end-to-end completion lag, oldest pending work, redelivery pressure, quarantine volume, and consumer progress. Carry correlation and causation identifiers through logs and traces. They help reconstruct relationships but do not guarantee every relevant span was recorded. For long-lived or replayed workflows, trace-link relationships can be more useful than pretending the entire history is one uninterrupted request stack. [Observability](../devops/observability.md) and [Ai Observability Monitoring](../../400-ai-ml/05-production/ai-observability-monitoring.md) explain the diagnostic side.

## Choose the smallest asynchronous boundary that helps

An in-process event handler can decouple modules when process-local delivery is sufficient. It is not a durable publication mechanism: a crash after a database commit can still prevent handlers from running. Awaiting handlers changes error propagation and latency but does not eliminate that crash window. Use a durable outbox when the business obligation must survive restart.

Do not choose a broker simply because a company at a much larger scale uses it. Start with the required ordering, retention, fan-out, isolation, and recovery behavior. Estimate storage and egress, account for the operational burden, and exercise failure paths under realistic load. Add event sourcing only when authoritative history, temporal reconstruction, or domain modeling justifies its additional migration and recovery work.

<details>
<summary>Why can a correct transactional outbox publish one event twice?</summary>

The broker can accept it before the relay records local publication progress. A crash in that gap leaves the relay uncertain. Retrying with the same event ID preserves a fact that the consumer can deduplicate.

</details>

<details>
<summary>Does Kafka's transactional processing make an email send exactly once?</summary>

The Kafka transaction can coordinate Kafka records and offsets. The email provider is outside that transaction unless an additional supported coordination contract includes it. Its operation identity and recovery behavior need their own design.

</details>

<details>
<summary>Two commands read the same balance and both appear valid. What prevents both appending an invalid combined result?</summary>

The write boundary checks the expected aggregate version atomically with append. One succeeds; the other reloads the new state and reevaluates its preconditions. A reducer without concurrency control cannot provide this guarantee.

</details>

<details>
<summary>Is a dead-letter queue evidence that all failed events are safe?</summary>

Only if the deployed dead-letter route and durability policy actually retain them, and a controlled inspection/replay process exists. A missing route or unavailable destination can have different behavior from the intended diagram.

</details>

Continue to [Architecture Distributed Systems](architecture-distributed-systems.md) for consistency and failure models, [Architecture Resilience Patterns](architecture-resilience-patterns.md) for bounded retries and isolation, and [Distributed Transactions 2Pc Saga](distributed-transactions-2pc-saga.md) for coordination across owners. The local tests establish application-state invariants; broker deployment and performance remain separate verification tasks.

## Sources and review scope

The chapter uses Fowler's original explanations for pattern distinctions, Chris Richardson's outbox and saga descriptions for coordination boundaries, the CloudEvents specification for envelope attributes, Debezium's implementation documentation for CDC routing, and Kafka/RabbitMQ maintainer documentation for broker semantics. Sources were inspected locally on 2026-10-28. Unsupported company-scale figures and universal throughput rankings were removed. The runnable examples demonstrate local state and failure schedules; they do not certify an untested broker deployment or external exactly-once effect.
