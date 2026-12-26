import io.github.resilience4j.circuitbreaker.CallNotPermittedException
import io.github.resilience4j.circuitbreaker.CircuitBreaker
import io.github.resilience4j.circuitbreaker.CircuitBreakerConfig
import io.github.resilience4j.kotlin.circuitbreaker.executeSuspendFunction
import io.github.resilience4j.kotlin.retry.executeSuspendFunction
import io.github.resilience4j.retry.Retry
import io.github.resilience4j.retry.RetryConfig
import io.ktor.client.HttpClient
import io.ktor.client.engine.mock.MockEngine
import io.ktor.client.engine.mock.respond
import io.ktor.client.plugins.HttpRequestRetry
import io.ktor.client.plugins.HttpTimeout
import io.ktor.client.request.get
import io.ktor.client.request.post
import io.ktor.client.statement.bodyAsText
import io.ktor.http.HttpMethod
import io.ktor.http.HttpStatusCode
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.sync.Semaphore
import kotlinx.coroutines.sync.withPermit
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.test.runCurrent
import java.io.IOException
import java.time.Duration
import kotlin.random.Random

class ReadAttemptTimeout : IOException("read attempt timed out")
private data class Completed<T>(val value: T)

suspend fun <T> readAttempt(timeoutMillis: Long, block: suspend () -> T): T {
    require(timeoutMillis > 0)
    val result = withTimeoutOrNull(timeoutMillis) { Completed(block()) }
    if (result == null) throw ReadAttemptTimeout()
    return result.value
}

suspend fun <T> retryRead(
    maxAttempts: Int,
    baseDelayMillis: Long = 20,
    maxDelayMillis: Long = 1000,
    sample: (Long) -> Long = { bound -> (Random.nextDouble() * bound).toLong() },
    block: suspend (Int) -> T
): T {
    require(maxAttempts > 0 && baseDelayMillis > 0 && maxDelayMillis > 0)
    var bound = minOf(baseDelayMillis, maxDelayMillis)
    for (attempt in 1..maxAttempts) {
        currentCoroutineContext().ensureActive()
        try {
            return block(attempt)
        } catch (e: CancellationException) {
            throw e
        } catch (e: IOException) {
            if (attempt == maxAttempts) throw e
            val wait = sample(bound)
            require(wait in 0..bound)
            delay(wait)
            bound = if (bound >= maxDelayMillis - bound) maxDelayMillis else bound * 2
        }
    }
    error("unreachable")
}

class TokenBucket(private val capacity: Double, private val perSecond: Double) {
    private var tokens = capacity
    private var last = 0.0
    init { require(capacity.isFinite() && capacity >= 1 && perSecond.isFinite() && perSecond > 0) }
    @Synchronized fun tryAcquire(nowSeconds: Double): Boolean {
        require(nowSeconds.isFinite() && nowSeconds >= last)
        tokens = minOf(capacity, tokens + (nowSeconds - last) * perSecond)
        last = nowSeconds
        if (tokens < 1) return false
        tokens -= 1
        return true
    }
}

data class Snapshot(val articles: List<String>, val refreshedAtMillis: Long)
sealed interface RefreshStatus {
    data object Idle : RefreshStatus
    data object Refreshing : RefreshStatus
    data object Fresh : RefreshStatus
    data object Unavailable : RefreshStatus
}
interface ArticleStore {
    val snapshots: StateFlow<Snapshot?>
    // A Room adapter must implement replacement in one database transaction.
    suspend fun replace(snapshot: Snapshot)
}
class ArticleRepository(
    private val store: ArticleStore,
    private val fetch: suspend () -> List<String>,
    private val now: () -> Long
) {
    val snapshots = store.snapshots
    private val status = MutableStateFlow<RefreshStatus>(RefreshStatus.Idle)
    val refreshStatus: StateFlow<RefreshStatus> = status
    // One refresh owner; callers coalesce or serialize refresh requests externally.
    suspend fun refresh() {
        status.value = RefreshStatus.Refreshing
        try {
            val rows = fetch()
            store.replace(Snapshot(rows, now()))
            status.value = RefreshStatus.Fresh
        } catch (e: CancellationException) {
            status.value = RefreshStatus.Idle
            throw e
        } catch (e: IOException) {
            status.value = RefreshStatus.Unavailable
        } finally {
            if (status.value == RefreshStatus.Refreshing) status.value = RefreshStatus.Idle
        }
    }
}

