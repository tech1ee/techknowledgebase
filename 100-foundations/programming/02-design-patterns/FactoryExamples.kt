@JvmInline
value class UserId private constructor(val value: String) {
    companion object {
        fun parse(raw: String): UserId? {
            val normalized = raw.trim()
            return normalized.takeIf { it.isNotEmpty() }?.let(::UserId)
        }
    }
}

interface Exporter {
    fun render(document: String): String
}

class JsonExporter : Exporter {
    override fun render(document: String) = "{\"document\":\"$document\"}"
}

class TextExporter : Exporter {
    override fun render(document: String) = document
}

abstract class ExportJob {
    protected abstract fun createExporter(): Exporter

    fun export(document: String): String = createExporter().render(document)
}

class JsonExportJob : ExportJob() {
    override fun createExporter(): Exporter = JsonExporter()
}

class TextExportJob : ExportJob() {
    override fun createExporter(): Exporter = TextExporter()
}

interface Button {
    val theme: String
    fun label(): String
}

interface TextField {
    val theme: String
    fun placeholder(): String
}

interface ThemeFactory {
    fun button(text: String): Button
    fun textField(hint: String): TextField
}

private data class LightButton(private val text: String) : Button {
    override val theme = "light"
    override fun label() = text
}

private data class LightTextField(private val hint: String) : TextField {
    override val theme = "light"
    override fun placeholder() = hint
}

object LightThemeFactory : ThemeFactory {
    override fun button(text: String): Button = LightButton(text)
    override fun textField(hint: String): TextField = LightTextField(hint)
}

private data class DarkButton(private val text: String) : Button {
    override val theme = "dark"
    override fun label() = text
}

private data class DarkTextField(private val hint: String) : TextField {
    override val theme = "dark"
    override fun placeholder() = hint
}

object DarkThemeFactory : ThemeFactory {
    override fun button(text: String): Button = DarkButton(text)
    override fun textField(hint: String): TextField = DarkTextField(hint)
}

class LoginForm(private val components: ThemeFactory) {
    fun description(): String {
        val email = components.textField("Email")
        val submit = components.button("Sign in")
        check(email.theme == submit.theme) // a small family-contract check
        return "${email.theme}: ${email.placeholder()} / ${submit.label()}"
    }
}

fun interface Parser {
    fun parse(input: String): String
}

class ParserRegistry(constructors: Map<String, () -> Parser>) {
    private val constructors: Map<String, () -> Parser>

    init {
        val normalized = linkedMapOf<String, () -> Parser>()
        for ((name, constructor) in constructors) {
            require(name.isNotBlank()) { "Format name must not be blank" }
            require(normalized.put(name.lowercase(), constructor) == null) {
                "Duplicate format after case normalization: $name"
            }
        }
        this.constructors = normalized.toMap()
    }

    fun create(format: String): Parser =
        requireNotNull(constructors[format.lowercase()]) {
            "Unsupported format: $format"
        }.invoke()

    companion object {
        fun defaults() = ParserRegistry(
            mapOf(
                "json" to { Parser { input -> "json:$input" } },
                "csv" to { Parser { input -> "csv:$input" } }
            )
        )
    }
}

data class DirectUser(val name: String, val email: String)

fun main() {
    check(UserId.parse("  user-42 ")?.value == "user-42")
    check(UserId.parse(" \t ") == null)
    check(JsonExportJob().export("hello") == "{\"document\":\"hello\"}")
    check(TextExportJob().export("hello") == "hello")
    check(LoginForm(LightThemeFactory).description() == "light: Email / Sign in")
    check(LoginForm(DarkThemeFactory).description() == "dark: Email / Sign in")
    val registry = ParserRegistry.defaults()
    check(registry.create("JSON").parse("x") == "json:x")
    check(registry.create("csv").parse("a,b") == "csv:a,b")
    check(runCatching { registry.create("yaml") }.isFailure)
    check(runCatching {
        ParserRegistry(mapOf("JSON" to { Parser { it } }, "json" to { Parser { it } }))
    }.isFailure)
    check(DirectUser("Ada", "ada@example.test").name == "Ada")
    println("Factory contract checks: 11")
}
