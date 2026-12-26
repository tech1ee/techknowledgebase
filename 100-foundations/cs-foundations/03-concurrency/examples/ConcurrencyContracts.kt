import java.util.concurrent.atomic.AtomicInteger
import kotlinx.coroutines.*
import kotlinx.coroutines.sync.Semaphore
import kotlinx.coroutines.sync.withPermit

private var checks = 0
private fun verify(value: Boolean, label: String) {
    check(value) { label }
    checks++
}

fun main() = runBlocking {
    val view = Dispatchers.Default.limitedParallelism(1)
    val events = mutableListOf<String>()
    for (i in 0 until 3) withContext(view) {
        events += "start$i"
        yield()
        events += "end$i"
    }
    verify(events == listOf("start0", "end0", "start1", "end1", "start2", "end2"),
        "withContext plus sequential calls does not launch independent operations")

    coroutineScope {
        val release = CompletableDeferred<Unit>()
        val allStarted = CompletableDeferred<Unit>()
        val started = AtomicInteger()
        val active = AtomicInteger()
        val maximum = AtomicInteger()
        val finished = AtomicInteger()
        val jobs = List(4) {
            launch(view) {
                val now = active.incrementAndGet()
                maximum.updateAndGet { old -> maxOf(old, now) }
                if (started.incrementAndGet() == 4) allStarted.complete(Unit)
                try { release.await() } finally { active.decrementAndGet() }
                finished.incrementAndGet()
            }
        }
        withTimeout(5000) { allStarted.await() }
        verify(started.get() == 4, "all four logical operations started through view1")
        verify(active.get() == 4 && maximum.get() == 4, "suspended logical lifetimes overlap despite view1")
        verify(finished.get() == 0, "controlled gate prevents completion")
        release.complete(Unit)
        jobs.joinAll()
        verify(active.get() == 0 && finished.get() == 4, "all owned operations joined and active count restored")
    }

    coroutineScope {
        val permits = Semaphore(2)
        val release = CompletableDeferred<Unit>()
        val firstWave = CompletableDeferred<Unit>()
        val started = AtomicInteger()
        val active = AtomicInteger()
        val maximum = AtomicInteger()
        val finished = AtomicInteger()
        val jobs = List(4) {
            launch(view) {
                permits.withPermit {
                    val now = active.incrementAndGet()
                    maximum.updateAndGet { old -> maxOf(old, now) }
                    if (started.incrementAndGet() == 2) firstWave.complete(Unit)
                    try { release.await() } finally { active.decrementAndGet() }
                    finished.incrementAndGet()
                }
            }
        }
        withTimeout(5000) { firstWave.await() }
        verify(started.get() == 2 && active.get() == 2, "two permits bound operations across suspension")
        verify(maximum.get() == 2 && finished.get() == 0, "queued operations do not enter protected lifetime")
        release.complete(Unit)
        jobs.joinAll()
        verify(started.get() == 4 && finished.get() == 4, "queued operations eventually run and join")
        verify(active.get() == 0 && maximum.get() <= 2, "full resource lifetime stays bounded")
        verify(permits.availablePermits == 2, "all resource permits returned")
    }

    coroutineScope {
        val entered = CompletableDeferred<Unit>()
        val cleaned = CompletableDeferred<Unit>()
        val child = launch(view) {
            try { entered.complete(Unit); awaitCancellation() }
            finally { cleaned.complete(Unit) }
        }
        withTimeout(5000) { entered.await() }
        child.cancelAndJoin()
        verify(child.isCancelled, "cancelAndJoin observes terminal cancellation")
        verify(cleaned.isCompleted, "child cleanup finished before joined scope continues")
    }

    var siblingCleaned = false
    var failureCaught = false
    try {
        coroutineScope {
            val entered = CompletableDeferred<Unit>()
            launch {
                try { entered.complete(Unit); awaitCancellation() }
                finally { siblingCleaned = true }
            }
            launch { entered.await(); error("owned child failure") }
        }
    } catch (expected: IllegalStateException) {
        failureCaught = expected.message == "owned child failure"
    }
    verify(failureCaught, "structured scope propagates the owned child failure")
    verify(siblingCleaned, "structured scope waits for cancelled sibling cleanup")
    println("{\"checks\":$checks,\"result\":\"OK\",\"view_limit\":1,\"view_only_inflight\":4,\"resource_limit\":2}")
}
