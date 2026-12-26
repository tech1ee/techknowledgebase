---
title: "Memory safety and ownership: what the compiler and runtime establish"
created: 2026-01-04
modified: 2026-10-30
type: deep-dive
area: cs-foundations
confidence: high
reading_time: 28
difficulty: 7
status: published
tags:
  - topic/cs-foundations
  - type/deep-dive
  - level/advanced
related:
  - "[[memory-model-fundamentals]]"
  - "[[garbage-collection-explained]]"
  - "[[reference-counting-arc]]"
prerequisites:
  - "[[memory-model-fundamentals]]"
  - "[[garbage-collection-explained]]"
  - "[[reference-counting-arc]]"
---

# Memory safety and ownership: what the compiler and runtime establish

A program can compile, avoid invalid memory access, and still leak objects, deadlock or reserve the same item twice. Conversely, a safe runtime can stop a program with a bounds or borrowing error instead of allowing memory corruption. Understanding a guarantee requires naming the property, the assumptions behind it and the mechanism enforcing it.

Read [[memory-model-fundamentals]], [[garbage-collection-explained]] and [[reference-counting-arc]] first. This chapter connects their lifetime rules to ownership, borrowing, cleanup and concurrency. The [compiler runner](examples/check_ownership_compilers.py) checks accepted programs, intentionally rejected programs and a separate runtime borrowing panic; those outcomes establish different things.

## Identify the invalid operation

Spatial safety concerns whether an access is within the permitted object or range. Temporal safety concerns whether the target remains alive at the time of access. Initialization, alignment, valid representation and aliasing rules can add obligations beyond simply checking that a numeric address falls inside an allocated region. A raw address is not a complete permission to access an object.

