import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith

class DiscountTest {
    @Test
    fun zeroPercentKeepsThePriceAndFullDiscountProducesZero() {
        assertEquals(12_345L, discountedPriceCents(12_345L, 0))
        assertEquals(0L, discountedPriceCents(12_345L, 100))
    }

    @Test
    fun invalidInputsAreRejectedBeforeArithmetic() {
        assertFailsWith<IllegalArgumentException> { discountedPriceCents(-1L, 10) }
        assertFailsWith<IllegalArgumentException> { discountedPriceCents(1L, 101) }
    }
}
