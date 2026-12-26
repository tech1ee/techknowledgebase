// src/main/kotlin/Discount.kt
const val MAX_PRICE_CENTS: Long = Long.MAX_VALUE / 100

fun discountedPriceCents(priceCents: Long, percentage: Int): Long {
    require(priceCents in 0L..MAX_PRICE_CENTS) { "Price is outside the safe multiplication range" }
    require(percentage in 0..100) { "Percentage must be between 0 and 100" }
    return priceCents * (100L - percentage) / 100L
}
