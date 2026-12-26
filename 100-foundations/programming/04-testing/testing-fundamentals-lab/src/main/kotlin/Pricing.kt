// src/main/kotlin/Pricing.kt
import java.math.BigDecimal
import java.math.RoundingMode

data class Money(val cents: Long) {
    init {
        require(cents >= 0) { "This example accepts non-negative prices" }
    }
}

@JvmInline
value class Percent(val value: Int) {
    init {
        require(value in 0..100) { "Percent must be between 0 and 100" }
    }
}

/** Rounds the discounted amount half-up to the nearest cent. */
fun discountedPrice(price: Money, discount: Percent): Money {
    val factor = BigDecimal.valueOf((100 - discount.value).toLong())
    val discountedCents = BigDecimal.valueOf(price.cents)
        .multiply(factor)
        .divide(BigDecimal.valueOf(100), 0, RoundingMode.HALF_UP)
        .longValueExact()
    return Money(discountedCents)
}

interface UserRepository {
    fun findName(id: String): String?
}

class UserGreeting(private val repository: UserRepository) {
    fun greeting(id: String): String? = repository.findName(id)?.let { "Hello, $it" }
}

class FakeUserRepository(private val names: Map<String, String>) : UserRepository {
    override fun findName(id: String): String? = names[id]
}