The [Rust undefined-behavior reference](https://doc.rust-lang.org/reference/behavior-considered-undefined.html) includes data races, invalid pointer access and other validity violations. Other discussions treat race freedom separately from spatial and temporal memory safety; state which meaning is intended. In particular, a logical race can occur without the data race that a language forbids.

A bounds failure can disclose information even when no write overwrites a return address. The historical [OpenSSL advisory of April 7, 2014](https://openssl-library.org/news/secadv/20140407.txt) describes Heartbleed as a missing bounds check in TLS heartbeat handling that could reveal process memory. That concrete read-overrun example is more informative than a timeless claim that a fixed percentage of all vulnerabilities has one cause.

The isolated C sanitizer counterexamples in [[memory-model-fundamentals]] demonstrate use-after-free, stack use-after-return and double release. Their undefined behavior is different from the controlled refusal of a checked language operation. A compiler rejection, runtime panic, checked-unowned trap and sanitizer report should not all be described as the same proof of safety.

## Ownership, reclamation and checking can coexist

Tracing GC finds reachable objects; ARC tracks retaining relationships; ownership and borrowing constrain who may use or transfer values. Bounds checks, dynamic borrowing, locks and access rules add other enforcement. These mechanisms are not three mutually exclusive boxes that permanently classify every language.

Rust supports unique ownership as well as `Rc` and `Arc` shared ownership. Swift uses ARC for class instances and also supports noncopyable values and borrowing/consuming parameters. A managed language can use tracing GC while requiring explicit close for files or careful lifetime management at an unsafe foreign boundary. Choose the contract of the actual type and API rather than inferring every property from the language name.

A useful distinction from substructural type systems is whether a value may be used exactly once or at most once. Noncopyable ownership takes an affine-like approach to particular values: transferring ownership prevents continued use of the old owner, while discarding a value is permitted. This does not establish that an entire language is one small formal calculus. Jean-Yves Girard's *Linear logic* is a theoretical root; its [1987 bibliographic record](https://api.crossref.org/works/10.1016/0304-3975%2887%2990045-4) is verified here, rather than a claim that the complete proof was reviewed.

## Moves transfer ownership; borrows preserve a relationship

Moving a Rust `String` transfers its owning value to another binding. It does not necessarily copy every byte of its backing allocation. Types implementing `Copy` have a different contract, so “assignment always moves everything” is also too broad. The [Rust ownership chapter](https://doc.rust-lang.org/book/ch04-01-what-is-ownership.html) develops the distinction.

A borrow lets an operation use a value without taking its ownership. The borrowing relationship must remain valid for its uses. Shared references and exclusive mutable references impose different access constraints, but the constraints apply to relevant overlapping places and lifetimes, not a universal ban on two mutable operations anywhere in a program.

```rust
fn main() {
    let mut name = String::from("Ada");
    let view = &name;
    assert_eq!(view.len(), 3);
    // No later use of view: its shared borrow need not last to this brace.
    name.push('!');
    assert_eq!(name, "Ada!");
}
```

The compiler accepts the mutation because the earlier shared borrow has no remaining uses at that point. This is more precise than equating every loan with the entire lexical block. By contrast, the rejected `alias.rs` fixture creates two overlapping mutable borrows and uses both afterward; the runner requires the relevant `E0499` diagnostic. [References and borrowing](https://doc.rust-lang.org/book/ch04-02-references-and-borrowing.html) explains these rules and the compiler's role.

Two disjoint mutable slices can also be valid. The accepted fixture splits a caller-owned array with `split_at_mut`, then lends each half to a different scoped worker. Each worker changes only its own half, and the scope waits before the caller uses the complete array again. This combines disjoint access with a lifetime-preserving thread API; it does not require copying the array into a separate heap object for each worker.

## Lifetime annotations do not prolong storage

A lifetime parameter expresses a relationship the compiler must validate. It does not keep an allocation alive, allocate replacement storage or make a local borrow static. This deliberately rejected example is included in the runner:

```rust
fn invalid<'a>() -> &'a str {
    let local = String::from("temporary");
    &local // E0515: returned borrow would refer to a destroyed local owner.
}
fn main() {
    let _view = invalid();
}
```

Returning an owned `String` can transfer ownership of the allocation to the caller; returning a borrow needs a valid owner that outlives the permitted use. Naming an arbitrary `'a` cannot turn the second operation into the first. The [lifetime chapter](https://doc.rust-lang.org/book/ch10-03-lifetime-syntax.html) explains annotations as constraints on relationships.

The rejected `thread_borrow.rs` makes another API boundary visible. An ordinary spawned thread receives a borrowed view into a local `String`. Even though the example later joins, `thread::spawn`'s required lifetime is not changed by that later call. A `move` closure captures the reference value; it does not automatically move the referenced owner or extend that owner's lifetime. The runner checks `E0597` for this case.

The accepted [scoped-thread API](https://doc.rust-lang.org/std/thread/fn.scope.html) supplies a different contract: its scoped threads are joined before the scope returns. That allows suitable borrows of caller-owned data. The lab demonstrates this distinction with two workers and disjoint array slices. Memory allocated in a caller's automatic storage can be shared safely when the lifetime and access rules are established.

```mermaid
flowchart LR
    A["Caller owns an array"] --> B["Split into disjoint mutable views"]
    B --> C["Scoped worker uses left view"]
    B --> D["Scoped worker uses right view"]
    C --> E["Scope joins workers before returning"]
    D --> E
    E --> F["Caller uses complete array again"]
```

The borrow checker is conservative about what an API and program structure establish. A rejected program can require a different representation, shorter borrow or API rather than being inherently impossible. Reaching for raw pointers merely to silence the compiler trades a checked relationship for obligations the programmer must then prove.

## Some borrowing rules are enforced at runtime

Interior-mutability types permit selected mutation through interfaces that do not use ordinary exclusive reference syntax at every call site. Their contracts supply the missing enforcement. `RefCell` checks borrowing dynamically within its supported use; it does not turn arbitrary shared cross-thread mutation into safe concurrent access.

The fixture holds a `RefCell` shared-borrow guard and verifies that `try_borrow_mut` reports a conflict. After dropping the guard, mutation succeeds. A separate child deliberately calls `borrow_mut` during the conflict and panics with the expected borrowing error. This is a safe runtime refusal, not an out-of-bounds or use-after-free operation. See the [`RefCell` contract](https://doc.rust-lang.org/std/cell/struct.RefCell.html).

Shared ownership is another independent choice. The accepted program clones an `Rc`, observes its public strong-count API, drops the clone, and verifies that its weak handle cannot revive the released payload. [`Rc`](https://doc.rust-lang.org/std/rc/struct.Rc.html) supplies shared ownership with its documented single-thread restrictions; it does not eliminate every strong cycle.

For cross-thread ownership, `Arc` uses atomic reference-count machinery, while the wrapped value still needs its own access safety. The fixture uses `Arc<Mutex<Vec<_>>>` so joined workers retain the data and coordinate mutation. Its counterexample `Arc<RefCell<_>>` is rejected because the required `Sync` condition is not satisfied. Atomic ownership bookkeeping does not make every payload type thread-safe. The [`Arc` documentation](https://doc.rust-lang.org/std/sync/struct.Arc.html) explains the conditional `Send`/`Sync` relationships.

The runner also rejects sending a plain `Rc` into an ordinary spawned thread. Both examples use `E0277`, but the recorded diagnostic must mention the relevant type and trait relationship, rather than merely showing that some unrelated compilation step failed.

## Scoped cleanup is a protocol, not universal leak freedom

RAII couples a resource with an owning object's cleanup behavior. On the relevant normal scope-exit or unwinding path, destruction releases what that object owns. The Rust fixture uses a `Drop` guard and observes one cleanup event after its scope ends. That is a useful local lifecycle property; it does not validate every borrowed reference or every process-termination path.

Safe Rust also permits `mem::forget`, which takes an owned value without running its destructor. The lab deliberately forgets one tiny guard and confirms that its cleanup counter remains zero and its ownership remains retained until the child exits. This is a counterexample to “memory safe means leak free” and to assuming that every destructor must run. The [forget documentation](https://doc.rust-lang.org/std/mem/fn.forget.html) explains why this operation is safe under Rust's guarantees.

The intentional retained allocation holds only in-process memory; it is not a forgotten file, service lease or lock in a shared system. For real resources, specify transfer, release, failure and cancellation behavior explicitly. A destructor alone does not establish a complete shutdown protocol for every use of its type. [[os-synchronization]] and [[os-io-devices]] show why joins, drain and buffer release are separate milestones.

## Swift combines ARC, noncopyable values and isolation

Swift class ARC and noncopyable value ownership address different relationships. A `~Copyable` value cannot be freely duplicated through the default copyable contract. A borrowing parameter uses it without taking ownership; a consuming parameter takes its value for the operation. The native Swift fixture exercises this minimal sequence:

```swift
struct Ticket: ~Copyable { let id: Int }
func inspect(_ ticket: borrowing Ticket) -> Int { ticket.id }
func finish(_ ticket: consuming Ticket) -> Int { ticket.id }
@main
struct Demo {
    static func main() {
        let ticket = Ticket(id: 7)
        precondition(inspect(ticket) == 7)
        let result = finish(ticket)
        precondition(result == 7)
    }
}
```

The rejected Swift fixture tries to read `ticket.id` after consuming the whole value; the compiler reports use after consume. [SE-0390](https://raw.githubusercontent.com/swiftlang/swift-evolution/main/proposals/0390-noncopyable-structs-and-enums.md) and [SE-0377](https://raw.githubusercontent.com/swiftlang/swift-evolution/main/proposals/0377-parameter-ownership-modifiers.md) provide the authored language design. These mechanisms complement ARC rather than declaring every Swift object uniquely owned or every value stack allocated.

Concurrency checking supplies another layer. In Swift 6 language mode, the runner rejects direct mutation of actor-isolated state from a nonisolated function. The accepted program accesses actor state through its permitted methods. The [Swift concurrency guide](https://raw.githubusercontent.com/swiftlang/swift-book/main/TSPL.docc/LanguageGuide/Concurrency.md) explains actors and isolation; [[reference-counting-arc]] explains why reference retention alone does not synchronize arbitrary fields.

Actor isolation still does not make an entire suspending method one indivisible transaction. In the controlled stock example, two calls each observe one remaining item, then suspend at a gate. Releasing both lets them each reserve from their earlier observation, producing two acceptances and a remaining count of −1. The actor-isolated field accesses remain serialized, while the logical invariant is wrong despite that isolation.

```mermaid
flowchart LR
    subgraph Flawed["Suspension splits the logical operation"]
        A["Remaining = 1"] --> B["Call A checks, then awaits"]
        B --> C["Call B checks same availability, then awaits"]
        C --> D["Gate resumes both calls"]
        D --> E["Both use stale checks: remaining = -1"]
    end
    subgraph Correct["Check and transition stay together"]
        F["Correct actor method"] --> G["Check and decrement without suspension"]
        G --> H["One acceptance; remaining = 0"]
    end
```

The corrected method checks and decrements without an intervening suspension. Two concurrent callers then produce exactly one acceptance and leave zero remaining. If a real workflow must suspend, it needs a reservation, version check or other explicit protocol for the state it releases and later resumes. Actor memory safety and business-state correctness are distinct properties that can both be tested.

## Safe interfaces still depend on unsafe and foreign contracts

Unsafe mechanisms permit operations that need additional proof obligations; they do not grant permission to violate the language's memory rules. Rust's reference lists undefined behaviors and notes complexity in aliasing rules. A safe wrapper around an unsound unsafe implementation can invalidate assumptions its callers rely on, so “my function uses no unsafe keyword” is not an audit of the entire dependency graph.

Foreign calls must agree on representation, alignment, pointer validity, initialization, ownership and callback lifetime. A correctly typed managed wrapper can still refer to an expired foreign buffer. A long-lived foreign registration can retain an object after the application believes it has stopped. Continue through [[abi-calling-conventions]], [[ffi-foreign-function-interface]] and [[memory-layout-marshalling]] to study these boundaries.

Kotlin/Native's current shared heap and tracing GC do not impose the old mandatory freezing model. The new manager became the default in 1.7.20 and legacy support was removed in 1.9.20; the [migration guide](https://kotlinlang.org/docs/native-migration-guide.html) supplies those version boundaries. Sharing an object still requires correct synchronization for mutable state, as the [current Native memory documentation](https://kotlinlang.org/docs/native-memory-manager.html) and [[os-synchronization]] make clear.

Kotlin `val`, coroutine syntax and a platform-specific collector are not substitutes for one another. A read-only binding can refer to mutable data; a suspension can permit another operation to change state; a collector preserves lifetime under its own roots rather than proving an application transaction. For KMP, test the concrete export, callback, task and ownership path on relevant targets rather than assuming one shared source file erases every platform contract.

## Read the evidence at the right level

The combined runner uses the installed ARM64 macOS Rust toolchain and Xcode Swift; the retained language sources can also be checked separately with matching compilers. From this chapter's directory:

```bash
python3 examples/check_ownership_compilers.py
```

The accepted Rust program makes thirteen observations covering moves, shared/exclusive borrows, disjoint scoped workers, dynamic borrowing, shared counts, weak expiration, synchronized cross-thread mutation, normal cleanup and deliberate forgetting. Six Rust files are intentionally rejected with checked error codes and relevant diagnostic text: moved use, mutable aliasing, escaped local, `Rc` transfer, `Arc<RefCell<_>>` transfer and an ordinary spawned borrowed thread.

The Swift program makes six observations for borrowing/consuming and the flawed/corrected actor schedules. Two separate files are rejected for consumed-value reuse and actor-isolation violation. The independent `RefCell` child produces an expected runtime panic. These outcomes do not become additional Python unit cases or a proof of every program in either language. The [execution record](../../../900-system/_audits/ownership-checks-2026-10-30.json) retains exact compiler outputs and classifications.

The local compiler is Rust 1.95.0 with edition 2024; the retrieved standard-library pages identify Rust 1.99.1, and the current book states its own minimum-version assumptions. These exercises use established interfaces and are compiled against the recorded local toolchain. Swift 6.4 runs in Swift 6 language mode. No toolchain download or global compiler change is part of the runner. Owned workers finish, child processes exit and temporary artifacts are removed; the small intentionally forgotten allocation lasts only until its owned process exits.

For deeper study, Steve Klabnik, Carol Nichols and Chris Krycho's [official Rust book](https://doc.rust-lang.org/book/) connects ownership, references, lifetimes and concurrency through the Rust community's current text. Read those chapters alongside the concrete compiler cases, then use the type-system and interop sections of [[cs-foundations-overview]] to explain what the language is establishing and what the surrounding system still has to preserve.
