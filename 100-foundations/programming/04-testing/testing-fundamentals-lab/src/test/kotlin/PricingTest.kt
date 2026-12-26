// src/test/kotlin/PricingTest.kt
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith

class PricingTest {
    @Test
    fun `a 20 percent discount reduces 100 dollars to 80 dollars`() {
        val listPrice = Money(cents = 10_000)
        val discount = Percent(20)

        val result = discountedPrice(listPrice, discount)

        assertEquals(Money(cents = 8_000), result)
    }

    @Test
    fun `half-up policy rounds a half cent upward`() {
        assertEquals(Money(cents = 1), discountedPrice(Money(1), Percent(50)))
        assertEquals(Money(cents = 2), discountedPrice(Money(3), Percent(50)))
    }

    @Test
    fun `zero and full discounts define the boundaries`() {
        assertEquals(Money(12_345), discountedPrice(Money(12_345), Percent(0)))
        assertEquals(Money(0), discountedPrice(Money(12_345), Percent(100)))
    }

    @Test
    fun `invalid input is rejected at construction`() {
        assertFailsWith<IllegalArgumentException> { Money(-1) }
        assertFailsWith<IllegalArgumentException> { Percent(-1) }
        assertFailsWith<IllegalArgumentException> { Percent(101) }
    }
}
