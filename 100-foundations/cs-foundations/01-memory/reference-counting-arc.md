---
title: "Reference counting and ARC: ownership, cycles and closure lifetime"
created: 2026-01-04
modified: 2026-10-30
type: deep-dive
area: cs-foundations
confidence: high
reading_time: 24
difficulty: 5
status: published
tags:
  - topic/cs-foundations
  - type/deep-dive
  - level/intermediate
related:
  - "[[memory-model-fundamentals]]"
  - "[[garbage-collection-explained]]"
prerequisites:
  - "[[memory-model-fundamentals]]"
---

# Reference counting and ARC: ownership, cycles and closure lifetime

A screen stores a callback, and the callback strongly captures the screen. Closing the UI removes the external owner, but the screen and callback still retain each other. Changing every capture to weak is not a complete design: another callback may be the only owner keeping a necessary operation alive until it finishes. The right question is which relationship owns the work and which relationship merely observes it.

Read [[memory-model-fundamentals]] for object lifetime and [[garbage-collection-explained]] for reachability. This chapter follows strong, weak and unowned relationships through actual Swift examples, then connects their ownership to Kotlin/Native interop and explicit resource cleanup. The [complete native program](examples/ARCOwnershipCheck.swift) defines the `Node`, `WeakBox` and `Borrower` types used by the excerpts.

## Count retaining relationships, not every pointer-shaped value

In a simple reference-counting model, strong ownership contributes to an object's retention. Releasing the last strong owner allows the runtime to end the object's lifetime and release what it owns. Weak and unowned relationships have different contracts; counting every address-looking variable as one identical reference loses those distinctions.

