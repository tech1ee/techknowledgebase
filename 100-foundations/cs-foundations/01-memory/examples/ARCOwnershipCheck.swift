import Foundation
import Darwin

@MainActor
final class Node {
    let id: String
    var next: Node?
    weak var parent: Node?
    var callback: (() -> String?)?
    init(_ id: String) { self.id = id }
}

@MainActor
final class WeakBox<T: AnyObject> {
    weak var value: T?
    init(_ value: T) { self.value = value }
}

@MainActor
final class Borrower {
    unowned let owner: Node
    init(_ owner: Node) { self.owner = owner }
}

@main
struct ARCOwnershipCheck {
    @MainActor
    static func strongCycle() -> (WeakBox<Node>, WeakBox<Node>) {
        let first = Node("cycle-a"), second = Node("cycle-b")
        first.next = second; second.next = first
        return (WeakBox(first), WeakBox(second))
    }
    @MainActor
    static func weakParent() -> (WeakBox<Node>, WeakBox<Node>) {
        let parent = Node("parent"), child = Node("child")
        parent.next = child; child.parent = parent
        return (WeakBox(parent), WeakBox(child))
    }
    @MainActor
    static func closureCycle() -> WeakBox<Node> {
        let owner = Node("closure-owner")
        owner.callback = { owner.id }
        return WeakBox(owner)
    }
    @MainActor
    static func weakCapture() -> (WeakBox<Node>, () -> String?) {
        let owner = Node("weak-owner")
        let callback = { [weak owner] in owner?.id }
        owner.callback = callback
        return (WeakBox(owner), callback)
    }
    @MainActor
    static func main() throws {
        if CommandLine.arguments.contains("--expired-unowned") {
            var noCore = rlimit(rlim_cur: 0, rlim_max: 0)
            guard setrlimit(RLIMIT_CORE, &noCore) == 0 else { exit(3) }
            var owner: Node? = Node("expired")
            let borrower = Borrower(owner!)
            owner = nil
            // Intentional checked-unowned lifetime violation in this child only.
            print(borrower.owner.id)
            fatalError("expected unowned check did not reject access")
        }
        var assertions = [String]()
        func check(_ result: Bool, _ description: String) throws {
            if !result { throw NSError(domain: "ARCOwnershipCheck", code: 1,
                                       userInfo: [NSLocalizedDescriptionKey: description]) }
            assertions.append(description)
        }
        var first: Node? = Node("shared")
        weak let observed = first  // Swift6.3+ (SE-0481); older compilers use weak var.
        var second = first
        first = nil
        try check(observed != nil && second?.id == "shared", "another strong owner retains payload")
        second = nil
        try check(observed == nil, "weak reference clears after final fixture owner is released")

        let (cycleA, cycleB) = strongCycle()
        try check(cycleA.value != nil && cycleB.value != nil, "unreachable strong cycle survives external-owner scope")
        cycleA.value?.next = nil
        try check(cycleA.value == nil && cycleB.value == nil, "breaking owned cycle edge releases both payloads")
        let (parent, child) = weakParent()
        try check(parent.value == nil && child.value == nil, "weak parent edge avoids a strong cycle")

        let closed = closureCycle()
        try check(closed.value != nil, "stored strong-capture closure retains its owner cyclically")
        closed.value?.callback = nil
        try check(closed.value == nil, "explicitly removing stored closure breaks its owner cycle")
        let (weakOwner, weakCallback) = weakCapture()
        try check(weakOwner.value == nil, "weak capture does not keep owner alive")
        try check(weakCallback() == nil, "weak callback handles expired owner")

        var work: (() -> String)?
        let workOwner: WeakBox<Node>
        do {
            let owner = Node("retained-work")
            workOwner = WeakBox(owner)
            work = { owner.id }
        }
        try check(workOwner.value != nil, "external work closure intentionally retains needed owner")
        try check(work?() == "retained-work", "intentional strong capture preserves work input")
        work = nil
        try check(workOwner.value == nil, "releasing external work ends its owner retention")

        var owner: Node? = Node("valid-unowned")
        let borrower = Borrower(owner!)
        let weakOwnerView = WeakBox(owner!)
        try check(borrower.owner.id == "valid-unowned", "checked unowned access works while owner is alive")
        owner = nil
        try check(weakOwnerView.value == nil, "unowned holder does not extend owner payload lifetime")
        // Borrower remains in scope; no access through its expired unowned field.
        withExtendedLifetime(borrower) {}
        let output: [String: Any] = ["checks": assertions.count, "assertions": assertions,
            "scope": "Observed pure Swift class/closure ARC under main-actor confinement. No raw retain-count/header inspection, exact source-line destruction guarantee, Kotlin/ObjC bridge, autorelease pool or performance execution."]
        let data = try JSONSerialization.data(withJSONObject: output, options: [.prettyPrinted, .sortedKeys])
        print(String(decoding: data, as: UTF8.self))
    }
}
