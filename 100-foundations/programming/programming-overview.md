---
title: "Programming foundations: a guide to making changes"
aliases:
  - "Programming Foundations: обзор раздела"
created: 2025-12-22
modified: 2026-11-06
type: overview
status: reviewed
lang: en
tags:
  - topic/programming
  - type/overview
  - level/beginner
---

# Programming foundations: a guide to making changes

Programming practice is easier to learn when its ideas are attached to a real change. Principles, patterns, tests, error handling, paradigms, and tools are not a ladder of rules to memorize. They are different ways to reason about a program: what behavior must remain true, where a decision belongs, how a change can be checked, and what may fail outside the code we control.

This guide follows one small scenario throughout: an application calculates a shipping quote. A product change introduces a second shipping rule for eligible orders. The challenge is not to choose a fashionable pattern. It is to make the rule understandable, protect the behavior customers already rely on, and leave the system easy to change when the actual requirements become clearer.

## Begin with behavior, then find the boundary

Before editing, write down what a quote means. For example: the selected rule receives the destination and the order's relevant properties; it either returns a non-negative amount in a defined currency or a specific rejection such as “destination not served.” Decide where rounding occurs and whether a tax or discount is already included. These details are part of the contract. A class diagram cannot settle them, and a successful compilation cannot prove that two parts of the application agree on them.

Separate facts from decisions. The destination and package dimensions are inputs. Which shipping policy applies is a decision. The carrier's current price is an external fact that may arrive late or fail. Keeping those ideas distinct helps locate responsibilities without immediately creating more classes. The [[oop-fundamentals]] and [[coupling-cohesion]] notes provide vocabulary for ownership and change boundaries; [[error-handling]] examines how expected rejection differs from an unexpected failure.

A common counterexample is to put every condition in a large controller because that is the file already being edited. This is initially direct, but becomes difficult to test when selection, pricing, remote calls, and presentation all change together. The opposite mistake is to split each condition into a class before there are genuinely different rules. A useful boundary localizes a decision that changes for a reason the rest of the system should not need to know about.

## Choose the smallest design that expresses real variation

If the application has two policies selected from order data, a small [[strategy-pattern]] implementation may make the variation explicit: each policy follows the same contract, and a separate decision chooses which policy applies. A focused [[factory-pattern]] can own construction if creating a policy requires configuration or dependencies. Composition can help keep these parts replaceable without forcing them into an inheritance tree; see [[composition-vs-inheritance]].

But Strategy is a counterexample when offered without a problem. If there is one stable formula and no foreseeable variation, a well-named function with a few explicit inputs can be easier to read. An interface with one implementation, a registry that can never change, and several forwarding classes add navigation without giving the system a useful choice. Begin with the direct expression. Introduce a seam when a second real rule, independently changing dependency, or test boundary demonstrates its value.

This is how to use principles such as [[solid-principles]] and [[dry-kiss-yagni]]: as questions, not commands. Does one module have reasons to change independently? Does an abstraction remove duplication that would otherwise drift, or merely hide two lines? Are we implementing a requirement or guessing at a future one? “YAGNI” does not mean ignore a stated requirement; it warns against paying now for optional behavior with no evidence that it will be needed. The best design is contextual: the same extra indirection may be wasteful in a small script and worthwhile at a boundary used by several independently evolving components.

## Make the behavior observable before broadening the design

A useful first test describes the behavior a caller depends on. Given an eligible order and destination, the quote uses the new rule; for an unsupported destination it reports the documented rejection; an existing order still receives the existing rule. Test boundary values such as zero weight and the exact eligibility threshold. Then add lower-level tests only where they explain a calculation or decision that could otherwise be mistaken.

This example is not a claim that one test arrangement fits every codebase. A [[testing-fundamentals]] portfolio starts from the system's risks and feedback cost. A [[tdd-practice]] loop can help when a small observable behavior is known: write a failing example, implement the simplest behavior, then improve the design while keeping the example green. If the requirement is still ambiguous, a test may expose that uncertainty rather than resolve it. For a remote carrier, a unit test of policy selection cannot establish that the real carrier uses the same field names, currency, timeout, or error semantics. That boundary needs an appropriate integration or contract check as well.

A frequent mistake is to mock every collaborator and then conclude that the complete workflow works because isolated tests pass. Such tests can faithfully assert a conversation that no production component actually has. Choose a fake, stub, mock, or real dependency according to the behavior being checked; [[mocking-strategies]] discusses the trade-offs. Tests increase confidence in specified observations. They cannot prove that an unstated rule, a production configuration, or a remote service behaves correctly.

