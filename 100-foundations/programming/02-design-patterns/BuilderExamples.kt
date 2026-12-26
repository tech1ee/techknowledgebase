import java.net.URI
import java.util.ArrayList
import java.util.Collections

data class ServiceConfig(
    val baseUri: URI,
    val timeoutMillis: Long = 5_000,
    val maxAttempts: Int = 3
) {
    init {
        require(baseUri.scheme == "https" && baseUri.host != null)
        require(timeoutMillis in 1..60_000)
        require(maxAttempts in 1..10)
    }
}

fun configExample(): ServiceConfig = ServiceConfig(
    baseUri = URI.create("https://api.example.test"),
    timeoutMillis = 2_000
)

data class Team(val name: String, val members: List<String>)

fun copyExample(): Pair<Team, Team> {
    val input = mutableListOf("Ada")
    val original = Team("Core", input)
    val renamed = original.copy(name = "Platform")
    input += "Grace"
    check(renamed.members == listOf("Ada", "Grace"))

    val snapshot = Team("Snapshot", input.toList())
    input += "Lin"
    check(snapshot.members == listOf("Ada", "Grace"))
    return renamed to snapshot
}

data class Attachment(val fileName: String)

class EmailDraft {
    var from: String = ""
    var to: String = ""
    var subject: String = ""
    val attachments = mutableListOf<Attachment>()

    fun attach(item: Attachment) {
        attachments += item
    }
}

fun scopeFunctionExample(): EmailDraft = EmailDraft().apply {
    from = "noreply@example.test"
    to = "reader@example.test"
    subject = "Receipt"
    attach(Attachment("receipt.pdf"))
}

fun stdlibBuilderExample(
    isProduction: Boolean,
    title: String,
    includePremium: Boolean,
    premiumItems: List<String>
): Triple<Map<String, String>, String, List<String>> {
    val settings = buildMap<String, String> {
        put("host", "localhost")
        if (isProduction) put("tls", "required")
    }

    val summary = buildString {
        append("Environment: ")
        append(if (isProduction) "production" else "development")
        append("; page title: ")
        append(title)
    }

    val items = buildList {
        add("base")
        if (includePremium) addAll(premiumItems)
    }
    return Triple(settings, summary, items)
}

data class RequestHeader(val name: String, val value: String)

class HttpRequest private constructor(
    val uri: URI,
    headers: List<RequestHeader>
) {
    val headers: List<RequestHeader> =
        Collections.unmodifiableList(ArrayList(headers))

    class Builder(private val uri: URI) {
        private val headers = mutableListOf<RequestHeader>()

        fun addHeader(name: String, value: String) = apply {
            require(name.isNotBlank())
            headers += RequestHeader(name, value)
        }

        fun build(): HttpRequest {
            require(uri.scheme == "https" && uri.host != null)
            return HttpRequest(uri, headers)
        }
    }
}

fun requestBuilderExample(): HttpRequest {
    val builder = HttpRequest.Builder(URI.create("https://api.example.test/users"))
        .addHeader("Accept", "application/json")
        .addHeader("X-Trace", "one")
    val request = builder.build()
    builder.addHeader("X-Trace", "two")
    check(request.headers.size == 2)
    return request
}

enum class UserField(val sql: String) {
    ID("id"), EMAIL("email"), STATUS("status")
}

data class PreparedQuery(val sql: String, val parameters: List<Any?>)

class UserQueryBuilder {
    private var fields: List<UserField>? = null
    private var hasUsersTable = false
    private var status: String? = null
    private var rowLimit: Int? = null

    fun select(vararg columns: UserField) = apply {
        require(columns.isNotEmpty())
        fields = columns.toList()
    }

    fun fromUsers() = apply { hasUsersTable = true }
    fun withStatus(value: String) = apply { status = value }
    fun limit(value: Int) = apply {
        require(value in 1..1_000)
        rowLimit = value
    }

