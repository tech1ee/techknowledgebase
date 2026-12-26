package coupling

import kotlinx.coroutines.flow.flow
import kotlinx.coroutines.flow.toList
import kotlinx.coroutines.runBlocking

data class CartItem(val unitPriceMinor: Int, val quantity: Int)

data class DiscountPolicy(val basisPoints: Int) {
    init { require(basisPoints in 0..10_000) }
}

fun copyExampleRejectsInvalidPolicy(): Boolean {
    val standard = DiscountPolicy(500)
    return runCatching { standard.copy(basisPoints = 12_000) }.isFailure
}

class CheckoutCalculator(private val taxBasisPoints: Int) {
    fun totalMinorUnits(items: List<CartItem>): Int {
        require(taxBasisPoints in 0..10_000)
        val subtotal = items.sumOf { item ->
            require(item.quantity >= 0)
            item.unitPriceMinor * item.quantity
        }
        return subtotal + subtotal * taxBasisPoints / 10_000
    }
}

fun interface Mailer {
    fun send(address: String, message: String)
}

class WelcomeService(private val mailer: Mailer) {
    fun welcome(email: String) = mailer.send(email, "Welcome")
}

data class Customer(val name: String, val email: String, val city: String)
fun greeting(customer: Customer): String = "Hello, ${customer.name}"
fun sendToCustomer(customer: Customer, mailer: Mailer) = mailer.send(customer.email, "Welcome")
fun sendToAddress(email: String, mailer: Mailer) = mailer.send(email, "Welcome")

enum class ReportFormat { PDF, CSV }
fun renderReport(text: String, format: ReportFormat): String = when (format) {
    ReportFormat.PDF -> "PDF:$text"
    ReportFormat.CSV -> "CSV:$text"
}

object SharedSession {
    var currentTenant: String = "default"
}
fun tenantForCurrentRequest(): String = SharedSession.currentTenant

sealed interface OrderEvent
data class OrderPlaced(val orderId: String) : OrderEvent

class EventBus {
    private val listeners = mutableListOf<(OrderEvent) -> Unit>()
    fun subscribe(listener: (OrderEvent) -> Unit) { listeners += listener }
    fun publish(event: OrderEvent) { listeners.forEach { it(event) } }
}

sealed interface LoadFailure {
    data object Missing : LoadFailure
    data class Unavailable(val retryAfterSeconds: Int) : LoadFailure
}

fun describe(failure: LoadFailure): String = when (failure) {
    LoadFailure.Missing -> "missing"
    is LoadFailure.Unavailable -> "retry in ${failure.retryAfterSeconds}s"
}

open class ExtensionBase
class ExtensionChild : ExtensionBase()
fun ExtensionBase.label(): String = "base"
fun ExtensionChild.label(): String = "child"
fun labelThroughBase(value: ExtensionBase): String = value.label()

internal class ModuleImplementation(val value: Int)

fun collectColdFlowTwice(): Triple<List<Int>, List<Int>, Int> {
    var executions = 0
    val values = flow {
        executions++
        emit(7)
    }
    val first = runBlocking { values.toList() }
    val second = runBlocking { values.toList() }
    return Triple(first, second, executions)
}

fun main() {
    var assertions = 0
    fun verify(condition: Boolean) {
        check(condition)
        assertions++
    }

    val calculator = CheckoutCalculator(taxBasisPoints = 2_000)
    verify(calculator.totalMinorUnits(listOf(CartItem(400, 2), CartItem(500, 1))) == 1_560)
    verify(runCatching { calculator.totalMinorUnits(listOf(CartItem(100, -1))) }.isFailure)
    verify(copyExampleRejectsInvalidPolicy())

    val sent = mutableListOf<Pair<String, String>>()
    val mailer = Mailer { address, message -> sent += address to message }
    WelcomeService(mailer).welcome("ada@example.test")
    verify(sent.single() == ("ada@example.test" to "Welcome"))
    sendToCustomer(Customer("Ada", "ada@example.test", "London"), mailer)
    verify(sent.last().first == "ada@example.test")
    sendToAddress("grace@example.test", mailer)
    verify(sent.last().first == "grace@example.test")

    verify(renderReport("total", ReportFormat.PDF) == "PDF:total")
    verify(renderReport("total", ReportFormat.CSV) == "CSV:total")
    verify(runCatching { renderReport("total", ReportFormat.valueOf("EMAIL")) }.isFailure)

    SharedSession.currentTenant = "tenant-a"
    verify(tenantForCurrentRequest() == "tenant-a")

    val child: ExtensionBase = ExtensionChild()
    verify(child.label() == "base")
    verify(ExtensionChild().label() == "child")
    verify(labelThroughBase(ExtensionChild()) == "base")

    verify(describe(LoadFailure.Missing) == "missing")
    verify(describe(LoadFailure.Unavailable(5)) == "retry in 5s")

    val bus = EventBus()
    val observed = mutableListOf<String>()
    bus.subscribe { event -> if (event is OrderPlaced) observed += event.orderId }
    bus.publish(OrderPlaced("order-17"))
    verify(observed == listOf("order-17"))

    val (first, second, flowExecutions) = collectColdFlowTwice()
    verify(first == listOf(7) && second == listOf(7))
    verify(flowExecutions == 2)
    verify(greeting(Customer("Ada", "ada@example.test", "London")) == "Hello, Ada")
    verify(ModuleImplementation(7).value == 7)

    println("Representative boundary checks: $assertions")
}
