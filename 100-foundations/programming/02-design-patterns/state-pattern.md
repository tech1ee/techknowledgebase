---
title: "State: Modeling Valid Transitions and Behavior"
aliases:
  - "State: управление поведением через состояние"
created: 2026-02-19
modified: 2026-11-06
type: concept
tags:
  - topic/programming
  - topic/design-patterns
  - topic/kotlin
  - pattern/behavioral
related:
  - "[[design-patterns-overview]]"
  - "[[strategy-pattern]]"
  - "[[observer-pattern]]"
  - "[[kotlin-oop]]"
  - "[[android-architecture-patterns]]"
  - "[[android-state-management]]"
---

# State: Modeling Valid Transitions and Behavior

A document can be submitted for review while it is a draft, but it should not be published before approval. Modeling this as unrelated Boolean flags (`isDraft`, `isApproved`, `isPublished`) permits contradictory combinations unless every mutation carefully maintains an invariant. A state model gives the alternatives names and makes transition rules visible.

The State design pattern is one way to organize behavior that varies with an object’s internal state: a context delegates an operation to a state object, and state-specific behavior may select the next state. A finite-state machine is a broader model of states, events, and transitions. In Kotlin, a sealed hierarchy plus an exhaustive `when` can represent a finite set of variants, but it does **not** by itself prevent invalid business transitions. The transition function must still encode which events each state accepts.

This distinction matters in UI architecture, workflow code, parsers, protocols, and device control. Choose a state model because the domain has meaningful alternatives and transition rules—not because every `status` property needs a class hierarchy. [[design-patterns-overview]] explains the broader pattern-selection method; compare [[strategy-pattern]] for caller-selected behavior and [[observer-pattern]] for notification contracts.

## Prerequisites and vocabulary

This chapter assumes familiarity with classes, interfaces, and `when` expressions. A **state** is a condition that affects which operations or events are valid. An **event** is an input that may trigger a transition. A **transition function** decides the next state or rejects the input. A **context** is the object that owns or delegates behavior through its current state.

A finite-state machine can be described as `(S, E, δ, s₀)`: a set of states `S`, a set of events `E`, a transition rule `δ`, and an initial state `s₀`. A partial transition rule can reject some state/event pairs; a total rule can represent rejection as an explicit outcome. Final/terminal states are useful in some models, but are not required for every state machine.

Do not confuse this model with the classic object-oriented State pattern. A reducer such as `transition(state, event)` is an explicit state-machine implementation. In the GoF State pattern, a context delegates operations to an object representing its current state. Both organize state-dependent behavior, but they place the transition logic in different locations.

## Why independent flags become difficult

```kotlin
data class DraftFlags(
    val isDraft: Boolean,
    val isUnderReview: Boolean,
    val isApproved: Boolean,
    val isPublished: Boolean,
    val isArchived: Boolean
)

val contradictory = DraftFlags(
    isDraft = true,
    isUnderReview = false,
    isApproved = true,
    isPublished = true,
    isArchived = false
)
```

Five independent Boolean fields admit up to `2⁵` combinations. Most combinations may have no domain meaning, and every method that changes a flag must preserve the same hidden invariant. This calculation does not prove that every flag-based design is wrong; a few genuinely independent facts may be clearer as separate Booleans. It shows why mutually exclusive lifecycle alternatives are usually better represented as one state value.

The compiler cannot infer that `isPublished` implies `isApproved` from the data class above. If that implication matters, make the legal alternatives and the transition rule explicit.

## Kotlin sealed types make alternatives visible

A sealed type restricts its direct subclasses to the module and package where the sealed type is declared. In a `when` **expression**, Kotlin can check that all known cases are covered, so an `else` branch may be unnecessary. A `when` used only as a statement does not have the same exhaustiveness requirement. Exhaustive matching helps when adding a new variant: relevant expressions can surface places that need a new branch.

