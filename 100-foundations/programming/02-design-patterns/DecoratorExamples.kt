import java.nio.file.Files
import java.nio.file.Path
import java.util.zip.GZIPInputStream

interface TextSource {
    fun read(): String
}

class FixedTextSource(private val text: String) : TextSource {
    override fun read(): String = text
}

class BracketDecorator(private val delegate: TextSource) : TextSource {
    override fun read(): String = "[${delegate.read()}]"
}

class SuffixDecorator(
    private val delegate: TextSource,
    private val suffix: String
) : TextSource {
    override fun read(): String = delegate.read() + suffix
}

class CountingTextSource(private val delegate: TextSource) : TextSource by delegate {
    var calls: Int = 0
        private set

    override fun read(): String {
        calls++
        return delegate.read()
    }
}

class TraceTextSource(
    private val delegate: TextSource,
    private val events: MutableList<String>
) : TextSource {
    override fun read(): String {
        events += "before"
        return try {
            delegate.read().also { events += "after" }
        } catch (failure: IllegalStateException) {
            events += "failed"
            throw failure
        }
    }
}

class MemoizingTextSource(private val delegate: TextSource) : TextSource {
    private var cached: String? = null

    override fun read(): String = cached ?: delegate.read().also { cached = it }
}

interface Renderer {
    fun heading(): String
    fun body(): String
    fun render(): String
}

class BasicRenderer : Renderer {
    override fun heading(): String = "Default heading"
    override fun body(): String = "<p>Body</p>"
    override fun render(): String = "<h1>${heading()}</h1>${body()}"
}

class BrandedRenderer(private val delegate: Renderer) : Renderer by delegate {
    override fun heading(): String = "Branded heading"
}

class ExplicitBrandedRenderer(private val delegate: Renderer) : Renderer {
    override fun heading(): String = "Branded heading"
    override fun body(): String = delegate.body()
    override fun render(): String = "<h1>${heading()}</h1>${body()}"
}

fun TextSource.hasText(): Boolean = read().isNotEmpty()

fun bufferedGzipInput(path: Path) =
    Files.newInputStream(path).let(::GZIPInputStream).buffered()

fun main() {
    val base = FixedTextSource("report")
    val suffixFirst: TextSource = BracketDecorator(SuffixDecorator(base, ".gz"))
    val bracketsFirst: TextSource = SuffixDecorator(BracketDecorator(base), ".gz")

    check(suffixFirst.read() == "[report.gz]")
    check(bracketsFirst.read() == "[report].gz")

    val renderer = BrandedRenderer(BasicRenderer())
    check(renderer.heading() == "Branded heading")
    check(renderer.render() == "<h1>Default heading</h1><p>Body</p>")
    check(ExplicitBrandedRenderer(BasicRenderer()).render() == "<h1>Branded heading</h1><p>Body</p>")

    val source = FixedTextSource("file")
    check(BracketDecorator(SuffixDecorator(source, "!")).read() == "[file!]")
    check(SuffixDecorator(BracketDecorator(source), "!").read() == "[file]!")

    val counted = CountingTextSource(source)
    val events = mutableListOf<String>()
    val traced = TraceTextSource(counted, events)
    check(traced.read() == "file")
    check(events == listOf("before", "after") && counted.calls == 1)

    val failureEvents = mutableListOf<String>()
    val failing = TraceTextSource(object : TextSource {
        override fun read(): String = error("source unavailable")
    }, failureEvents)
    check(runCatching { failing.read() }.isFailure)
    check(failureEvents == listOf("before", "failed"))

    val memoizedCounter = CountingTextSource(source)
    val memoized = MemoizingTextSource(memoizedCounter)
    check(memoized.read() == "file" && memoized.read() == "file")
    check(memoizedCounter.calls == 1)

    val branded = BrandedRenderer(BasicRenderer())
    check(branded.heading() == "Branded heading")
    check(branded.render() == "<h1>Default heading</h1><p>Body</p>")
    check(ExplicitBrandedRenderer(BasicRenderer()).render() == "<h1>Branded heading</h1><p>Body</p>")
    check(source.hasText())
    println("Decorator contract checks: 12")
}
