@file:JvmName("ErasureApi")

import kotlin.jvm.javaObjectType
import kotlin.reflect.typeOf

private var checks = 0
private fun verify(condition: Boolean, label: String) { check(condition) {label}; checks++ }
private inline fun <reified T : Throwable> refuses(label: String, action: () -> Unit) {
    try { action() } catch (failure: Throwable) { verify(failure is T, label); return }
    error("Expected ${T::class.simpleName}: $label")
}
inline fun <reified T> matches(value: Any?): Boolean = value is T
fun matchesText(value: Any?): Boolean = matches<String>(value)
fun <T : Any> matchesClass(value: Any?, type: Class<T>): Boolean = type.isInstance(value)
inline fun transform(value: Int, operation: (Int) -> Int): Int = operation(value)
@JvmName("describeStrings")
fun describe(values: List<String>): String = "strings:${values.size}"
@JvmName("describeInts")
fun describe(values: List<Int>): String = "ints:${values.size}"
fun validatedStrings(value: Any?, maxItems: Int = 4, maxCodeUnits: Int = 12): List<String> {
    require(maxItems >= 0 && maxCodeUnits >= 0) { "invalid validation limits" }
    require(value is List<*>) { "expected list" }
    require(value.size <= maxItems) { "too many items" }
    return value.mapIndexed { index, item ->
        require(item is String) { "item $index must be string" }
        require(item.length <= maxCodeUnits) { "item $index too long" }
        item
    }
}
fun main() {
    val strings = typeOf<List<String>>()
    val integers = typeOf<List<Int>>()
    verify(strings != integers, "explicit KType descriptions distinguish nested arguments")
    verify(strings.arguments.single().type?.classifier == String::class, "KType argument describes requested String")
    verify(typeOf<String?>().isMarkedNullable && !typeOf<String>().isMarkedNullable, "KType records requested nullability")
    verify(typeOf<List<*>>().arguments.single().type == null, "KType star projection has no selected argument type")
    val actual: Any = listOf(1)
    verify(matches<List<*>>(actual), "runtime outer List test accepts integer-containing list")
    verify(strings.arguments.single().type?.classifier == String::class && (actual as List<*>).first() is Int,
           "chosen description does not change an unrelated instance payload")
    verify(matches<Int>(1) && matchesText("text") && !matchesText(1), "reified language checks work for selected scalar types")
    verify(matches<String?>(null) && !matches<String>(null) && !String::class.java.isInstance(null),
           "nullable reified language check differs from raw Class null result")
    verify(Int::class.java.isPrimitive && !Int::class.java.isInstance(1), "Kotlin Int class token can denote primitive class")
    verify(Int::class.javaObjectType.isInstance(1), "explicit object token handles boxed Int via Class API")
    verify(arrayOf("text").javaClass.componentType == String::class.java, "object array carries String component class")
    verify(intArrayOf(1).javaClass.componentType == Int::class.java && arrayOf(1).javaClass.componentType == Int::class.javaObjectType,
           "primitive and generic boxed integer arrays carry distinct component classes")
    verify(describe(listOf("a")) == "strings:1" && describe(listOf(1, 2)) == "ints:2", "JvmName avoids erased JVM name collision while source overloads remain distinct")
    verify(transform(2) { it + 1 } == 3, "ordinary inline function has normal callable behavior")
    val raw = mutableListOf<Any?>("a", "b")
    val checked = validatedStrings(raw)
    verify(checked == listOf("a", "b"), "validator constructs typed result from checked elements")
    raw[0] = 42
    verify(checked == listOf("a", "b"), "owned mapped result does not share mutable source element slots")
    verify(validatedStrings(emptyList<Any?>()).isEmpty(), "empty list satisfies declared payload rules without proving original argument type")
    refuses<IllegalArgumentException>("validator rejects null outer value") { validatedStrings(null) }
    refuses<IllegalArgumentException>("validator rejects non-list outer value") { validatedStrings("text") }
    refuses<IllegalArgumentException>("validator rejects wrong nested element") { validatedStrings(listOf("a", 1)) }
    refuses<IllegalArgumentException>("validator rejects null nested element") { validatedStrings(listOf(null)) }
    refuses<IllegalArgumentException>("validator enforces declared item limit") { validatedStrings(List(5) { "a" }) }
    refuses<IllegalArgumentException>("validator enforces code-unit length limit") { validatedStrings(listOf("long"), maxCodeUnits = 3) }
    refuses<IllegalArgumentException>("supplementary character uses two JVM UTF16 code units") { validatedStrings(listOf("🚀"), maxCodeUnits = 1) }
    refuses<IllegalArgumentException>("validator rejects invalid limit configuration") { validatedStrings(emptyList<Any?>(), maxItems = -1) }
    println("{\"checks\":$checks,\"result\":\"OK\"}")
}
