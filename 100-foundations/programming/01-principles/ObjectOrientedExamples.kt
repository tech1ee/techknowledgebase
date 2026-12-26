// Published chapter snippets in source order, followed by deterministic contract assertions.
class Account(initialMinorUnits: Long = 0) {
    var balanceMinorUnits: Long = initialMinorUnits
        private set

    init {
        require(initialMinorUnits >= 0) { "An opening balance cannot be negative" }
    }

    fun deposit(amountMinorUnits: Long) {
        require(amountMinorUnits > 0) { "Deposit must be positive" }
        // Kotlin/JVM: fail instead of silently wrapping when a Long overflows.
        balanceMinorUnits = Math.addExact(balanceMinorUnits, amountMinorUnits)
    }

    fun withdraw(amountMinorUnits: Long): Boolean {
        require(amountMinorUnits > 0) { "Withdrawal must be positive" }
        if (amountMinorUnits > balanceMinorUnits) return false
        balanceMinorUnits -= amountMinorUnits
        return true
    }
}

class TaskBoard {
    private val mutableTasks = mutableListOf<String>()

    val tasks: List<String>
        get() = mutableTasks.toList() // A snapshot; changes do not affect the board.

    fun add(task: String) {
        require(task.isNotBlank())
        mutableTasks.add(task)
    }
}

data class User(val id: Long, val displayName: String)

fun dataClassCopyExample() {
    val original = User(7, "Mina")
    val renamed = original.copy(displayName = "Mina A.")
    check(original.displayName == "Mina")
    check(renamed.displayName == "Mina A.")
}

open class BaseRepository {
    open fun save(record: String): String = "saved: $record"

    fun validate(record: String) {
        require(record.isNotBlank())
    }
}

class UserRepository : BaseRepository() {
    override fun save(record: String): String = "user ${super.save(record)}"
}

abstract class Shape {
    abstract fun area(): Double
}

class Rectangle(private val width: Double, private val height: Double) : Shape() {
    init {
        require(width >= 0 && height >= 0)
    }

    override fun area(): Double = width * height
}

open class EditableSequence<E> {
    protected val elements = mutableListOf<E>()

    fun addAt(index: Int, value: E) {
        elements.add(index, value)
    }
}

class InheritedStack<E> : EditableSequence<E>() {
    fun push(value: E) = elements.add(value)
    fun pop(): E = elements.removeAt(elements.lastIndex)
}

fun inheritedStackCounterexample(): List<Int> {
    val stack = InheritedStack<Int>()
    stack.push(1)
    stack.push(2)
    stack.addAt(1, 3) // A caller can bypass the stack's push/pop API.
    return listOf(stack.pop(), stack.pop(), stack.pop())
}

class Stack<E> {
    private val elements = mutableListOf<E>()

    val size: Int get() = elements.size

    fun push(value: E) {
        elements.add(value)
    }

    fun pop(): E {
        check(elements.isNotEmpty()) { "Cannot pop an empty stack" }
        return elements.removeAt(elements.lastIndex)
    }

    fun peek(): E {
        check(elements.isNotEmpty()) { "Cannot peek at an empty stack" }
        return elements.last()
    }
}

interface Logger {
    fun log(message: String)
    fun error(message: String)
}

class ConsoleLogger : Logger {
    override fun log(message: String) = println("LOG: $message")
    override fun error(message: String) = System.err.println("ERROR: $message")
}

class PrefixLogger(
    private val delegate: Logger,
    private val prefix: String
) : Logger by delegate {
    override fun log(message: String) = delegate.log("$prefix $message")
}

interface MessageChannel {
    fun deliver(message: String): String
}

class EmailChannel : MessageChannel {
    override fun deliver(message: String) = "email: $message"
}

class ConsoleChannel : MessageChannel {
    override fun deliver(message: String) = "console: $message"
}

fun notify(channel: MessageChannel, message: String): String =
    channel.deliver(message)

val outputs = listOf(
    notify(EmailChannel(), "Build finished"),
    notify(ConsoleChannel(), "Build finished")
)

fun String.label(): String = "text: $this"

open class Parent
class Child : Parent()

fun Parent.kind(): String = "parent extension"
fun Child.kind(): String = "child extension"

