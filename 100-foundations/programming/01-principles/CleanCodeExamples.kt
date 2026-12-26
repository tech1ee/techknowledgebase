package cleancode

private const val MAX_LABEL_LENGTH = 30

data class OrderLine(
    val productId: String,
    val quantity: Int,
    val unitPriceMinor: Long,
)

sealed interface QuoteOutcome {
    data class Priced(val totalMinor: Long) : QuoteOutcome
    data class Declined(val reason: String) : QuoteOutcome
}

/** Prices order lines in one currency, using that currency's minor unit. */
fun quoteOrder(lines: List<OrderLine>): QuoteOutcome {
    if (lines.isEmpty()) return QuoteOutcome.Declined("An order needs a line")
    var totalMinor = 0L
    for (line in lines) {
        if (line.productId.isBlank()) return QuoteOutcome.Declined("Product ID is blank")
        if (line.quantity <= 0) return QuoteOutcome.Declined("Quantity must be positive")
        if (line.unitPriceMinor < 0) return QuoteOutcome.Declined("Price cannot be negative")
        val lineTotal = try {
            Math.multiplyExact(line.unitPriceMinor, line.quantity.toLong())
        } catch (_: ArithmeticException) {
            return QuoteOutcome.Declined("Line total exceeds the supported range")
        }
        totalMinor = try {
            Math.addExact(totalMinor, lineTotal)
        } catch (_: ArithmeticException) {
            return QuoteOutcome.Declined("Order total exceeds the supported range")
        }
    }
    return QuoteOutcome.Priced(totalMinor)
}

data class Notification(
    val title: String,
    val message: String,
    val urgent: Boolean = false,
    val showBadge: Boolean = true,
)

fun greeting(name: String?): String =
    name?.trim()?.takeIf(String::isNotEmpty)?.let { "Hello, $it" } ?: "Hello, guest"

enum class PaymentState { PENDING, SETTLED, FAILED }

fun paymentLabel(state: PaymentState): String = when (state) {
    PaymentState.PENDING -> "Payment is pending"
    PaymentState.SETTLED -> "Payment is complete"
    PaymentState.FAILED -> "Payment needs attention"
}

/** Returns null for a blank external label instead of asserting that input is valid. */
fun String?.nonBlankOrNull(): String? = this?.trim()?.takeIf(String::isNotEmpty)

fun validateDisplayLabel(value: String): String {
    require(value.isNotBlank()) { "Display label must not be blank" }
    require(value.length <= MAX_LABEL_LENGTH) { "Display label exceeds $MAX_LABEL_LENGTH UTF-16 code units" }
    return value
}

fun checkCheckoutReady(isReady: Boolean) {
    check(isReady) { "Checkout rules must be loaded before dispatch" }
}

fun unavailableRoute(): Nothing = error("Route must be registered before dispatch")

fun main() {
    val lines = listOf(
        OrderLine(productId = "tea", quantity = 2, unitPriceMinor = 1_250),
        OrderLine(productId = "cup", quantity = 1, unitPriceMinor = 500),
    )
    val quote = quoteOrder(lines)
    check(quote == QuoteOutcome.Priced(totalMinor = 3_000))
    check(quoteOrder(emptyList()) is QuoteOutcome.Declined)
    check(quoteOrder(listOf(OrderLine("tea", 0, 1_250))) is QuoteOutcome.Declined)
    check(quoteOrder(listOf(OrderLine("tea", 1, Long.MAX_VALUE), OrderLine("cup", 1, 1))) is QuoteOutcome.Declined)

    val notice = Notification(title = "Payment received", message = "Order 42", urgent = true)
    check(notice.showBadge)
    val tags = mutableListOf<String>().apply {
        add("payment")
        add("customer-visible")
    }.also { require(it.distinct().size == it.size) }
    check(tags == listOf("payment", "customer-visible"))
    check(greeting(null) == "Hello, guest")
    check(greeting("  Sam  ") == "Hello, Sam")
    check(paymentLabel(PaymentState.SETTLED) == "Payment is complete")
    check("   ".nonBlankOrNull() == null)
    check(validateDisplayLabel("Receipt") == "Receipt")

    val blankRejected = runCatching { validateDisplayLabel(" ") }.exceptionOrNull()
    check(blankRejected is IllegalArgumentException)
    val longLabelRejected = runCatching { validateDisplayLabel("x".repeat(MAX_LABEL_LENGTH + 1)) }.exceptionOrNull()
    check(longLabelRejected is IllegalArgumentException)
    check(runCatching { checkCheckoutReady(false) }.exceptionOrNull() is IllegalStateException)
    check(runCatching { unavailableRoute() }.exceptionOrNull() is IllegalStateException)

    println("Quote accepted: 3,000 minor units")
    println("Status: ${paymentLabel(PaymentState.SETTLED)}")
}
