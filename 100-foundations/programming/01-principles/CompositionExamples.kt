package composition

import kotlin.properties.Delegates
import kotlin.reflect.KProperty

open class Animal(val name: String) {
    open fun sound(): String = "unknown"
    fun breathe(): String = "breathing"
}

class Dog(name: String) : Animal(name) {
    override fun sound(): String = "bark"
}

private class InstrumentedHashSet<E> : HashSet<E>() {
    var addCount = 0
        private set

    override fun add(element: E): Boolean {
        addCount++
        return super.add(element)
    }

    override fun addAll(elements: Collection<E>): Boolean {
        addCount += elements.size
        return super.addAll(elements)
    }
}

class InstrumentedSet<E>(private val inner: MutableSet<E>) : MutableSet<E> by inner {
    var successfulAdds = 0
        private set

    override fun add(element: E): Boolean {
        val changed = inner.add(element)
        if (changed) successfulAdds++
        return changed
    }

    override fun addAll(elements: Collection<E>): Boolean {
        var changed = false
        for (element in elements) {
            if (add(element)) changed = true
        }
        return changed
    }
}

interface Printer {
    fun printHeader()
    fun printBody()
    fun printAll() {
        printHeader()
        printBody()
    }
}

class CapturingPrinter : Printer {
    val lines = mutableListOf<String>()
    override fun printHeader() { lines += "=== Header ===" }
    override fun printBody() { lines += "Body" }
}

class CustomPrinter(private val printer: CapturingPrinter) : Printer by printer {
    override fun printHeader() { printer.lines += "*** Custom Header ***" }
}

sealed interface DeliveryResult {
    data class Accepted(val receiptId: String) : DeliveryResult
    data class Rejected(val reason: String) : DeliveryResult
    data object Queued : DeliveryResult
}

fun describe(result: DeliveryResult): String = when (result) {
    is DeliveryResult.Accepted -> "Accepted ${result.receiptId}"
    is DeliveryResult.Rejected -> "Rejected: ${result.reason}"
    DeliveryResult.Queued -> "Queued"
}

abstract class TextProcessor {
    fun process(input: String): String {
        require(input.isNotBlank()) { "Input must not be blank" }
        return transform(parse(input.trim()))
    }

    protected abstract fun parse(input: String): String
    protected abstract fun transform(parsed: String): String
}

class UppercaseProcessor : TextProcessor() {
    override fun parse(input: String): String = input
    override fun transform(parsed: String): String = parsed.uppercase()
}

class Settings {
    var changes = mutableListOf<String>()
    var theme: String by Delegates.observable("light") { _, old, new ->
        changes += "$old->$new"
    }
    var fontSize: Int by Delegates.vetoable(14) { _, _, new -> new in 8..72 }
    val configLoads = mutableListOf<String>()
    val config: String by lazy {
        configLoads += "loaded"
        "ready"
    }
}

class MapUser(private val values: Map<String, Any?>) {
    val name: String by values
}

private class TrimmedString {
    private var value = ""

    operator fun getValue(thisRef: Any?, property: KProperty<*>): String = value

    operator fun setValue(thisRef: Any?, property: KProperty<*>, newValue: String) {
        value = newValue.trim()
    }
}

class RegistrationForm {
    var username: String by TrimmedString()
}

fun main() {
    var assertions = 0
    fun verify(condition: Boolean) {
        check(condition)
        assertions++
    }

    val dog = Dog("Rex")
    verify(dog.sound() == "bark" && dog.breathe() == "breathing")

    val inherited = InstrumentedHashSet<String>()
    inherited.addAll(listOf("A", "B", "C"))
    verify(inherited.size == 3)
    verify(inherited.addCount == 6)

    val backing = mutableSetOf("existing")
    val composed = InstrumentedSet(backing)
    verify(composed.addAll(listOf("A", "A", "B")))
    verify(composed.size == 3)
    verify(composed.successfulAdds == 2)
    verify(!composed.addAll(listOf("A")))
    verify(composed.successfulAdds == 2)
    backing.add("external")
    verify("external" in composed && composed.successfulAdds == 2)

    val delegate = CapturingPrinter()
    val custom = CustomPrinter(delegate)
    custom.printAll()
    verify(delegate.lines == listOf("=== Header ===", "Body"))
    custom.printHeader()
    verify(delegate.lines.last() == "*** Custom Header ***")

    verify(describe(DeliveryResult.Accepted("R-17")) == "Accepted R-17")
    verify(describe(DeliveryResult.Rejected("invalid")) == "Rejected: invalid")
    verify(describe(DeliveryResult.Queued) == "Queued")
    verify(UppercaseProcessor().process(" hello ") == "HELLO")
    verify(runCatching { UppercaseProcessor().process(" ") }.exceptionOrNull() is IllegalArgumentException)

    val settings = Settings()
    verify(settings.configLoads.isEmpty())
    verify(settings.config == "ready" && settings.configLoads.size == 1)
    verify(settings.config == "ready" && settings.configLoads.size == 1)
    settings.theme = "dark"
    verify(settings.changes == listOf("light->dark"))
    settings.fontSize = 16
    verify(settings.fontSize == 16)
    settings.fontSize = 4
    verify(settings.fontSize == 16)
    verify(MapUser(mapOf("name" to "Ada")).name == "Ada")
    verify(runCatching { MapUser(emptyMap()).name }.exceptionOrNull() is NoSuchElementException)
    val form = RegistrationForm()
    form.username = "  Ada  "
    verify(form.username == "Ada")

    println("Java 17 inherited counter: ${inherited.addCount} for ${inherited.size} inserted values")
    println("Composed counter: ${composed.successfulAdds} successful additions")
    println("Delegated printAll header: ${delegate.lines.first()}")
    println("Contract assertions: $assertions")
}
