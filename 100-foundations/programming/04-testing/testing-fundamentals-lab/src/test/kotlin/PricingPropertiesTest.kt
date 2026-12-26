// src/test/kotlin/PricingPropertiesTest.kt
import io.kotest.core.spec.style.FunSpec
import io.kotest.property.Arb
import io.kotest.property.arbitrary.int
import io.kotest.property.arbitrary.long
import io.kotest.property.checkAll
import kotlin.test.assertTrue

class PricingPropertiesTest : FunSpec({
    test("a valid discount keeps a non-negative price within its original range") {
        checkAll(1_000, Arb.long(0L..MAX_SAFE_PRICE_CENTS), Arb.int(0..100)) { cents, rate ->
            val original = Money(cents)
            val result = discountedPrice(original, Percent(rate))
            assertTrue(result.cents in 0L..original.cents)
        }
    }

    test("increasing the discount does not increase the final price") {
        checkAll(
            1_000,
            Arb.long(0L..MAX_SAFE_PRICE_CENTS),
            Arb.int(0..100),
            Arb.int(0..100),
        ) { cents, first, second ->
            val lower = minOf(first, second)
            val higher = maxOf(first, second)
            assertTrue(
                discountedPrice(Money(cents), Percent(lower)).cents >=
                    discountedPrice(Money(cents), Percent(higher)).cents,
            )
        }
    }
})

private const val MAX_SAFE_PRICE_CENTS = 9_000_000_000_000_000_000L
