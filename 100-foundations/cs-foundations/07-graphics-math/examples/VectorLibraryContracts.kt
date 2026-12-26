import dev.romainguy.kotlin.math.*
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.sqrt
fun scaledUnit(v: Float3): Float3 {
    require(v.x.isFinite() && v.y.isFinite() && v.z.isFinite())
    val m = max(abs(v.x), max(abs(v.y), abs(v.z)))
    require(m > 0f) { "zero vector has no direction" }
    val s = v / m
    return s / sqrt(dot(s, s))
}
fun main() {
    var checks = 0
    fun check(condition: Boolean) { require(condition); checks++ }
    fun close(a: Float, b: Float) = abs(a-b) < 1e-6f // Unit-vector component tolerance only.
    check(dot(Float3(1f,0f,0f),Float3(0f,1f,0f)) == 0f)
    val acute = dot(Float3(1f,0f,0f),normalize(Float3(1f,1f,0f)))
    check(acute > 0f && acute < 1f)
    check(cross(Float3(1f,0f,0f),Float3(0f,1f,0f)) == Float3(0f,0f,1f))
    check(cross(Float3(0f,1f,0f),Float3(1f,0f,0f)) == Float3(0f,0f,-1f))
    check(close(length(normalize(Float3(3f,4f,0f))),1f))
    val rawHuge = normalize(Float3(Float.MAX_VALUE,Float.MAX_VALUE,0f))
    check(rawHuge == Float3(0f,0f,0f)) // Observed v1.8 JVM behavior, not every backend.
    val huge = scaledUnit(Float3(Float.MAX_VALUE,Float.MAX_VALUE,0f))
    check(close(huge.x,sqrt(0.5f)) && close(huge.y,sqrt(0.5f)) && huge.z == 0f)
    check(scaledUnit(Float3(Float.MIN_VALUE,0f,0f)) == Float3(1f,0f,0f))
    val rawZero = normalize(Float3(0f,0f,0f))
    check(rawZero.x.isNaN() && rawZero.y.isNaN() && rawZero.z.isNaN())
    var refused = false
    try { scaledUnit(Float3(0f,0f,0f)) } catch (_: IllegalArgumentException) { refused = true }
    check(refused)
    refused = false
    try { scaledUnit(Float3(Float.NaN,0f,0f)) } catch (_: IllegalArgumentException) { refused = true }
    check(refused)
    check(reflect(Float3(1f,-1f,0f),Float3(0f,1f,0f)) == Float3(1f,1f,0f))
    check(reflect(Float3(1f,-1f,0f),Float3(0f,2f,0f)) == Float3(1f,7f,0f))
    check(refract(Float3(sqrt(.75f),-.5f,0f),Float3(0f,1f,0f),1.5f) == Float3(0f,0f,0f))
    println("{\"Kotlin_library_checks\":$checks,\"raw_huge_length\":${length(rawHuge)},\"raw_zero_components_NaN\":true}")
}
