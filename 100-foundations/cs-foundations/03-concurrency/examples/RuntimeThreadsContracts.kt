import java.util.concurrent.Callable
import java.util.concurrent.CompletableFuture
import java.util.concurrent.CountDownLatch
import java.util.concurrent.Executors
import java.util.concurrent.Future
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicBoolean
import kotlinx.coroutines.*

private val observations = mutableListOf<String>()
private fun verify(value: Boolean, label: String) {
    check(value) { label }
    observations += label
}

fun main() = runBlocking {
    val executorA = Executors.newSingleThreadExecutor { runnable -> Thread(runnable, "owned-carrier-A") }
    val executorB = Executors.newSingleThreadExecutor { runnable -> Thread(runnable, "owned-carrier-B") }
    val a = executorA.asCoroutineDispatcher()
    val b = executorB.asCoroutineDispatcher()
    val local = ThreadLocal.withInitial { "unset" }
    try {
        val firstCarrier = withContext(a) { Thread.currentThread() }
        val secondCarrier = withContext(b) { Thread.currentThread() }
        verify(firstCarrier !== secondCarrier, "two explicitly owned executors have distinct carrier threads")
        verify(withContext(a) { local.get() } == "unset", "carrier A starts with its own initial thread-local value")
        verify(withContext(b) { local.get() } == "unset", "carrier B starts with its own initial thread-local value")
        withContext(a) { local.set("raw-A") }
        verify(withContext(a) { local.get() } == "raw-A", "plain thread-local survives a completed context block on reused carrier A")
        verify(withContext(b) { local.get() } == "unset", "plain thread-local value is not automatically transferred to carrier B")
        withContext(a) { local.remove() }
        verify(withContext(a) { local.get() } == "unset", "explicit remove clears retained value on its carrier")
        withContext(a + local.asContextElement("request-context")) {
            verify(Thread.currentThread().name == "owned-carrier-A", "outer context executes on requested carrier A")
            verify(local.get() == "request-context", "context element installs request value on A")
            withContext(b) {
                verify(Thread.currentThread().name == "owned-carrier-B", "nested context executes on distinct carrier B")
                verify(local.get() == "request-context", "inherited context element installs value across carrier switch")
                val resume = CompletableDeferred<Unit>()
                val helper = launch { resume.complete(Unit) }
                verify(!resume.isCompleted, "owned single carrier keeps helper queued until current task suspends")
                resume.await()
                helper.join()
                verify(local.get() == "request-context", "context value remains valid after controlled suspension and resumption")
            }
            verify(local.get() == "request-context", "outer continuation regains its request context")
        }
        verify(withContext(a) { local.get() } == "unset", "carrier A's previous value is restored after context ends")
        verify(withContext(b) { local.get() } == "unset", "carrier B's previous value is restored after nested context ends")
        withContext(a) { local.remove() }
        withContext(b) { local.remove() }
    } finally {
        a.close(); b.close()
        verify(executorA.awaitTermination(5, TimeUnit.SECONDS), "owned carrier A executor terminates")
        verify(executorB.awaitTermination(5, TimeUnit.SECONDS), "owned carrier B executor terminates")
    }

    val pool = Executors.newSingleThreadExecutor { runnable -> Thread(runnable, "owned-single-worker") }
    val releaseOuter = CountDownLatch(1)
    val submitted = CompletableFuture<Future<Int>>()
    val innerRan = AtomicBoolean(false)
    try {
        val outer = pool.submit(Callable {
            val inner = pool.submit(Callable { innerRan.set(true); 7 })
            submitted.complete(inner)
            // Deliberately wait for an EXTERNAL release, never wait for the queued inner task.
            releaseOuter.await()
            1
        })
        val inner = submitted.get(5, TimeUnit.SECONDS)
        verify(!innerRan.get(), "queued task cannot run while sole pool worker is occupied")
        releaseOuter.countDown()
        verify(outer.get(5, TimeUnit.SECONDS) == 1 && inner.get(5, TimeUnit.SECONDS) == 7 && innerRan.get(),
            "external release lets both owned tasks complete without an actual deadlock")
    } finally {
        releaseOuter.countDown()
        pool.shutdownNow()
        verify(pool.awaitTermination(5, TimeUnit.SECONDS), "owned single-worker pool terminates")
    }
    println("{\"checks\":" + observations.size + ",\"result\":\"OK\",\"assertions\":[" +
        observations.joinToString(",") { "\"$it\"" } + "]}")
}
