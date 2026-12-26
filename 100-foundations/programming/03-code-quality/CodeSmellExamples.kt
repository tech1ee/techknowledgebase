data class Task(val title: String, val isOpen: Boolean, val estimateHours: Int)

// Before: filtering policy is hidden inside the calculation.
fun openEstimateBefore(tasks: List<Task>): Int =
    tasks.filter { it.isOpen }.sumOf { it.estimateHours }

// After: the rule now has a name that other code can share and test.
fun openTasks(tasks: List<Task>): List<Task> = tasks.filter(Task::isOpen)

fun openEstimate(tasks: List<Task>): Int =
    openTasks(tasks).sumOf(Task::estimateHours)

data class DateRange(val startYear: Int, val endYear: Int) {
    init {
        require(startYear <= endYear) { "The range must not be reversed" }
    }
}

enum class ReportFormat { TEXT, HTML }

data class ReportOptions(
    val range: DateRange,
    val format: ReportFormat = ReportFormat.TEXT,
    val includeArchived: Boolean = false
)

fun describe(options: ReportOptions): String =
    "${options.format}: ${options.range.startYear}–${options.range.endYear}"

@JvmInline
value class UserId(val value: Long) {
    init { require(value > 0) }
}

@JvmInline
value class InvoiceId(val value: Long) {
    init { require(value > 0) }
}

data class Invoice(val id: InvoiceId, val owner: UserId)

sealed interface Delivery

data object StandardDelivery : Delivery
data class InternationalDelivery(val country: String) : Delivery

fun deliveryLabel(delivery: Delivery): String = when (delivery) {
    StandardDelivery -> "Standard"
    is InternationalDelivery -> "International to ${delivery.country}"
}

fun main() {
    val tasks = listOf(
        Task("Write", isOpen = true, estimateHours = 3),
        Task("Review", isOpen = false, estimateHours = 2),
        Task("Test", isOpen = true, estimateHours = 4)
    )
    check(openEstimateBefore(tasks) == 7)
    check(openTasks(tasks).map(Task::title) == listOf("Write", "Test"))
    check(openEstimate(tasks) == 7)
    val namedOptions = ReportOptions(
        range = DateRange(startYear = 2025, endYear = 2026),
        format = ReportFormat.HTML,
        includeArchived = true
    )
    check(describe(namedOptions) == "HTML: 2025–2026")
    check(namedOptions.includeArchived)
    check(Invoice(InvoiceId(10), UserId(20)).owner.value == 20L)
    check(runCatching { UserId(0) }.isFailure)
    check(runCatching { DateRange(2026, 2025) }.isFailure)
    check(deliveryLabel(StandardDelivery) == "Standard")
    check(deliveryLabel(InternationalDelivery("Canada")) == "International to Canada")
    println("Code-smell examples passed 10 assertions")
}
