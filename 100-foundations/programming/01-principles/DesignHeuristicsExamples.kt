package designheuristics

data class TaxPolicy(val basisPoints: Int) {
    init { require(basisPoints in 0..10_000) }
}

fun taxAmount(subtotalMinor: Long, policy: TaxPolicy): Long {
    require(subtotalMinor >= 0)
    return Math.multiplyExact(subtotalMinor, policy.basisPoints.toLong()) / 10_000L
}

fun orderTax(subtotalMinor: Long, policy: TaxPolicy) = taxAmount(subtotalMinor, policy)
fun invoiceTax(subtotalMinor: Long, policy: TaxPolicy) = taxAmount(subtotalMinor, policy)

fun shippingFee(subtotalMinor: Long): Long = subtotalMinor / 10L
fun serviceFee(subtotalMinor: Long): Long = subtotalMinor / 10L

enum class ResponseClass { SUCCESS, CLIENT_ERROR, SERVER_ERROR }
fun responseClass(code: Int): ResponseClass = when (code) {
    in 200..299 -> ResponseClass.SUCCESS
    in 400..499 -> ResponseClass.CLIENT_ERROR
    else -> ResponseClass.SERVER_ERROR
}

fun alphabetize(names: List<String>): List<String> = names.sorted()
fun sortByLength(names: List<String>): List<String> = names.sortedBy(String::length)

sealed interface CheckoutOutcome {
    data class Completed(val totalMinor: Long) : CheckoutOutcome
    data class Rejected(val reason: String) : CheckoutOutcome
}

fun outcomeLabel(outcome: CheckoutOutcome): String = when (outcome) {
    is CheckoutOutcome.Completed -> "complete:${outcome.totalMinor}"
    is CheckoutOutcome.Rejected -> "rejected:${outcome.reason}"
}

data class CartLine(val unitPriceMinor: Long, val quantity: Int)
data class CheckoutTotal(val subtotalMinor: Long, val taxMinor: Long, val totalMinor: Long)

fun checkoutTotal(lines: List<CartLine>, policy: TaxPolicy): CheckoutTotal {
    val subtotal = lines.fold(0L) { sum, line ->
        require(line.unitPriceMinor >= 0 && line.quantity >= 0)
        Math.addExact(sum, Math.multiplyExact(line.unitPriceMinor, line.quantity.toLong()))
    }
    val tax = taxAmount(subtotal, policy)
    return CheckoutTotal(subtotal, tax, Math.addExact(subtotal, tax))
}

fun main() {
    var assertions = 0
    fun verify(condition: Boolean) { check(condition); assertions++ }

    val policy = TaxPolicy(850)
    verify(taxAmount(10_000, policy) == 850L)
    verify(orderTax(10_000, policy) == invoiceTax(10_000, policy))
    verify(runCatching { TaxPolicy(10_001) }.isFailure)
    verify(runCatching { taxAmount(-1, policy) }.isFailure)
    verify(runCatching { taxAmount(Long.MAX_VALUE, policy) }.isFailure)

    verify(shippingFee(1_000) == 100L)
    verify(serviceFee(1_000) == 100L)
    verify(shippingFee(1_000) == serviceFee(1_000))

    verify(responseClass(204) == ResponseClass.SUCCESS)
    verify(responseClass(422) == ResponseClass.CLIENT_ERROR)
    verify(responseClass(503) == ResponseClass.SERVER_ERROR)

    verify(alphabetize(listOf("Zoë", "Ada", "Linus")) == listOf("Ada", "Linus", "Zoë"))
    verify(sortByLength(listOf("long", "a", "mid")) == listOf("a", "mid", "long"))

    verify(outcomeLabel(CheckoutOutcome.Completed(1_085)) == "complete:1085")
    verify(outcomeLabel(CheckoutOutcome.Rejected("invalid")) == "rejected:invalid")

    val priced = checkoutTotal(listOf(CartLine(400, 2), CartLine(500, 1)), policy)
    verify(priced == CheckoutTotal(subtotalMinor = 1_300, taxMinor = 110, totalMinor = 1_410))
    verify(runCatching { checkoutTotal(listOf(CartLine(10, -1)), policy) }.isFailure)
    verify(runCatching { checkoutTotal(listOf(CartLine(Long.MAX_VALUE, 2)), policy) }.isFailure)
    verify(checkoutTotal(emptyList(), policy) == CheckoutTotal(0, 0, 0))

    println("Design-heuristic contract checks: $assertions")
}
