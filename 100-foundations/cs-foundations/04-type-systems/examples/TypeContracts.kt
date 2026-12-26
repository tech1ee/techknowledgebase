private var checks = 0
private fun verify(condition: Boolean, label: String) { check(condition) {label}; checks++ }
private inline fun <reified T : Throwable> refuses(label: String, action: () -> Unit) {
    try { action() } catch (failure: Throwable) { verify(failure is T, label); return }
    error("Expected ${T::class.simpleName}: $label")
}
interface Named { val name: String }
data class NamedPerson(override val name: String) : Named
@JvmInline value class CustomerId(val value: String) { init { require(value.isNotBlank()) } }
@JvmInline value class OrderId(val value: String)
fun welcome(person: Named) = "Hello, ${person.name}"
fun customerLabel(id: CustomerId) = id.value
fun textLength(value: Any): Int = if (value is String) value.length else 0
fun nullableLength(value: String?): Int = value?.length ?: 0
fun asText(value: Any): String? = value as? String
fun divide(left: Int, right: Int): Int = left / right
fun abort(message: String): Nothing = throw IllegalStateException(message)
sealed interface Lookup {
    data class Found(val name: String) : Lookup
    data object Missing : Lookup
}
fun describe(value: Lookup): String = when (value) {
    is Lookup.Found -> value.name
    Lookup.Missing -> "not found"
}
fun main() {
    val literal: Long = 42
    val integer: Int = 42
    verify(literal == integer.toLong(), "expected Long accepts integer literal and explicit conversion handles Int variable")
    verify("5" + 3 == "53", "Kotlin String plus Int is defined concatenation")
    val inferred = listOf(1, 2, 3)
    val numbers: List<Int> = inferred
    verify(numbers.sum() == 6, "inference retains statically usable integer list")
    val length: (String) -> Int = { it.length }
    verify(length("hello") == 5, "expected function type supplies lambda parameter type")
    verify(textLength("hello") == 5 && textLength(42) == 0, "is check narrows stable parameter in branch")
    verify(nullableLength(null) == 0 && nullableLength("Ada") == 3, "nullable input has explicit safe handling")
    verify(asText(42) == null && asText("Ada") == "Ada", "safe cast reports incompatible value as null")
    verify(welcome(NamedPerson("Ada")) == "Hello, Ada", "declared nominal implementation satisfies interface")
    verify(customerLabel(CustomerId("C-7")) == "C-7", "domain wrapper distinguishes customer identifier")
    refuses<IllegalArgumentException>("domain constructor rejects invalid underlying string") { CustomerId(" ") }
    verify(describe(Lookup.Found("Ada")) == "Ada" && describe(Lookup.Missing) == "not found", "sealed when covers declared alternatives")
    refuses<ArithmeticException>("well-typed division can still fail by specified arithmetic exception") { divide(7, 0) }
    refuses<IllegalStateException>("Nothing-returning function can throw rather than prove a total proposition") { abort("owned failure") }
    val nonnull: String = TypeBoundary.maybeName(true)
    verify(nonnull.length == 3, "platform result can satisfy non-null expectation at runtime")
    refuses<NullPointerException>("null platform result is rejected at non-null assignment boundary") {
        val invalid: String = TypeBoundary.maybeName(false)
        invalid.length
    }
    println("{\"checks\":$checks,\"result\":\"OK\"}")
}
