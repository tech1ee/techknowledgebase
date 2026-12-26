import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Job
import kotlinx.coroutines.cancelAndJoin
import kotlinx.coroutines.launch
import kotlinx.coroutines.runBlocking
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlinx.coroutines.yield
import kotlinx.coroutines.channels.awaitClose
import kotlinx.coroutines.channels.onFailure
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.callbackFlow
import kotlinx.coroutines.flow.take
import kotlinx.coroutines.flow.toList
import kotlin.coroutines.resume
import kotlin.coroutines.resumeWithException


@JvmInline
value class Celsius(val degrees: Double)

interface TemperatureSource {
    fun currentTemperature(): Celsius
}

class LegacyThermometer {
    fun readFahrenheit(): Double = 68.0
}

class ThermometerAdapter(
    private val legacy: LegacyThermometer
) : TemperatureSource {
    override fun currentTemperature(): Celsius =
        Celsius((legacy.readFahrenheit() - 32.0) * 5.0 / 9.0)
}

class TemperatureDisplay(private val source: TemperatureSource) {
    fun label(): String = "${source.currentTemperature().degrees} °C"
}


open class LegacyCounter {
    fun readOldCount(): Int = 7
}

interface CountSource {
    fun count(): Int
}

class CounterClassAdapter : LegacyCounter(), CountSource {
    override fun count(): Int = readOldCount()
}

class CounterObjectAdapter(
    private val counter: LegacyCounter
) : CountSource {
    override fun count(): Int = counter.readOldCount()
}


@JvmInline
value class Fahrenheit(val degrees: Double)

fun Fahrenheit.toCelsius(): Celsius =
    Celsius((degrees - 32.0) * 5.0 / 9.0)


interface EventSink {
    fun publish(name: String)
}

class QueueEventSink : EventSink {
    private val queued = mutableListOf<String>()
    override fun publish(name: String) { queued.add(name) }
    fun pending(): List<String> = queued.toList()
}

class ForwardingEventSink(sink: EventSink) : EventSink by sink


data class Profile(val id: String)

interface ProfileCallback {
    fun onSuccess(profile: Profile)
    fun onFailure(error: Throwable)
}

fun interface CancelRequest {
    fun cancel()
}

interface LegacyProfileApi {
    fun fetch(id: String, callback: ProfileCallback): CancelRequest
}

suspend fun LegacyProfileApi.awaitProfile(id: String): Profile =
    suspendCancellableCoroutine { continuation ->
        val request = fetch(id, object : ProfileCallback {
            override fun onSuccess(profile: Profile) = continuation.resume(profile)
            override fun onFailure(error: Throwable) = continuation.resumeWithException(error)
        })
        continuation.invokeOnCancellation { request.cancel() }
    }


interface SignalListener {
    fun onSignal(value: String)
}

interface SignalSource {
    fun register(listener: SignalListener)
    fun unregister(listener: SignalListener)
}

@OptIn(kotlinx.coroutines.ExperimentalCoroutinesApi::class)
fun SignalSource.signals(): Flow<String> = callbackFlow {
    val listener = object : SignalListener {
        override fun onSignal(value: String) {
            trySend(value).onFailure { error ->
                // This adapter chooses to close the flow on failed delivery.
                close(CancellationException("Signal was not accepted"))
            }
        }
    }

    register(listener)
    awaitClose { unregister(listener) }
}


class ImmediateProfileApi : LegacyProfileApi {
    override fun fetch(id: String, callback: ProfileCallback): CancelRequest {
        callback.onSuccess(Profile(id))
        return CancelRequest { }
    }
}

class FailedProfileApi : LegacyProfileApi {
    override fun fetch(id: String, callback: ProfileCallback): CancelRequest {
        callback.onFailure(IllegalStateException("offline"))
        return CancelRequest { }
    }
}

class ControlledProfileApi : LegacyProfileApi {
    var cancelled = false
    override fun fetch(id: String, callback: ProfileCallback): CancelRequest =
        CancelRequest { cancelled = true }
}

class TwoSignalSource : SignalSource {
    var registrations = 0
    var removals = 0
    override fun register(listener: SignalListener) {
        registrations++
        listener.onSignal("first")
        listener.onSignal("second")
    }
    override fun unregister(listener: SignalListener) { removals++ }
}

fun main() = runBlocking {
    val display = TemperatureDisplay(ThermometerAdapter(LegacyThermometer()))
    check(display.label() == "20.0 °C")
    val fahrenheit = Fahrenheit(212.0)
    check(kotlin.math.abs(fahrenheit.toCelsius().degrees - 100.0) < 0.000001)
    check(CounterClassAdapter().count() == 7)
    check(CounterObjectAdapter(LegacyCounter()).count() == 7)

    val queue = QueueEventSink()
    ForwardingEventSink(queue).publish("created")
    check(queue.pending() == listOf("created"))

    check(ImmediateProfileApi().awaitProfile("p-1") == Profile("p-1"))
    val failed = try {
        FailedProfileApi().awaitProfile("p-error")
        false
    } catch (error: IllegalStateException) {
        error.message == "offline"
    }
    check(failed)

    val controlled = ControlledProfileApi()
    val waiting: Job = launch { controlled.awaitProfile("p-2") }
    yield()
    waiting.cancelAndJoin()
    check(controlled.cancelled)

    val source = TwoSignalSource()
    check(source.signals().take(2).toList() == listOf("first", "second"))
    check(source.registrations == 1 && source.removals == 1)
    println("Adapter contract checks: 10")
}
