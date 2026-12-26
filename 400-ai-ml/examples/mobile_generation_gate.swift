// Swift 6: deterministic lifecycle checks, no model or network calls.
import Foundation

actor GenerationGate {
    enum Phase: String, Sendable { case unavailable, idle, generating, completed, failed }
    struct Snapshot: Sendable {
        let phase: Phase
        let text: String
    }
    enum GateError: Error { case unavailable }
    private var available = false
    private var current: UUID?
    private var phase: Phase = .unavailable
    private var text = ""

    func setAvailable(_ value: Bool) {
        available = value
        if !value { current = nil; text = ""; phase = .unavailable }
        else if phase == .unavailable { phase = .idle }
    }

    func begin() throws -> UUID {
        guard available else { throw GateError.unavailable }
        let ticket = UUID()
        current = ticket
        text = ""
        phase = .generating
        return ticket
    }

    @discardableResult
    func receive(snapshot: String, ticket: UUID) -> Bool {
        guard current == ticket && phase == .generating else { return false }
        // This input contract is a cumulative snapshot, not a token delta.
        text = snapshot
        return true
    }

    @discardableResult
    func finish(ticket: UUID) -> Bool {
        guard current == ticket && phase == .generating else { return false }
        current = nil
        phase = .completed
        return true
    }

    func cancel() {
        current = nil
        text = ""
        phase = available ? .idle : .unavailable
    }

    @discardableResult
    func fail(ticket: UUID) -> Bool {
        guard current == ticket else { return false }
        current = nil
        text = ""
        phase = .failed
        return true
    }

    func state() -> Snapshot { Snapshot(phase: phase, text: text) }
}

@main
struct Checks {
    static func require(_ value: Bool, _ message: String) {
        precondition(value, message)
    }
    static func main() async throws {
        let gate = GenerationGate()
        do {
            _ = try await gate.begin()
            preconditionFailure("unavailable model admitted")
        } catch GenerationGate.GateError.unavailable { }
        await gate.setAvailable(true)
        let old = try await gate.begin()
        require(await gate.receive(snapshot: "old partial", ticket: old), "initial update")
        let fresh = try await gate.begin()
        require(!(await gate.receive(snapshot: "late old output", ticket: old)), "stale output accepted")
        require(!(await gate.finish(ticket: old)), "stale completion accepted")
        require(!(await gate.fail(ticket: old)), "stale failure accepted")
        require(await gate.receive(snapshot: "Hello", ticket: fresh), "new output rejected")
        require(await gate.receive(snapshot: "Hello world", ticket: fresh), "new snapshot rejected")
        require(await gate.state().text == "Hello world", "snapshots were appended")
        require(await gate.finish(ticket: fresh), "completion rejected")
        require(!(await gate.receive(snapshot: "late", ticket: fresh)), "post-completion output accepted")
        let cancelled = try await gate.begin()
        await gate.cancel()
        require(!(await gate.receive(snapshot: "late cancelled", ticket: cancelled)), "cancelled output accepted")
        require(await gate.state().phase == .idle, "cancel did not restore idle")
        let lostAvailability = try await gate.begin()
        await gate.setAvailable(false)
        require(!(await gate.finish(ticket: lostAvailability)), "unavailable completion accepted")
        require(await gate.state().phase == .unavailable, "availability not reflected")
        await gate.setAvailable(true)
        let failed = try await gate.begin()
        require(await gate.fail(ticket: failed), "active failure rejected")
        require(await gate.state().phase == .failed, "failure not reflected")
        print("Lifecycle checks passed: availability, supersession, snapshots, completion, cancellation, failure.")
    }
}