val value: Parent = Child()
val extensionResult = value.kind() // "parent extension": static receiver type

data class Money(val minorUnits: Long, val currency: String) {
    operator fun plus(other: Money): Money {
        require(currency == other.currency) { "Currencies must match" }
        return Money(Math.addExact(minorUnits, other.minorUnits), currency)
    }
}

val subtotal = Money(1_000, "USD")
val shipping = Money(250, "USD")
val total = subtotal + shipping

class Repository<T : Any> {
    private val items = mutableListOf<T>()

    fun add(item: T) {
        items.add(item)
    }

    fun find(predicate: (T) -> Boolean): T? = items.find(predicate)
    fun snapshot(): List<T> = items.toList()
}

interface Cache<K, V : Any> {
    fun get(key: K): V?
    fun put(key: K, value: V)
    fun contains(key: K): Boolean

    fun getOrPut(key: K, create: () -> V): V {
        if (contains(key)) return requireNotNull(get(key))
        return create().also { put(key, it) }
    }
}

class MemoryCache<K, V : Any> : Cache<K, V> {
    private val entries = mutableMapOf<K, V>()

    override fun get(key: K): V? = entries[key]
    override fun put(key: K, value: V) { entries[key] = value }
    override fun contains(key: K): Boolean = entries.containsKey(key)
}

sealed interface LoadState<out T> {
    data object Loading : LoadState<Nothing>
    data class Success<T>(val value: T) : LoadState<T>
    data class Failure(val message: String) : LoadState<Nothing>
}

fun <T> describe(state: LoadState<T>): String = when (state) {
    LoadState.Loading -> "loading"
    is LoadState.Success -> "loaded"
    is LoadState.Failure -> "failed: ${state.message}"
}

class RecordingLogger : Logger {
    val messages = mutableListOf<String>()
    override fun log(message: String) { messages.add("LOG: $message") }
    override fun error(message: String) { messages.add("ERROR: $message") }
}

fun main() {
    val account = Account()
    account.deposit(1_250)
    check(account.balanceMinorUnits == 1_250L)
    check(account.withdraw(250))
    check(!account.withdraw(2_000))
    check(account.balanceMinorUnits == 1_000L)
    check(runCatching { Account(Long.MAX_VALUE).deposit(1) }.exceptionOrNull() is ArithmeticException)

    val board = TaskBoard()
    board.add("review")
    val snapshot = board.tasks
    check(snapshot == listOf("review"))
    check(runCatching { (snapshot as MutableList<String>).add("external") }.isFailure || board.tasks == listOf("review"))
    dataClassCopyExample()

    check(UserRepository().save("42") == "user saved: 42")
    check(Rectangle(3.0, 4.0).area() == 12.0)
    check(inheritedStackCounterexample() == listOf(2, 3, 1))

    val stack = Stack<Int>()
    stack.push(1); stack.push(2)
    check(stack.peek() == 2 && stack.pop() == 2 && stack.pop() == 1 && stack.size == 0)
    check(runCatching { stack.pop() }.isFailure)

    val recorder = RecordingLogger()
    PrefixLogger(recorder, "build").log("finished")
    PrefixLogger(recorder, "build").error("failed")
    check(recorder.messages == listOf("LOG: build finished", "ERROR: failed"))

    check(outputs == listOf("email: Build finished", "console: Build finished"))
    check(extensionResult == "parent extension")
    check(total == Money(1_250, "USD"))
    check(runCatching { subtotal + Money(10, "EUR") }.isFailure)

    val repository = Repository<String>()
    repository.add("alpha"); repository.add("beta")
    check(repository.find { it.startsWith("b") } == "beta")
    check(repository.snapshot() == listOf("alpha", "beta"))

    val cache: Cache<String, String> = MemoryCache()
    var creations = 0
    check(cache.getOrPut("a") { creations++; "value" } == "value")
    check(cache.getOrPut("a") { creations++; "unused" } == "value")
    check(creations == 1)

    check(describe(LoadState.Loading) == "loading")
    check(describe(LoadState.Success(1)) == "loaded")
    check(describe(LoadState.Failure("offline")) == "failed: offline")

    println("OOP contract checks: 25")
}