```kotlin
sealed interface DocumentState {
    data object Draft : DocumentState
    data class Reviewing(val reviewerId: String) : DocumentState
    data object Approved : DocumentState
    data object Published : DocumentState
    data object Archived : DocumentState
}

sealed interface DocumentEvent {
    data class Submit(val reviewerId: String) : DocumentEvent
    data object RequestChanges : DocumentEvent
    data object Approve : DocumentEvent
    data object Publish : DocumentEvent
    data object Archive : DocumentEvent
}
```

The variants make the data each state needs explicit. `Reviewing` carries its reviewer identifier, while the other states have no per-instance data and can be singleton `data object` variants. A sealed hierarchy limits the alternatives known to this source module; it is not a security boundary, persisted schema, or guarantee that a remote message contains a valid event.

## Define transitions as a decision, not as an implication of the type

Here the transition function is pure: for a supplied state and event, it returns either a new state or a rejection. In an application, a caller can persist an accepted result and coordinate side effects separately. The state model itself does not send email, write to a database, or guarantee that a transition is atomic across concurrent requests.

```kotlin
sealed interface TransitionResult {
    data class Applied(val state: DocumentState) : TransitionResult
    data class Rejected(
        val state: DocumentState,
        val event: DocumentEvent
    ) : TransitionResult
}

fun transition(
    state: DocumentState,
    event: DocumentEvent
): TransitionResult = when (state) {
    DocumentState.Draft -> when (event) {
        is DocumentEvent.Submit ->
            TransitionResult.Applied(DocumentState.Reviewing(event.reviewerId))
        else -> TransitionResult.Rejected(state, event)
    }
    is DocumentState.Reviewing -> when (event) {
        DocumentEvent.RequestChanges -> TransitionResult.Applied(DocumentState.Draft)
        DocumentEvent.Approve -> TransitionResult.Applied(DocumentState.Approved)
        else -> TransitionResult.Rejected(state, event)
    }
    DocumentState.Approved -> when (event) {
        DocumentEvent.Publish -> TransitionResult.Applied(DocumentState.Published)
        else -> TransitionResult.Rejected(state, event)
    }
    DocumentState.Published -> when (event) {
        DocumentEvent.Archive -> TransitionResult.Applied(DocumentState.Archived)
        else -> TransitionResult.Rejected(state, event)
    }
    DocumentState.Archived -> TransitionResult.Rejected(state, event)
}
```

The inner `else` branches are intentional: each state accepts only a subset of the sealed event variants, and all other inputs produce a modeled rejection. The outer `when` is exhaustive over the sealed state. Adding a new state requires adding an outer branch. Because these inner matches use `else`, adding a new event will not make the compiler flag every state policy; tests or explicit event-by-event branches are needed to force that review. A type-safe list of events is not the same thing as a valid transition policy.

```mermaid
stateDiagram-v2
    direction LR
    [*] --> Draft
    Draft --> Reviewing: Submit
    Reviewing --> Draft: Request changes
    Reviewing --> Approved: Approve
    Approved --> Published: Publish
    Published --> Archived: Archive
    Archived --> [*]
```

This diagram shows the accepted lifecycle, not every rejected input. A draft receiving `Publish` remains a rejected transition; the absence of an arrow is part of the policy, not an implied automatic transition.

## Test the transition contract

Tests should cover accepted transitions, rejected pairs, and the state retained after rejection. Checking only that “every state can transition somewhere” misses invalid paths and often misses terminal-state behavior.

```kotlin
fun main() {
    val draft = DocumentState.Draft
    val submitted = transition(draft, DocumentEvent.Submit("reviewer-7"))
    check(submitted == TransitionResult.Applied(DocumentState.Reviewing("reviewer-7")))

    val invalidPublish = transition(draft, DocumentEvent.Publish)
    check(invalidPublish == TransitionResult.Rejected(draft, DocumentEvent.Publish))

    val reviewing = DocumentState.Reviewing("reviewer-7")
    check(transition(reviewing, DocumentEvent.RequestChanges) ==
        TransitionResult.Applied(DocumentState.Draft))
    check(transition(reviewing, DocumentEvent.Approve) ==
        TransitionResult.Applied(DocumentState.Approved))

    val published = transition(DocumentState.Approved, DocumentEvent.Publish)
    check(published == TransitionResult.Applied(DocumentState.Published))
    check(transition(DocumentState.Published, DocumentEvent.Archive) ==
        TransitionResult.Applied(DocumentState.Archived))
    check(transition(DocumentState.Archived, DocumentEvent.Submit("late")) ==
        TransitionResult.Rejected(DocumentState.Archived, DocumentEvent.Submit("late")))

    println("Document workflow transition checks passed")
}
```

