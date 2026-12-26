package problemsolving

// This version measures UTF-16 code units on Kotlin/JVM.
fun longestUniqueUnits(text: String): Int {
    val seen = mutableSetOf<Char>()
    var left = 0
    var best = 0
    for (right in text.indices) {
        while (text[right] in seen) {
            seen.remove(text[left])
            left++
        }
        seen.add(text[right])
        best = maxOf(best, right - left + 1)
    }
    return best
}

// JVM adapter: codePoints() decodes supplementary characters before the window.
fun longestUniqueCodePoints(text: String): Int {
    val points = text.codePoints().toArray()
    val seen = mutableSetOf<Int>()
    var left = 0
    var best = 0
    for (right in points.indices) {
        while (points[right] in seen) {
            seen.remove(points[left])
            left++
        }
        seen.add(points[right])
        best = maxOf(best, right - left + 1)
    }
    return best
}

fun main() {
    val samples = listOf("" to 0, "a" to 1, "aaaa" to 1, "abcd" to 4,
        "abcabcbb" to 3, "abba" to 2, "tmmzuxt" to 5,
        "😀a😀" to 2, "e\u0301e\u0301" to 2, "ée\u0301" to 3)
    var checks = 0
    for ((text, expected) in samples) {
        check(longestUniqueCodePoints(text) == expected)
        checks++
    }
    check(longestUniqueUnits("😀a😀") == 3); checks++
    check(longestUniqueUnits("abba") == 2); checks++
    check("😀a😀".length == 5); checks++
    check("😀a😀".codePointCount(0, "😀a😀".length) == 3); checks++
    println("{\"named_Kotlin_conditions\":$checks}")
}