ARC automates ownership operations according to the language and compiler's rules. It still needs runtime support for object allocation, reference-count changes, weak access and destruction. “The compiler inserts retain/release” does not mean the entire mechanism happens at compile time, or that every source assignment corresponds to one visible increment and decrement. Optimizers can eliminate, combine or move operations while preserving the required behavior. The [Swift ARC guide](https://raw.githubusercontent.com/swiftlang/swift-book/main/TSPL.docc/LanguageGuide/AutomaticReferenceCounting.md) explains the language model; Clang's [Objective-C ARC specification](https://clang.llvm.org/docs/AutomaticReferenceCounting.html) documents a related but distinct compiler/runtime contract.

The naive count-peeling model in the GC chapter demonstrates the key cycle problem. In A→B→A, each object retains an incoming strong owner even after every external root disappears. Local zero-count reclamation alone does not discover the unreachable cycle. That is a limitation of the declared algorithm, not proof that no reference-counted runtime can add cycle handling or other techniques.

A release can also trigger a cascade through owned objects. Destructors can execute application work, and reference bookkeeping, allocation and synchronization have costs. ARC therefore does not provide a universal pause-free latency or fixed performance advantage over tracing. Evaluate a particular runtime and ownership graph rather than assigning a percentage to a language label.

## Strong ownership preserves required lifetime

Here is the first sequence from the lab's main-actor context, using its `Node` type:

```swift
var first: Node? = Node("shared")
weak let observed = first  // Swift 6.3+; older compilers use weak var.
var second = first
first = nil
precondition(observed != nil && second?.id == "shared")
second = nil
precondition(observed == nil)
```

The first reassignment removes one strong owner; `second` still retains the payload. After the fixture removes the final owner, its weak view observes absence. These checks establish the behavior of the recorded program and compiler. They do not expose an exact retain count or require every runtime to destroy every object at a particular source brace.

Local scopes, temporary values, optimizer decisions and bridging can influence when a strong relationship ends. If code needs a particular lifetime to span an operation, express that requirement through an ownership API or a construct such as the lab's `withExtendedLifetime`, rather than relying on where a variable happens to appear in a debugger. Object lifetime, lexical scope and external-resource completion remain distinct.

Swift 6.3's [SE-0481](https://raw.githubusercontent.com/swiftlang/swift-evolution/main/proposals/0481-weak-let.md) adds `weak let` and addresses immutable weak captures. A constant weak binding still does not own its target, and its observable referent can become absent. Older explanations that weak references must always be declared with `var` need a compiler-version qualification. The fixture compiles this declaration under Swift 6.4; the proposal describes its language and feature details.

## Weak and unowned encode different lifetime promises

A weak relationship observes a class instance without retaining it. Reading can produce absence, so the caller handles that result. If the operation must use the target for several steps, obtaining a suitable strong local reference can preserve it for those steps. Making the relationship weak does not guarantee that the operation still happens after its owner disappears.

A checked unowned relationship also avoids retaining the target, but using it requires the target's lifetime to remain valid. When that promise is violated, checked unowned access can trap. It does not fall back to the weak-reference missing-target path. `unowned(unsafe)` has a different, unsafe contract and is not the mechanism exercised here.

| Relationship | Retains the target? | Caller obligation |
|---|---|---|
| Strong | Yes, under the ARC ownership contract | Release or transfer ownership when its purpose ends |
| Weak | No | Handle a missing target and preserve lifetime during required use |
| Checked unowned | No | Establish that each access occurs while the target is alive |

Unowned references are not defined simply as “nonoptional weak.” Swift also supports unowned optional references: the application must maintain their validity or set them to `nil`; they are not automatically zeroing weak relationships. The [ARC language guide's unowned sections](https://raw.githubusercontent.com/swiftlang/swift-book/main/TSPL.docc/LanguageGuide/AutomaticReferenceCounting.md) explains the distinction.

For a parent/child or customer/account example, the name of the relationship does not prove its lifetime. A child that can escape into another owner might outlive its parent. A callback currently invoked synchronously might later be stored by a different API. Use unowned only when the actual retention and access protocol establishes the required lifetime; otherwise a checked optional observation is a different and often more appropriate contract.

The native program verifies a valid unowned read while the owner is alive, then verifies that the unowned holder does not keep the payload alive after the explicit owner is removed. Its valid path never reads through the expired field. A separate child deliberately performs that read and is rejected by the Swift runtime; the runner checks the unowned-reference failure marker and reaps the child.

## Break the intended ownership cycle

Consider a parent that owns a child and a child that observes its parent. A strong parent→child edge and weak child→parent edge express that particular ownership. The weak back-reference is justified by the model: removing the owner should permit both payloads to disappear. A peer graph, cache or externally retained child may need another policy.

```mermaid
flowchart LR
    subgraph Intended["Ownership chosen for this parent-child model"]
        E["External owner"] -->|strong| P["Parent"]
        P -->|strong| C["Child"]
        C -.->|weak| P
    end
    subgraph Cycle["Strong cycle after external owner disappears"]
        A["Object A"] -->|strong| B["Object B"]
        B -->|strong| A
    end
```

In the lab's `strongCycle` helper, two nodes strongly own each other and the helper returns only weak views. Both payloads remain after the helper returns. Clearing one owned edge then lets the graph release. The `weakParent` helper instead uses a weak back-reference; after the helper's owners expire, both weak views are absent. The examples identify the ownership difference without reading a private header counter.

Removing one edge is sufficient only when it breaks every remaining strong path retaining the relevant graph. A larger graph can contain several cycles or an independent global owner. Similarly, putting cleanup solely in `deinit` cannot break the ownership that prevents that `deinit` from being reached. An explicit stop, unsubscribe or detach transition may be part of the object's protocol.

## A closure is an object with captured relationships

A closure can retain captured references. When an owner stores that closure, the pair can form a strong cycle. The program's `closureCycle` helper gives the concrete example:

```swift
@MainActor
func makeClosureCycle() -> WeakBox<Node> {
    let owner = Node("closure-owner")
    owner.callback = { owner.id }
    return WeakBox(owner)
}
let view = makeClosureCycle()
precondition(view.value != nil)
view.value?.callback = nil
precondition(view.value == nil)
```

The weak view is not what retains `owner`; the owner→closure→owner path does. Clearing the stored callback changes the owning graph. The [Swift closure guide](https://raw.githubusercontent.com/swiftlang/swift-book/main/TSPL.docc/LanguageGuide/Closures.md) develops escaping closures and captured values; the complete fixture makes the ownership observable.

```mermaid
flowchart LR
    subgraph StrongCycle["Stored callback with strong capture"]
        A["Owner"] -->|stores| B["Callback"]
        B -->|strong capture| A
    end
    subgraph WeakCase["Stored callback with weak capture"]
        C["Owner"] -->|stores| D["Callback"]
        D -.->|weak observation| C
    end
    subgraph Work["Purposeful acyclic work retention"]
        E["External work owner"] --> F["Callback"]
        F -->|strong capture| G["Required input object"]
    end
```

A weak capture changes that edge, but it changes behavior too. The fixture returns a weakly capturing callback after the owner has expired; calling it produces `nil`. That is correct for an observer permitted to do nothing after a screen disappears. It is not automatically correct for an operation whose input must remain alive until the work completes.

The complementary fixture retains a needed node through an externally owned work closure. That node does not itself own the closure, so this graph has no ownership cycle. The work can read its input; releasing the work closure then ends that retention. The distinction is between intentional operation lifetime and an unintended retention path, not a universal preference for weak captures.

For asynchronous work, identify who owns the operation handle and what event releases its captures. A finite callback retained until completion can extend lifetime without creating a permanent cycle. A long-running task that retains its owner may need an independent cancellation or stop owner. Capturing weakly, then promoting to a strong local across a long suspension, also preserves the object during that scope. Draw the actual graph rather than assuming `[weak self]` alone bounds every lifetime.

## Payload lifetime differs from runtime bookkeeping

An expired weak view returning `nil` does not imply every byte of runtime metadata associated with the old reference has vanished. Weak and unowned access need a way to distinguish a live payload from an expired target. The [published Swift reference-count implementation](https://raw.githubusercontent.com/swiftlang/swift/main/stdlib/public/SwiftShims/swift/shims/RefCount.h) describes strong, unowned and weak bookkeeping, inline state and side tables with different lifetime transitions.

This implementation detail corrects the old picture of exactly two counters in every fixed object header. It is not a stable source-language promise about a particular header size or location. The fixture observes payload retention and weak clearing without inspecting private memory layout, and the current upstream source is not claimed to be a byte-for-byte reconstruction of the installed runtime.

Reference lifetime machinery also does not synchronize an object's arbitrary mutable fields. A constant binding, weak reference or successfully retained object can still participate in an application data race. The examples use main-actor confinement to keep the ownership observations separate from a concurrent mutation test. The [Swift memory-safety guide](https://raw.githubusercontent.com/swiftlang/swift-book/main/TSPL.docc/LanguageGuide/MemorySafety.md) describes access conflicts; [[os-synchronization]] explains the wider ordering and invariant problem.

## Kotlin/Native adds a second reclamation system

Kotlin objects on Apple targets remain managed by Kotlin/Native tracing GC, while Swift/Objective-C objects follow ARC. An interop relationship can keep an object alive across that boundary, and releasing a Swift wrapper is not the same event as reclaiming every underlying Kotlin object. Use the actual exported API and ownership rules, rather than inferring them from a pointer's type spelling.

The current [Native ARC integration guide](https://kotlinlang.org/docs/native-arc-integration.html) documents deinitialization behavior depending on how objects enter Kotlin, including main-thread and dedicated-thread cases. Its example of a mixed chain requires two collection cycles because foreign deinitialization occurs after a GC cycle and can make further Kotlin objects reclaimable. That is an explanation of the documented chain, not a law that every bridged object always requires exactly two collections.

A mixed strong cycle can remain retained across Kotlin and Objective-C ownership. Do not assume that tracing the Kotlin portion automatically discovers and releases the foreign ARC cycle. Decide which relationship should observe rather than own, or provide an explicit lifecycle transition that removes the retaining edges. [Objective-C/Swift interop](https://kotlinlang.org/docs/native-objc-interop.html) and the ARC integration guide define the relevant mappings and constraints.

Autorelease pools address deferred releases associated with the relevant Objective-C interop path. Draining a pool does not remove an independent strong cache or cycle, nor does it force every Kotlin object to be reclaimed. The integration guide's loop example is useful when temporary interop objects accumulate; it should not be expanded into a claim that every Swift object in every loop remains alive until the block ends.

Explicit foreign handles add another responsibility. A Kotlin/Native `StableRef` used to pass Kotlin state through a C callback needs an appropriate disposal point after foreign code can no longer use it. Disposing while a callback is still possible can make the handle invalid; never disposing can retain state. See the [C interop guide](https://kotlinlang.org/docs/native-c-interop.html), then connect the handle's release to the operation's real completion or cancellation protocol. The Swift-only native fixture does not execute these Kotlin bridge mechanisms.

## Separate object destruction from required cleanup

Swift `deinit` gives a class a place to release what it owns, but the timing of a necessary business action should not be inferred from an expected last source reference. A retained closure, autoreleased temporary, bridge root or optimizer-preserved lifetime can postpone reaching that state. Use explicit close, cancel, unsubscribe or finish operations when their completion is part of correctness. A deinitializer can provide a cleanup fallback under its supported contract.

The [Swift deinitialization guide](https://raw.githubusercontent.com/swiftlang/swift-book/main/TSPL.docc/LanguageGuide/Deinitialization.md) explains class destruction. For asynchronous work, also define how the caller waits for termination and buffer release; [[os-io-devices]] and [[async-models-overview]] explain why cancellation of an awaiter alone does not establish those events. ARC removes some manual release bookkeeping, but it does not decide when a request should stop, a transaction should commit or a subscription should end.

When investigating a retained screen or service, start from the owners and follow strong paths through callbacks, task handles, caches and foreign wrappers. Distinguish a valid long operation from a cycle or forgotten registration. After a lifecycle transition, inspect whether the expected owning edges are actually gone. Tool views and deinitialization logs are observations to connect to that graph, rather than a substitute for the lifetime contract.

## Run and interpret the native checks

The native runner uses the tested macOS/Xcode Swift 6.4 environment. From this chapter's directory:

```bash
python3 examples/check_arc_ownership.py
```

The Swift 6.4 fixture passes fourteen ownership observations: multiple strong owners, weak clearing, an unreachable strong cycle, a weak parent edge, a stored strong-capture cycle, a weak callback, purposeful external strong capture and valid/expired unowned lifetime. The final expired access is attempted only in a separate expected-failure child and produces the runtime's checked-unowned rejection. The valid process does not access that expired field.

The examples compile with the recorded `-Onone` flags under main-actor confinement. They do not measure retain counts, allocation cost, concurrent field safety, Kotlin/Objective-C bridging or autorelease behavior. One compiler initially warned that an unmodified local weak variable could be `let`; the final example uses the supported Swift 6.3+ form and compiles without warnings. The [verification record](../../../900-system/_audits/arc-checks-2026-10-30.json) retains the exact compiler, observations and source-version correction.

Both owned children terminate, the expected-trap child disables its own core dumps, and the temporary executable is removed. Continue with [[memory-safety-ownership]] for borrowing and release authority, [[kmp-memory-management]] for platform integration, and [[kmp-interop-deep-dive]] when a foreign API participates in the owning graph.
