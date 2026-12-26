import java.util.concurrent.CancellationException

private var checks = 0
private fun verify(condition: Boolean, label: String) { check(condition) {label}; checks++ }
private inline fun <reified T : Throwable> refuses(label: String, action: () -> Unit) {
    try { action() } catch (failure: Throwable) { verify(failure is T, label); return }
    error("Expected ${T::class.simpleName}: $label")
}
class MutableBox<T>(var value: T)
class NonNullBox<T : Any>(val value: T)
class TextBox<T : CharSequence>(val value: T)
fun <T> identity(value: T): T = value
fun <T> shorterThenLexical(left: T, right: T): T where T : CharSequence, T : Comparable<T> =
    if (left.length < right.length || (left.length == right.length && left <= right)) left else right
fun textLength(box: TextBox<*>): Int = box.value.length
inline fun <reified T> matches(value: Any): Boolean = value is T
fun <T> makeMany(count: Int, factory: (Int) -> T): List<T> = List(count, factory)
fun <T> classified(value: T, sawText: () -> Unit): T {
    if (value is String) sawText()
    return value
}
@JvmInline value class CustomerId(val text: String)
sealed interface Lookup<out T> {
    data class Found<T>(val value: T) : Lookup<T>
    data object Missing : Lookup<Nothing>
}
class Index<K : Any, V>(private val rows: Map<K, Lookup.Found<V>>) {
    fun find(key: K): Lookup<V> = rows[key] ?: Lookup.Missing
}
class DomainFailure(message: String) : Exception(message)
sealed interface Outcome<out T> {
    data class Success<T>(val value: T) : Outcome<T>
    data class Failure(val cause: DomainFailure) : Outcome<Nothing>
}
fun <T> captureDomain(action: () -> T): Outcome<T> =
    try { Outcome.Success(action()) } catch (failure: DomainFailure) { Outcome.Failure(failure) }

fun main() {
    val reference = MutableBox("first")
    verify(identity(reference) === reference, "generic identity preserves supplied reference")
    verify(identity(7) == 7 && identity("text") == "text", "one source declaration accepts distinct static arguments")
    reference.value = "second"
    verify(reference.value == "second", "mutable generic box retains its declared element type")
    val nullable = MutableBox<String?>(null)
    verify(nullable.value == null, "default type bound permits nullable type argument")
    verify(NonNullBox("text").value == "text", "Any bound admits non-null argument")
    verify(shorterThenLexical("beta", "alpha") == "beta" && shorterThenLexical("pear", "plum") == "pear", "multiple bounds provide comparison and text capabilities")
    val unknown: TextBox<*> = TextBox("hello")
    verify(textLength(unknown) == 5, "star projection retains usable upper bound")
    val projected: MutableList<*> = mutableListOf("a", 1)
    val first: Any? = projected[0]
    verify(first == "a", "unknown list element can be read through Any nullable bound")
    projected.clear()
    verify(projected.isEmpty(), "star projection still permits operation independent of element input")
    val backing = mutableListOf("old")
    val readView: List<String> = backing
    backing[0] = "new"
    verify(readView[0] == "new", "read-only generic view is not deep immutable snapshot")
    verify(matches<String>("text") && !matches<Int>("text"), "reified call-site check distinguishes runtime outer types")
    val selected = listOf<Any>(listOf(1)).filterIsInstance<List<String>>()
    verify(selected.size == 1, "reified nested List String test only checks erased outer list")
    refuses<ClassCastException>("later element use exposes absent nested String validation") { selected[0][0].length }
    val number: Any = MutableBox(1)
    val text: Any = MutableBox("text")
    verify(number.javaClass == text.javaClass, "different type arguments share JVM box class here")
    var made = 0
    val boxes = makeMany(3) { index -> made++; MutableBox(index) }
    verify(made == 3 && boxes.map { it.value } == listOf(0, 1, 2), "explicit factory determines how values are constructed")
    verify(boxes.indices.all { i -> boxes.indices.all { j -> i == j || boxes[i] !== boxes[j] } }, "this factory creates pairwise distinct instances")
    val shared = MutableBox(0)
    val aliases = makeMany(2) { shared }
    verify(aliases[0] === aliases[1], "generic factory does not promise cloning or distinctness")
    var observations = 0
    classified("text") { observations++ }; classified(7) { observations++ }
    verify(observations == 1, "Kotlin generic code can inspect runtime value and perform effects")
    val present = CustomerId("present")
    val absent = CustomerId("absent")
    val index = Index<CustomerId, String?>(mapOf(present to Lookup.Found(null)))
    verify(index.find(present) == Lookup.Found<String?>(null), "generic result distinguishes present null payload")
    verify(index.find(absent) === Lookup.Missing, "missing alternative remains distinguishable from present null")
    verify(captureDomain { 42 } == Outcome.Success(42), "generic domain result retains successful payload")
    val failure = DomainFailure("expected")
    verify((captureDomain<Int> { throw failure } as Outcome.Failure).cause === failure, "only selected domain failure becomes typed error")
    refuses<CancellationException>("unrelated cancellation is not swallowed by generic domain wrapper") {
        captureDomain<Int> { throw CancellationException("owned cancellation") }
    }
    println("{\"checks\":$checks,\"result\":\"OK\"}")
}
