fun render(summary: Summary, style: String): String = when (style) {
    "compact" -> "${summary.title} [${summary.completed}/${summary.total}]"
    "sentence" -> "${summary.title}: ${summary.completed} of ${summary.total} items are complete."
    else -> error("Unknown style: $style")
}

enum class SummaryStyle { COMPACT, SENTENCE }

data class Summary(
    val title: String,
    val completed: Int,
    val total: Int
)

typealias SummaryFormatter = (Summary) -> String

fun detailedFormat(summary: Summary): String =
    "${summary.title}: ${summary.completed} of ${summary.total} items are complete."

val compactFormat: SummaryFormatter = { summary ->
    "${summary.title} [${summary.completed}/${summary.total}]"
}

class SummaryExporter(private val formatter: SummaryFormatter) {
    fun render(summary: Summary): String = formatter(summary)
}

val summary = Summary("Build", completed = 7, total = 10)
val sentence = SummaryExporter(::detailedFormat).render(summary)
val compact = SummaryExporter(compactFormat).render(summary)

fun prefixedFormat(prefix: String): SummaryFormatter = { summary ->
    "$prefix: ${summary.title} [${summary.completed}/${summary.total}]"
}

fun interface SummaryPolicy {
    fun format(summary: Summary): String
}

class Dashboard(private val policy: SummaryPolicy) {
    fun display(summary: Summary): String = policy.format(summary)
}

val dashboard = Dashboard(SummaryPolicy { summary ->
    "${summary.title} — ${summary.completed}/${summary.total}"
})

fun main() {
    val summary = Summary("Build", completed = 7, total = 10)
    check(SummaryExporter(::detailedFormat).render(summary) ==
        "Build: 7 of 10 items are complete.")
    check(SummaryExporter(compactFormat).render(summary) == "Build [7/10]")

    val configured = SummaryExporter(prefixedFormat("Daily"))
    check(configured.render(summary) == "Daily: Build [7/10]")

    val testPolicy: SummaryFormatter = { "fake output" }
    check(SummaryExporter(testPolicy).render(summary) == "fake output")

    val policy = SummaryPolicy { item -> "${item.title}: ${item.total - item.completed} remaining" }
    check(Dashboard(policy).display(summary) == "Build: 3 remaining")
    println("Strategy contract checks passed")
}
