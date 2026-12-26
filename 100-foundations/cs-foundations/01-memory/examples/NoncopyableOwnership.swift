struct Ticket: ~Copyable { let id: Int }
func inspect(_ ticket: borrowing Ticket) -> Int { ticket.id }
func finish(_ ticket: consuming Ticket) -> Int { ticket.id }

// Fixed two-arrival teaching gate, not a cancellation-safe production barrier.
actor TwoArrivalGate {
    var blocked: [CheckedContinuation<Void, Never>] = []
    var observers: [(Int, CheckedContinuation<Void, Never>)] = []
    func pause() async {
        await withCheckedContinuation { continuation in
            blocked.append(continuation)
            let ready = observers.filter { blocked.count >= $0.0 }
            observers.removeAll { blocked.count >= $0.0 }
            for (_, observer) in ready { observer.resume() }
        }
    }
    func waitFor(_ count: Int) async {
        if blocked.count >= count { return }
        await withCheckedContinuation { observers.append((count, $0)) }
    }
    func release() {
        let pending = blocked
        blocked.removeAll()
        for continuation in pending { continuation.resume() }
    }
}
actor Stock {
    var remaining = 1
    func flawedReserve(_ gate: TwoArrivalGate) async -> Bool {
        let available = remaining > 0
        await gate.pause() // Other jobs can observe the same available item.
        if available { remaining -= 1; return true }
        return false
    }
    func reserve() -> Bool {
        guard remaining > 0 else { return false }
        remaining -= 1 // Check and transition have no intervening suspension.
        return true
    }
    func snapshot() -> Int { remaining }
}
@main
struct NoncopyableOwnership {
    static func main() async {
        let ticket = Ticket(id: 7)
        precondition(inspect(ticket) == 7)
        let result = finish(ticket)
        precondition(result == 7)

        let gate = TwoArrivalGate()
        let flawed = Stock()
        async let first = flawed.flawedReserve(gate)
        async let second = flawed.flawedReserve(gate)
        await gate.waitFor(2)
        await gate.release()
        let flawedResults = await (first, second)
        precondition(flawedResults.0 && flawedResults.1)
        let flawedRemaining = await flawed.snapshot()
        precondition(flawedRemaining == -1) // Defined logical race, not a data race.

        let correct = Stock()
        async let accepted = correct.reserve()
        async let rejected = correct.reserve()
        let results = await (accepted, rejected)
        precondition(results.0 != results.1)
        let remaining = await correct.snapshot()
        precondition(remaining == 0)
        print("{\"checks\":6,\"result\":\"OK\",\"flawed_remaining\":-1,\"correct_remaining\":0}")
    }
}