private var checks = 0
private fun verify(name: String, predicate: Boolean) {
    check(predicate) { name }; checks++; println("PASS $name")
}
private suspend inline fun <reified T : Throwable> throws(noinline block: suspend () -> Unit): T {
    try { block() } catch (e: Throwable) { if (e is T) return e else throw e }
    error("expected ${T::class.simpleName}")
}
private fun breaker(name: String): CircuitBreaker = CircuitBreaker.of(name,
    CircuitBreakerConfig.custom().slidingWindowSize(2).minimumNumberOfCalls(2)
        .failureRateThreshold(50f).permittedNumberOfCallsInHalfOpenState(1)
        .waitDurationInOpenState(Duration.ofSeconds(30))
        .recordExceptions(IOException::class.java).build())
private fun retry(name: String): Retry = Retry.of(name,
    RetryConfig.custom<Any>().maxAttempts(3).waitDuration(Duration.ZERO)
        .retryExceptions(IOException::class.java).build())

@OptIn(ExperimentalCoroutinesApi::class)
fun main() {
    runTest {
        var calls = 0
        val delays = mutableListOf<Long>()
        val result = retryRead(3, 10, 15, { delays.add(it); it }) {
            calls++; if (calls < 3) throw IOException(); "ready"
        }
        verify("retry attempt count and capped delays", result == "ready" && calls == 3 && delays == listOf(10L,15L) && testScheduler.currentTime == 25L)
        calls = 0
        throws<IllegalArgumentException> { retryRead(0) { calls++; "bad" } }
        verify("invalid attempts rejected before invocation", calls == 0)
        throws<IllegalStateException> { retryRead(3) { calls++; error("bug") } }
        verify("programming errors are not retried", calls == 1)
        val entered = CompletableDeferred<Unit>(); calls = 0
        val task = launch { retryRead(3) { calls++; entered.complete(Unit); awaitCancellation() } }
        entered.await(); task.cancelAndJoin()
        verify("parent cancellation is not retried", calls == 1 && task.isCancelled)
        var sideEffects = 0
        throws<ReadAttemptTimeout> { readAttempt(10) { sideEffects++; delay(20) } }
        verify("local timeout does not undo an earlier effect", sideEffects == 1)
        val nullable: String? = readAttempt(10) { null }
        verify("successful null differs from timed out", nullable == null)
        throws<TimeoutCancellationException> {
            withTimeout(5) { readAttempt(100) { awaitCancellation() } }
        }
        verify("outer deadline is not translated to retryable local timeout", true)
        calls = 0
        throws<TimeoutCancellationException> {
            withTimeout(15) { retryRead(5,10,10,{it}) { calls++; throw IOException() } }
        }
        verify("total deadline includes retry sleep", calls == 2)
        val permits = Semaphore(1); val held = CompletableDeferred<Unit>()
        val holder = launch { permits.withPermit { held.complete(Unit); awaitCancellation() } }
        held.await(); holder.cancelAndJoin()
        verify("cancellation releases semaphore permit", permits.availablePermits == 1)
        permits.acquire()
        val waiter = launch { permits.withPermit { error("must not enter") } }
        runCurrent(); waiter.cancelAndJoin(); permits.release()
        verify("cancelled waiter does not leak a permit", permits.availablePermits == 1)
        val one = Dispatchers.Default.limitedParallelism(1)
        val allEntered = CompletableDeferred<Unit>(); val release = CompletableDeferred<Unit>()
        var enteredCount = 0
        val jobs = List(3) { launch(one) { enteredCount++; if (enteredCount == 3) allEntered.complete(Unit); release.await() } }
        allEntered.await()
        verify("one execution lane still permits three suspended operations", enteredCount == 3)
        release.complete(Unit); jobs.joinAll()
        val bucket = TokenBucket(2.0, 2.0)
        verify("token bucket allows initial burst then rejects", bucket.tryAcquire(0.0) && bucket.tryAcquire(0.0) && !bucket.tryAcquire(0.0))
        verify("fractional refill survives rejected admission", !bucket.tryAcquire(0.25) && bucket.tryAcquire(0.5))
        throws<IllegalArgumentException> { bucket.tryAcquire(0.4) }
        verify("token bucket rejects a backwards clock", true)
        val b1 = breaker("attempts"); val r1 = retry("attempts"); calls = 0
        throws<CallNotPermittedException> {
            r1.executeSuspendFunction { b1.executeSuspendFunction { calls++; throw IOException() } }
        }
        verify("inner breaker sees individual attempts", calls == 2 && b1.state == CircuitBreaker.State.OPEN)
        val b2 = breaker("operations"); val r2 = retry("operations"); calls = 0
        throws<IOException> {
            b2.executeSuspendFunction { r2.executeSuspendFunction { calls++; throw IOException() } }
        }
        verify("outer breaker sees one exhausted operation", calls == 3 && b2.metrics.numberOfFailedCalls == 1 && b2.state == CircuitBreaker.State.CLOSED)
        b1.transitionToHalfOpenState()
        val probeEntered = CompletableDeferred<Unit>()
        val probe = launch { b1.executeSuspendFunction { probeEntered.complete(Unit); awaitCancellation() } }
        probeEntered.await()
        throws<CallNotPermittedException> { b1.executeSuspendFunction { "rejected" } }
        verify("half-open permits one simultaneous probe", b1.state == CircuitBreaker.State.HALF_OPEN)
        probe.cancelAndJoin()
        val probeResult = b1.executeSuspendFunction { "recovered" }
        verify("cancelled probe releases permission without counting a failure", probeResult == "recovered" && b1.state == CircuitBreaker.State.CLOSED)
        val store = object : ArticleStore {
            override val snapshots = MutableStateFlow<Snapshot?>(Snapshot(listOf("cached"), 0))
            override suspend fun replace(snapshot: Snapshot) { snapshots.value = snapshot }
        }
        val offline = ArticleRepository(store, { throw IOException() }, { 10 })
        offline.refresh()
        verify("offline refresh preserves data and reports unavailability", store.snapshots.value?.articles == listOf("cached") && offline.refreshStatus.value == RefreshStatus.Unavailable)
        ArticleRepository(store, { emptyList() }, { 20 }).refresh()
        verify("fresh empty data is a valid stored snapshot", store.snapshots.value == Snapshot(emptyList(),20))
        val refreshEntered = CompletableDeferred<Unit>()
        val repo = ArticleRepository(store, { refreshEntered.complete(Unit); awaitCancellation() }, {30})
        val refresh = launch { repo.refresh() }; refreshEntered.await(); refresh.cancelAndJoin()
        verify("refresh cancellation preserves snapshot and propagates", refresh.isCancelled && store.snapshots.value?.refreshedAtMillis == 20L && repo.refreshStatus.value == RefreshStatus.Idle)
    }
    runBlocking {
        var calls = 0
        val engine = MockEngine {
            calls++
            respond(if (calls < 3) "busy" else "ready",
                if (calls < 3) HttpStatusCode.ServiceUnavailable else HttpStatusCode.OK)
        }
        val client = HttpClient(engine) {
            install(HttpRequestRetry) {
                maxRetries = 2
                retryIf { request, response -> request.method == HttpMethod.Get && response.status == HttpStatusCode.ServiceUnavailable }
                retryOnExceptionIf { _, _ -> false }
                delayMillis { 0 }
            }
            install(HttpTimeout) { requestTimeoutMillis = 500 }
        }
        try {
            verify("Ktor two retries means three sends", client.get("https://fixture.invalid/read").bodyAsText() == "ready" && calls == 3)
            calls = 0
            verify("Ktor read-only policy does not retry POST", client.post("https://fixture.invalid/write").status == HttpStatusCode.ServiceUnavailable && calls == 1)
        } finally { client.close() }
    }
    println("KOTLIN_CHECKS=$checks")
}