    fun build(): PreparedQuery {
        check(hasUsersTable) { "Choose a source table" }
        val projection = fields ?: error("Choose at least one column")
        val parameters = mutableListOf<Any?>()
        val sql = buildString {
            append("SELECT ")
            append(projection.joinToString(", ") { it.sql })
            append(" FROM users")
            status?.let {
                append(" WHERE status = ?")
                parameters += it
            }
            rowLimit?.let { append(" LIMIT ").append(it) }
        }
        return PreparedQuery(sql, Collections.unmodifiableList(ArrayList(parameters)))
    }
}

fun queryBuilderExample(): PreparedQuery {
    val query = UserQueryBuilder()
        .select(UserField.ID, UserField.EMAIL)
        .fromUsers()
        .withStatus("' OR 1=1 --")
        .limit(20)
        .build()
    check(query.sql == "SELECT id, email FROM users WHERE status = ? LIMIT 20")
    check(query.parameters == listOf("' OR 1=1 --"))
    return query
}

sealed interface PageNode {
    data class Heading(val text: String) : PageNode
    data class Paragraph(val text: String) : PageNode
}

data class Page(val title: String, val body: List<PageNode>)

@DslMarker
annotation class PageDsl

@PageDsl
class PageBuilder {
    private var titleValue: String? = null
    private val nodes = mutableListOf<PageNode>()

    fun title(value: String) {
        require(value.isNotBlank())
        titleValue = value
    }

    fun body(block: BodyBuilder.() -> Unit) {
        nodes += BodyBuilder().apply(block).finish()
    }

    fun build(): Page {
        val title = titleValue ?: error("A page title is required")
        return Page(title, Collections.unmodifiableList(ArrayList(nodes)))
    }
}

@PageDsl
class BodyBuilder {
    private val nodes = mutableListOf<PageNode>()

    fun heading(text: String) {
        require(text.isNotBlank())
        nodes += PageNode.Heading(text)
    }

    fun paragraph(text: String) {
        nodes += PageNode.Paragraph(text)
    }

    fun finish(): List<PageNode> = Collections.unmodifiableList(ArrayList(nodes))
}

fun page(block: PageBuilder.() -> Unit): Page =
    PageBuilder().apply(block).build()

fun pageExample(): Page = page {
    title("Request help")
    body {
        heading("Create a request")
        paragraph("Choose a category and describe the issue.")
        // title("Wrong receiver") is rejected as an implicit outer DSL call.
    }
}

data class ClientConfig @JvmOverloads constructor(
    val endpoint: String = "https://api.example.test",
    val timeoutSeconds: Int = 5,
    val retries: Int = 2
)

fun main() {
    val config = configExample()
    check(config.maxAttempts == 3)
    check(runCatching { ServiceConfig(URI.create("http://unsafe.example.test")) }.isFailure)
    val (renamed, snapshot) = copyExample()
    check(renamed.name == "Platform" && snapshot.name == "Snapshot")
    check(scopeFunctionExample().attachments.single().fileName == "receipt.pdf")
    val (settings, summary, items) = stdlibBuilderExample(true, "Request help", true, listOf("gold", "platinum"))
    check(settings["host"] == "localhost" && settings["tls"] == "required")
    check(summary == "Environment: production; page title: Request help")
    check(items == listOf("base", "gold", "platinum"))
    check(requestBuilderExample().headers.size == 2)
    check(queryBuilderExample().parameters.single() == "' OR 1=1 --")
    check(pageExample().body.first() == PageNode.Heading("Create a request"))
    check(runCatching { page { body { heading("Missing title") } } }.isFailure)
    check(runCatching { UserQueryBuilder().fromUsers().build() }.isFailure)
    check(runCatching { UserQueryBuilder().select(UserField.ID).build() }.isFailure)
    check(runCatching { UserQueryBuilder().limit(0) }.isFailure)
    println("Builder contract checks: 19")
}