## Treat failures and effects as part of the design

The policy's “not served” result is an expected domain outcome. A DNS failure, timeout, or malformed carrier response is a different kind of event. Decide which layer can recover, which failures should be shown to a caller, and which need operational visibility. Do not report an invented price when the carrier is unavailable merely to make the request appear successful.

Retries need particular care. If requesting a quote is read-only, retrying a transient failure may be safe under the carrier's contract. If a later operation purchases a label, the same retry could create duplicate charges unless the operation supports an idempotency key or another deduplication guarantee. A retry policy is not universally safe just because the error looks temporary. The [[resilience-patterns]] and [[error-handling]] notes cover deadlines, retries, circuit breakers, and failure representation; the operation's semantics determine which mechanism is appropriate.

This is also where paradigms and concurrency enter naturally. A pure function that calculates a local amount is straightforward to test and can be evaluated independently. A remote request has effects, timing, and cancellation. Functional techniques can keep the calculation separate from those effects; concurrent execution may help when independent lookups can safely proceed together. It can also make state races and partial failures harder to reason about. See [[functional-programming]] and [[concurrency-fundamentals]] when the problem involves effects or overlapping work, rather than adopting a paradigm as a goal by itself.

## Use tools to shorten the feedback loop

A compiler or type checker can catch some invalid combinations before a program runs. Tests check selected runtime behavior. A build system decides which inputs and tasks must be processed; dependency resolution selects artifacts; modules define visibility and compilation boundaries. These mechanisms support one another, but they answer different questions. A passing build is not a behavior specification, and a declared type does not prove that a destination is served or that a remote response is trustworthy. The notes on [[type-systems-theory]], [[build-systems-theory]], [[dependency-resolution]], and [[module-systems]] explain those boundaries in detail.

For a small change, keep the feedback loop legible: inspect the existing behavior, make one coherent edit, run the narrow check that covers it, then run broader checks required by the project's build. If the change modifies public behavior or a dependency boundary, expand validation accordingly. The aim is not to run every tool after every keystroke; it is to catch the relevant class of mistake soon enough that its cause remains clear.

## A route through the notes

The companion [[programming-moc]] maps all 29 topic notes in seven groups. For a first pass, read [[oop-fundamentals]], [[clean-code]], [[dry-kiss-yagni]], and [[testing-fundamentals]] while making small changes in code you can run. Then study [[solid-principles]] and [[design-patterns-overview]] alongside one concrete variation; follow it with [[strategy-pattern]] or another pattern only when its intent matches the problem. Practice reading a maintenance signal with [[code-smells]] and making one behavior-preserving change from the [[refactoring-catalog]].

Next, trace how the same change interacts with [[error-handling]] and [[resilience-patterns]]. Study [[functional-programming]] or [[concurrency-fundamentals]] when state, effects, or independent work make those ideas relevant. Finish by exploring the tooling notes as needed for a real project. This is a suggested route, not a schedule or a mastery test: a reader who needs to resolve a dependency conflict can start at [[dependency-resolution]], while a reader debugging a race can begin with [[concurrency-fundamentals]]. Each focused note should supply its own prerequisites and examples.

As you read, keep returning to four questions: What behavior must remain true? Where does this decision belong? What evidence would reveal a regression? Which assumptions cross a runtime, module, network, or organizational boundary? Those questions connect the notes more reliably than memorizing a catalogue. For the larger algorithmic and mathematical foundations, continue to [[cs-fundamentals-overview]]; for architecture-level boundaries, see [[architecture-moc]]. The examples in this collection use Kotlin in places, but that does not make the underlying trade-offs exclusive to object-oriented languages or to Android. Adapt the implementation to the language, runtime, and constraints of the system you are actually changing.

## Further reading

The topic notes include sources close to their specific claims. For wider study, the GoF title is a useful pointer to a named pattern vocabulary, not a checklist for every codebase; Fowler's *Refactoring* discusses changes intended to preserve behavior. Read them alongside concrete code and tests rather than treating any book as proof that one design is universally best.

- Gamma, E., Helm, R., Johnson, R., and Vlissides, J. [*Design Patterns: Elements of Reusable Object-Oriented Software*](https://www.pearson.com/en-us/subject-catalog/p/design-patterns-elements-of-reusable-object-oriented-software/P200000003329). Addison-Wesley, 1994.
- Fowler, M. [*Refactoring: Improving the Design of Existing Code*](https://martinfowler.com/books/refactoring.html), second edition, 2018.
