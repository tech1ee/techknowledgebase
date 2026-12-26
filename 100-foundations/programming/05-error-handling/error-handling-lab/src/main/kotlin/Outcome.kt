// src/main/kotlin/Outcome.kt
sealed interface Outcome<out Value, out Failure> {
    data class Success<Value>(val value: Value) : Outcome<Value, Nothing>
    data class Rejected<Failure>(val reason: Failure) : Outcome<Nothing, Failure>
}
