sealed interface Result {
    data object Found : Result
    data object Missing : Result
}
fun describe(value: Result): String = when (value) { Result.Found -> "found" }