The companion module [[StateExamples.kt]] contains these same declarations and checks. The example is deliberately in-memory and single-threaded. It establishes the transition table encoded here; it does not test persistence, concurrent updates, authorization, or notification delivery.

In a persistent workflow, two workers may read the same old state and race to write different next states. Use a transaction, version check, compare-and-set, or other storage-level concurrency rule appropriate to the database. If a transition also needs to publish an event, decide how persistence and publication stay consistent—for example, through a transactional outbox. A sealed Kotlin type does not solve distributed consistency.

## How the GoF State pattern differs

A strict State-pattern implementation gives the context a state interface and delegates operations to its current state object. A state object can return the next state, ask the context to change state, or otherwise coordinate the transition. This is useful when behavior per state is substantial and the state variants can own that behavior cleanly.

The reducer example above keeps all transition policy in one function. That is often easier to audit for a small workflow, especially when every event/state pair should be reviewed in one place. The object-oriented form can distribute behavior across state classes, reducing a large conditional but making the full transition graph less visible. Neither arrangement is universally better.

A useful counterexample is a two-state toggle with no state-specific behavior beyond flipping a Boolean. A Boolean is likely clearer than a class per state. At the other extreme, a protocol with nested or orthogonal modes, timeouts, guards, and entry/exit actions may need a statechart or a dedicated workflow model rather than a growing `when` expression.

## State is not Strategy, and UI state is not automatically the GoF pattern

| Question | State | Strategy |
|---|---|---|
| Why does behavior vary? | The context is in a domain state, and events or operations change which behavior is valid. | A caller or owner selects a policy/algorithm for a task. |
| Who usually chooses the next behavior? | The state machine/context or an explicit transition function. | The client, configuration, or composition code. |
| Example | A document cannot publish before approval. | A caller chooses one sorting, retry, or pricing algorithm. |
| Useful question | Which state/event pairs are allowed, rejected, or terminal? | Which interchangeable algorithm should be used here? |

These patterns can share an interface shape, and some designs combine them. The distinction is about intent and ownership, not a guaranteed UML shape. See [[strategy-pattern]] for caller-selected policies.

Android UI code also models state with sealed types, such as loading, content, and error variants. This is a representation technique used within a UI architecture; it is not automatically an implementation of the GoF State pattern. Android’s architecture guidance recommends exposing UI state and handling user actions in a unidirectional flow. That advice concerns architecture and observable state flow, not a rule that every UI model must be sealed.

```mermaid
flowchart LR
    Current[Current state] --> Reducer[Transition function]
    Event[Incoming event] --> Reducer
    Reducer -->|accepted next state| Persist[Validate and persist]
    Reducer -->|rejected pair| Reject[Return rejection]
    Persist --> Effects[Schedule side effects]
    Effects --> Notify[Notify observers or UI]
```

This separation makes failure boundaries visible. If persistence fails, the application should not report the new state as committed. If notification fails after persistence, the application needs a retry or reconciliation policy. Do not hide either effect inside a state constructor and assume the transition is atomic.

## Common mistakes and counterexamples

- **Treating sealed classes as transition validation.** They enumerate variants; your transition logic still needs to reject illegal pairs.
- **Keeping duplicate state sources.** A `status` enum plus several independently mutable flags can drift apart. Prefer one source of truth or derive secondary values from it.
- **Throwing exceptions for expected user actions.** A rejected transition may be ordinary input; represent it as a result when callers are expected to handle it.
- **Accepting every event in every state.** Exhaustive `when` over current variants does not mean every pair should transition. Test rejection paths explicitly.
- **Sending external effects before the state is safely committed.** Persistence and event delivery need a transaction or retry design appropriate to the system.
- **Using a class per trivial mode.** If the behavior is just a Boolean toggle, class delegation may add more navigation than useful separation.
- **Calling UI state a GoF State pattern.** A sealed `UiState` may simply model data alternatives; it need not delegate behavior to state objects.
- **Claiming State and Strategy have the same structure in every implementation.** They may look alike, but the selection and transition responsibility differ.

