// src/test/kotlin/DiscountPropertiesTest.kt
import io.kotest.core.spec.style.FunSpec
import io.kotest.property.Arb
import io.kotest.property.arbitrary.int
import io.kotest.property.arbitrary.long
import io.kotest.property.checkAll
import kotlin.test.assertTrue

class DiscountPropertiesTest : FunSpec({
    test("a valid percentage keeps the discounted price within the original range") {
        checkAll(1_000, Arb.long(0L..MAX_PRICE_CENTS), Arb.int(0..100)) { price, percentage ->
            val discounted = discountedPriceCents(price, percentage)
            assertTrue(discounted in 0L..price)
        }
    }

    test("a larger discount percentage never raises the resulting price") {
        checkAll(
            1_000,
            Arb.long(0L..MAX_PRICE_CENTS),
            Arb.int(0..100),
            Arb.int(0..100),
        ) { price, firstPercentage, secondPercentage ->
            val smallerPercentage = minOf(firstPercentage, secondPercentage)
            val largerPercentage = maxOf(firstPercentage, secondPercentage)
            assertTrue(
                discountedPriceCents(price, smallerPercentage) >=
                    discountedPriceCents(price, largerPercentage),
            )
        }
    }
})
