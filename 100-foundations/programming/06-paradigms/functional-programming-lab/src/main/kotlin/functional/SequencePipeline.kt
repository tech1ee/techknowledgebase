package functional

fun firstThreeLongLabels(labels: Iterable<String>, minLength: Int): List<String> =
    labels.asSequence()
        .map(String::trim)
        .filter { it.length >= minLength }
        .take(3)
        .toList()

fun fibonacci(): Sequence<Long> = sequence {
    var a = 0L
    var b = 1L
    while (true) {
        yield(a)
        val next = a + b
        a = b
        b = next
    }
}
