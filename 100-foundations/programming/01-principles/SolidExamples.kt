// Companion to solid-principles.md. The excerpts are kept verbatim so checks compile
// the exact Kotlin shown to readers; deterministic checks below exercise the contracts.
data class InvoiceLine(val description: String, val cents: Long)
data class Invoice(val id: String, val lines: List<InvoiceLine>)

class InvoiceTotal {
    fun cents(invoice: Invoice): Long =
        invoice.lines.fold(0L) { sum, line -> Math.addExact(sum, line.cents) }
}

class InvoiceText {
    fun render(invoice: Invoice, totalCents: Long): String = buildString {
        appendLine("Invoice ${invoice.id}")
        invoice.lines.forEach { appendLine("${it.description}: ${it.cents}") }
        append("Total: $totalCents")
    }
}


fun interface DiscountPolicy {
    fun discountCents(subtotalCents: Long): Long
}

class NoDiscount : DiscountPolicy {
    override fun discountCents(subtotalCents: Long) = 0L
}

class TenPercentDiscount : DiscountPolicy {
    override fun discountCents(subtotalCents: Long): Long {
        require(subtotalCents >= 0)
        return subtotalCents / 10
    }
}

class PriceCalculator(private val policy: DiscountPolicy) {
    fun finalCents(subtotalCents: Long): Long {
        require(subtotalCents >= 0)
        val discount = policy.discountCents(subtotalCents)
        require(discount in 0..subtotalCents)
        return subtotalCents - discount
    }
}


open class MutableRectangle(width: Int, height: Int) {
    private var w = width
    private var h = height

    open fun setWidth(value: Int) { w = value }
    open fun setHeight(value: Int) { h = value }
    open fun area(): Int = w * h
}

class MutableSquare(side: Int) : MutableRectangle(side, side) {
    private var currentSide = side

    override fun setWidth(value: Int) { currentSide = value }
    override fun setHeight(value: Int) { currentSide = value }
    override fun area(): Int = currentSide * currentSide
}

fun resizeRectangle(rectangle: MutableRectangle) {
    rectangle.setWidth(10)
    rectangle.setHeight(5)
    check(rectangle.area() == 50)
}


sealed interface Shape {
    fun area(): Double
}

data class RectangleShape(val width: Double, val height: Double) : Shape {
    override fun area() = width * height
}

data class SquareShape(val side: Double) : Shape {
    override fun area() = side * side
}

fun describe(shape: Shape): String = when (shape) {
    is RectangleShape -> "rectangle: ${shape.area()}"
    is SquareShape -> "square: ${shape.area()}"
}


interface Printer {
    fun print(document: String)
}

interface Scanner {
    fun scan(): ByteArray
}

class BasicPrinter : Printer {
    override fun print(document: String) {
        println("Printed ${document.length} UTF-16 units")
    }
}

class PrintService(private val printer: Printer) {
    fun printReport(report: String) = printer.print(report)
}


data class Order(val id: String, val totalCents: Long)

fun interface PaymentAuthorizer {
    fun authorize(totalCents: Long): Boolean
}

fun interface OrderStore {
    fun save(order: Order)
}

class CheckoutService(
    private val payments: PaymentAuthorizer,
    private val orders: OrderStore
) {
    fun place(order: Order): Boolean {
        require(order.totalCents >= 0)
        if (!payments.authorize(order.totalCents)) return false
        orders.save(order)
        return true
    }
}

class MemoryOrderStore : OrderStore {
    val saved = mutableListOf<Order>()
    override fun save(order: Order) { saved.add(order) }
}


fun runCompositionExample() {
val memoryOrders = MemoryOrderStore()
val checkout = CheckoutService(
    payments = PaymentAuthorizer { cents -> cents <= 50_000 },
    orders = memoryOrders
)
}

fun main() {
    val invoice = Invoice("INV-1", listOf(InvoiceLine("A", 125), InvoiceLine("B", 75)))
    check(InvoiceTotal().cents(invoice) == 200L)
    check(InvoiceText().render(invoice, 200).contains("Total: 200"))

    check(PriceCalculator(NoDiscount()).finalCents(99) == 99L)
    check(PriceCalculator(TenPercentDiscount()).finalCents(99) == 90L)
    check(runCatching { PriceCalculator(TenPercentDiscount()).finalCents(-1) }.isFailure)

    resizeRectangle(MutableRectangle(2, 3))
    check(runCatching { resizeRectangle(MutableSquare(2)) }.isFailure)
    check(describe(RectangleShape(3.0, 4.0)) == "rectangle: 12.0")
    check(describe(SquareShape(3.0)) == "square: 9.0")

    PrintService(BasicPrinter()).printReport("report")
    val store = MemoryOrderStore()
    val service = CheckoutService(PaymentAuthorizer { it <= 50_000 }, store)
    check(service.place(Order("accepted", 500)))
    check(!service.place(Order("declined", 50_001)))
    check(store.saved == listOf(Order("accepted", 500)))

    runCompositionExample()
    println("SOLID contract checks: 12")
}