## Exercises

1. Add a `Withdraw` event that is valid only for `Reviewing`. Add tests for every state receiving `Withdraw`, including the expected rejection cases.
2. Add a `Rejected` state with a reason. Decide whether requesting changes returns to `Draft` or creates a new draft revision; encode that domain choice.
3. Add an `Expired` terminal state. Which timer or owner is allowed to produce the event, and how do duplicate expiration events behave?
4. Run two concurrent updates from the same persisted version. Design a storage-level rule that prevents both transitions from appearing committed.
5. The UI displays both the state and a “last updated” time. Which is domain state, which is presentation state, and how are duplicates avoided?
6. Replace the workflow `when` function with state objects. Which transitions become easier to encapsulate, and which become harder to inspect as a complete graph?

## Review questions

1. Which states and events exist, and what is the initial state?
2. Is the transition map total or partial? How is rejection represented?
3. Which invariants are guaranteed by the type, and which are guaranteed only by transition code or persistence?
4. Who owns the state, and what happens if two workers update it concurrently?
5. Are side effects performed before or after the accepted transition is committed?
6. Is the design a GoF State pattern, an explicit reducer/FSM, a UI state model, or a combination?
7. Would an enum, Boolean, plain function, or data table be simpler for this behavior?

## Key ideas

- A state machine models states, events and allowed transitions. State-dependent behavior does not require a class for every state.
- Kotlin sealed types support a closed set of variants within their language/module rules; exhaustive `when` helps find unhandled cases.
- The compiler checks variant coverage, not your business transition rules. A state/event pair may still need explicit rejection.
- The GoF State pattern delegates to state objects; an explicit reducer keeps transition logic centralized. Choose based on where policy is clearest.
- Strategy varies behavior chosen by a caller; State varies behavior according to an object’s state. The difference is intent and ownership.
- Persistence races, authorization, transactional side effects, and cross-process coordination remain application/storage concerns.

## Further reading in this vault

- [[design-patterns-overview]] — locate State among behavioral patterns and compare neighboring intents.
- [[strategy-pattern]] — caller-selected interchangeable policy.
- [[observer-pattern]] — publish changes without conflating notification with transition rules.
- [[android-architecture-patterns]] and [[android-state-management]] — UI state, state holders, and lifecycle decisions.
- [[kotlin-oop]] — interfaces, sealed types, and Kotlin object declarations.

## References

### Official Kotlin and Android documentation

- Kotlin documentation: [Sealed classes and interfaces](https://kotlinlang.org/docs/sealed-classes.html) explains restricted inheritance and sealed subtype matching.
- Kotlin documentation: [Control flow: `when`](https://kotlinlang.org/docs/control-flow.html#when-expressions-and-statements) explains expression exhaustiveness and the difference from statement usage.
- Kotlin documentation: [Object declarations and data objects](https://kotlinlang.org/docs/object-declarations.html#data-objects) describes singleton-shaped data object variants.
- Kotlin documentation: [Enum classes](https://kotlinlang.org/docs/enum-classes.html) helps distinguish same-shaped finite options from variants carrying different data.
- Android Developers: [UI layer](https://developer.android.com/topic/architecture/ui-layer) and [architecture recommendations](https://developer.android.com/topic/architecture/recommendations) describe UI state and unidirectional data flow. They are Android architecture guidance, not evidence that sealed UI models are the GoF State pattern.

### Further reading

- Gamma, Helm, Johnson, and Vlissides, *Design Patterns: Elements of Reusable Object-Oriented Software* (1994), for the GoF State pattern; the book text was not retrieved for this review.
- Harel, “Statecharts: A Visual Formalism for Complex Systems” (1987), for hierarchical and orthogonal state-machine notation; the paper text was not retrieved here.

*Technical and editorial review: 2026-11-06.*
