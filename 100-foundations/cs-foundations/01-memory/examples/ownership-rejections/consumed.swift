struct Ticket: ~Copyable { let id: Int }
func finish(_ ticket: consuming Ticket) -> Int { ticket.id }
@main
struct Consumed {
    static func main() {
        let ticket = Ticket(id: 7)
        print(finish(ticket))
        print(ticket.id) // Checked use after consuming whole noncopyable value.
    }
}
