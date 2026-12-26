actor Counter { var value = 0 }
func invalid(_ counter: Counter) {
    counter.value += 1 // Strict concurrency rejects mutation outside actor isolation.
}
@main struct ActorIsolation {
    static func main() {}
}
