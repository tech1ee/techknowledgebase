package functional

infix fun <A, B, C> ((A) -> B).then(next: (B) -> C): (A) -> C =
    { value -> next(this(value)) }

fun <A, B, C> curry(function: (A, B) -> C): (A) -> (B) -> C =
    { first -> { second -> function(first, second) } }

fun startsWith(prefix: String, text: String): Boolean = text.startsWith(prefix)

fun normalizeUsingComposition(raw: String): String {
    val trim: (String) -> String = { it.trim() }
    val lowercase: (String) -> String = { it.lowercase() }
    return (trim then lowercase)(raw)
}

fun startsWithPrefix(prefix: String): (String) -> Boolean =
    curry(::startsWith)(prefix)

fun arithmeticCompositionFromThree(): Int {
    val addOne: (Int) -> Int = { it + 1 }
    val double: (Int) -> Int = { it * 2 }
    val square: (Int) -> Int = { it * it }
    return (addOne then double then square)(3)
}
