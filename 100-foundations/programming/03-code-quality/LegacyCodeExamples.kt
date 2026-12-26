class LegacyLabelFormatter {
    fun format(raw: String?): String =
        if (raw == null) "unknown" else raw.trim().replace('_', ' ')
}

fun LegacyLabelFormatter.formatForDisplay(raw: String?): String =
    format(raw).ifBlank { "(unnamed)" }

fun interface MessageSink {
    fun send(message: String)
}

class NotificationService(private val sink: MessageSink) {
    fun notifyUser(name: String) = sink.send("Hello, $name")
}

fun <T> observed(block: () -> T, record: (Boolean) -> Unit): T {
    var succeeded = false
    try {
        return block().also { succeeded = true }
    } finally {
        record(succeeded)
    }
}

fun interface ProfileReader {
    fun lookup(id: String): String?
}

class RoutedProfileReader(
    private val legacy: ProfileReader,
    private val modern: ProfileReader,
    private val useModern: (String) -> Boolean
) : ProfileReader {
    override fun lookup(id: String): String? =
        if (useModern(id)) modern.lookup(id) else legacy.lookup(id)
}

class KotlinFacade @JvmOverloads constructor(
    val prefix: String,
    val punctuation: String = "!"
) {
    companion object {
        @JvmStatic fun version(): String = "v1"
        @JvmField val defaultPrefix: String = "Hello"
    }

    @JvmOverloads
    fun greet(name: String, ending: String = punctuation): String =
        "$prefix, $name$ending"
}

fun main() {
    val legacy = LegacyLabelFormatter()
    check(legacy.format(null) == "unknown")
    check(legacy.format("  Ada  ") == "Ada")
    check(legacy.format("   ") == "") // observed baseline, not a product requirement
    check(legacy.formatForDisplay("   ") == "(unnamed)")

    val messages = mutableListOf<String>()
    val service = NotificationService(MessageSink(messages::add))
    service.notifyUser("Ada")
    check(messages == listOf("Hello, Ada"))

    var outcome: Boolean? = null
    check(observed({ 7 }, { outcome = it }) == 7)
    check(outcome == true)
    check(runCatching { observed<Int>({ error("expected") }, { outcome = it }) }.isFailure)
    check(outcome == false)

    val route = RoutedProfileReader(
        legacy = ProfileReader { "old:$it" },
        modern = ProfileReader { "new:$it" },
        useModern = { it.startsWith("m-") }
    )
    check(route.lookup("l-1") == "old:l-1")
    check(route.lookup("m-1") == "new:m-1")
    check(KotlinFacade("Welcome").greet("Ada") == "Welcome, Ada!")
    println("Kotlin legacy-code examples passed 12 assertions")
}
