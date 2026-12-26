object TextRules {
    fun isBlank(value: String): Boolean = value.isBlank()
}

interface UserFactory {
    fun fromEmail(email: String): User
}

class User private constructor(val name: String) {
    companion object : UserFactory {
        override fun fromEmail(email: String) =
            User(email.substringBefore('@'))
    }
}

object IdSequence {
    private val nextValue = java.util.concurrent.atomic.AtomicInteger(0)

    fun next(): Int = nextValue.incrementAndGet()
}

private var rendererInitializations = 0
private fun buildRenderer(): String {
    rendererInitializations++
    return "plain-text"
}

object ReportConfig {
    val renderer by lazy { buildRenderer() }
}

private fun computeValue() = "synchronized"
private fun computePureValue() = "published"
private fun computeThreadConfinedValue() = "confined"

private val synchronizedValue by lazy {
    computeValue()
}

private val publicationValue by lazy(LazyThreadSafetyMode.PUBLICATION) {
    computePureValue()
}

private val threadConfinedValue by lazy(LazyThreadSafetyMode.NONE) {
    computeThreadConfinedValue()
}

private var retryAttempts = 0
private val retryingValue by lazy {
    retryAttempts++
    if (retryAttempts == 1) error("temporary initialization failure")
    "ready"
}

object GlobalMessageSink {
    val published = mutableListOf<String>()
    fun publish(message: String) {
        published += message
    }
}

class HiddenReceiptService {
    fun send(message: String) {
        GlobalMessageSink.publish(message)
    }
}

fun interface MessageSink {
    fun publish(message: String)
}

class ReceiptService(private val sink: MessageSink) {
    fun send(message: String) = sink.publish(message)
}

class RecordingSink : MessageSink {
    val messages = mutableListOf<String>()
    override fun publish(message: String) {
        messages += message
    }
}

fun explicitInjectionExample() {
    val recording = RecordingSink()
    val service = ReceiptService(recording)
    service.send("ready")
    check(recording.messages == listOf("ready"))
}

fun main() {
    var checks = 0
    fun expect(condition: Boolean) {
        check(condition)
        checks++
    }

    expect(TextRules.isBlank("  "))
    expect(!TextRules.isBlank("text"))
    expect(User.fromEmail("ada@example.test").name == "ada")
    expect(IdSequence.next() == 1)
    expect(IdSequence.next() == 2)
    expect(rendererInitializations == 0)
    expect(ReportConfig.renderer == "plain-text")
    expect(rendererInitializations == 1)
    expect(synchronizedValue == "synchronized")
    expect(publicationValue == "published")
    expect(threadConfinedValue == "confined")
    HiddenReceiptService().send("hidden")
    expect(GlobalMessageSink.published == listOf("hidden"))
    try {
        retryingValue
        error("first lazy initialization should fail")
    } catch (expected: IllegalStateException) {
        expect(expected.message == "temporary initialization failure")
    }
    expect(retryingValue == "ready")
    expect(retryAttempts == 2)

    explicitInjectionExample()
    checks++
    val recording = RecordingSink()
    val service = ReceiptService(recording)
    service.send("ready")
    expect(recording.messages == listOf("ready"))
    val secondRecording = RecordingSink()
    ReceiptService(secondRecording).send("separate test")
    expect(secondRecording.messages == listOf("separate test"))
    expect(recording.messages == listOf("ready"))

    println("Singleton contract checks: $checks")
}
