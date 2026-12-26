import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.CoroutineStart
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.launch
import kotlinx.coroutines.runBlocking
import kotlinx.coroutines.flow.MutableSharedFlow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asSharedFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.collect
import kotlinx.coroutines.flow.take
import kotlinx.coroutines.flow.toList
import kotlinx.coroutines.channels.onFailure
import kotlinx.coroutines.channels.awaitClose
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.callbackFlow
import kotlin.properties.Delegates

private var assertionCount = 0

private fun expect(condition: Boolean) {
    check(condition)
    assertionCount++
}

fun interface ChangeObserver<T> {
    fun changed(before: T, after: T)
}

class Subscription(private val cancelAction: () -> Unit) : AutoCloseable {
    private var closed = false

    override fun close() {
        if (!closed) {
            closed = true
            cancelAction()
        }
    }
}

class ObservableState<T>(initial: T) {
    private var current = initial
    private var nextId = 0L
    private val observers = linkedMapOf<Long, ChangeObserver<T>>()

    val value: T get() = current

    fun subscribe(observer: ChangeObserver<T>): Subscription {
        val id = nextId++
        observers[id] = observer
        return Subscription { observers.remove(id) }
    }

    fun set(next: T) {
        val previous = current
        if (previous == next) return
        current = next
        observers.values.toList().forEach { it.changed(previous, next) }
    }
}

class Profile {
    val changes = mutableListOf<Pair<String, String>>()

    var name: String by Delegates.observable("Unknown") { _, old, new ->
        changes += old to new
    }

    var age: Int by Delegates.vetoable(0) { _, _, proposed ->
        proposed >= 0
    }
}

class CounterStore {
    private val mutableCount = MutableStateFlow(0)
    val count = mutableCount.asStateFlow()

    fun set(value: Int) {
        mutableCount.value = value
    }
}

suspend fun stateAndEventExamples() = coroutineScope {
    val state = MutableStateFlow(0)
    val seen = mutableListOf<Int>()
    val sawZero = CompletableDeferred<Unit>()
    val sawOne = CompletableDeferred<Unit>()
    val collector = launch {
        state.take(3).collect { value ->
            seen += value
            if (value == 0) sawZero.complete(Unit)
            if (value == 1) sawOne.complete(Unit)
        }
    }
    sawZero.await()
    state.value = 1
    sawOne.await()
    state.value = 2
    collector.join()

    val events = MutableSharedFlow<String>(replay = 0, extraBufferCapacity = 1)
    val emittedWithoutSubscriber = events.tryEmit("not retained")
    val received = mutableListOf<String>()
    val eventCollector = launch(start = CoroutineStart.UNDISPATCHED) {
        events.take(1).toList(received)
    }
    events.emit("delivered to active collector")
    eventCollector.join()

    expect(seen == listOf(0, 1, 2))
    expect(emittedWithoutSubscriber && events.replayCache.isEmpty())
    expect(received == listOf("delivered to active collector"))
}

interface IntListener {
    fun onValue(value: Int)
    fun onError(cause: Throwable)
}

interface IntSource {
    fun addListener(listener: IntListener)
    fun removeListener(listener: IntListener)
}

fun IntSource.values(): Flow<Int> = callbackFlow {
    val listener = object : IntListener {
        override fun onValue(value: Int) {
            trySend(value).onFailure { cause ->
                close(cause ?: IllegalStateException("Callback value could not be buffered"))
            }
        }

        override fun onError(cause: Throwable) {
            close(cause)
        }
    }

    addListener(listener)
    awaitClose { removeListener(listener) }
}

private class FakeIntSource : IntSource {
    private val listeners = linkedSetOf<IntListener>()
    val registered = CompletableDeferred<Unit>()
    val listenerCount: Int get() = listeners.size

    override fun addListener(listener: IntListener) {
        listeners += listener
        registered.complete(Unit)
    }

    override fun removeListener(listener: IntListener) {
        listeners -= listener
    }

    fun publish(value: Int) {
        listeners.toList().forEach { it.onValue(value) }
    }
}

fun main() = runBlocking {
    val state = ObservableState(0)
    val changes = mutableListOf<Pair<Int, Int>>()
    val subscription = state.subscribe { before, after -> changes += before to after }
    expect(state.value == 0)
    state.set(1)
    expect(state.value == 1 && changes == listOf(0 to 1))
    state.set(1)
    expect(changes.size == 1)
    subscription.close()
    subscription.close()
    state.set(2)
    expect(state.value == 2 && changes.size == 1)

    val profile = Profile()
    profile.name = "Ada"
    expect(profile.name == "Ada" && profile.changes == listOf("Unknown" to "Ada"))
    profile.name = "Ada"
    expect(profile.changes.size == 2 && profile.changes.last() == ("Ada" to "Ada"))
    profile.age = 9
    profile.age = -1
    expect(profile.age == 9)

    val store = CounterStore()
    expect(store.count.value == 0)
    store.set(4)
    expect(store.count.value == 4)
    stateAndEventExamples()

    val source = FakeIntSource()
    val received = mutableListOf<Int>()
    val collection = launch(start = CoroutineStart.UNDISPATCHED) {
        source.values().take(1).toList(received)
    }
    source.registered.await()
    expect(source.listenerCount == 1)
    source.publish(7)
    collection.join()
    expect(received == listOf(7))
    expect(source.listenerCount == 0)

    println("Observer contract checks: $assertionCount")
}
