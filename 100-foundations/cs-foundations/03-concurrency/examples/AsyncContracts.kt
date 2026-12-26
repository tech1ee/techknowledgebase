import java.util.concurrent.atomic.AtomicInteger
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.*

private var checks = 0
private fun verify(condition: Boolean, label: String) { check(condition) {label}; checks++ }

suspend fun retainedValue(seed: Int, gate: CompletableDeferred<Unit>): Int {
    val retained = seed + 1
    gate.await()
    return retained * 2
}

fun main() = runBlocking {
    withTimeout(15_000) {
        val gate = CompletableDeferred<Unit>()
        var completed = false
        val caller = async(start = CoroutineStart.UNDISPATCHED) {
            val result = retainedValue(20, gate) // Direct call, no await keyword.
            completed = true
            result
        }
        verify(!completed && !caller.isCompleted, "direct suspend call waits for its gated result")
        gate.complete(Unit)
        verify(caller.await() == 42 && completed, "nested suspend call resumes with retained local")

        var calls = 0
        val function: suspend () -> Int = { calls++; 7 }
        verify(calls == 0, "creating suspend lambda does not execute it")
        verify(function() == 7 && calls == 1, "invoking suspend lambda executes it")
        val lazy = async(start = CoroutineStart.LAZY) { calls++; 8 }
        verify(calls == 1 && !lazy.isActive, "lazy Deferred does not start at construction")
        verify(lazy.await() == 8 && calls == 2, "await starts lazy Deferred and observes result")

        val starts = mutableListOf<String>()
        val release = CompletableDeferred<Unit>()
        val first = async(start = CoroutineStart.UNDISPATCHED) { starts += "first"; release.await(); 1 }
        val second = async(start = CoroutineStart.UNDISPATCHED) { starts += "second"; release.await(); 2 }
        verify(starts == listOf("first", "second"), "both owned operations reach gate before either result is awaited")
        release.complete(Unit)
        verify(first.await() + second.await() == 3, "awaiting started tasks sequentially preserves prior overlap")

        val blockFinished = CompletableDeferred<Unit>()
        val childRelease = CompletableDeferred<Unit>()
        val owner = async(start = CoroutineStart.UNDISPATCHED) {
            coroutineScope {
                launch(start = CoroutineStart.UNDISPATCHED) { childRelease.await() }
                blockFinished.complete(Unit)
                9
            }
        }
        blockFinished.await()
        verify(!owner.isCompleted, "coroutineScope waits for child after block reaches its end")
        childRelease.complete(Unit)
        verify(owner.await() == 9, "scope completes after owned child completion")

        supervisorScope {
            val siblingRelease = CompletableDeferred<Unit>()
            val sibling = async(start = CoroutineStart.UNDISPATCHED) { siblingRelease.await(); 10 }
            val failed = async<Int> { error("expected supervised failure") }
            var observed = false
            try { failed.await() } catch (failure: IllegalStateException) { observed = failure.message == "expected supervised failure" }
            verify(observed, "supervised async failure is explicitly observed by await")
            verify(sibling.isActive && !sibling.isCancelled, "supervisor child failure does not cancel sibling")
            siblingRelease.complete(Unit)
            verify(sibling.await() == 10, "supervised sibling completes under its owner")
        }

        var startsCold = 0
        val cold = flow { startsCold++; emit(1); emit(2) }
        verify(startsCold == 0, "flow builder is cold before collection")
        verify(cold.toList() == listOf(1, 2) && cold.toList() == listOf(1, 2) && startsCold == 2,
            "two cold collections execute producer twice")

        val unbufferedGate = CompletableDeferred<Unit>()
        val collectorEntered = CompletableDeferred<Unit>()
        val emitted = AtomicInteger()
        val plain = launch {
            flow {
                emit(1)
                emitted.incrementAndGet()
                emit(2)
            }.collect { value ->
                if (value == 1) { collectorEntered.complete(Unit); unbufferedGate.await() }
            }
        }
        collectorEntered.await()
        verify(emitted.get() == 0, "unbuffered emit does not finish while collector action is suspended")
        unbufferedGate.complete(Unit); plain.join()
        verify(emitted.get() == 1, "producer resumes after downstream action completes")

        val downstream = CompletableDeferred<Unit>()
        val entered = CompletableDeferred<Unit>()
        val thirdAttempted = CompletableDeferred<Unit>()
        val count = AtomicInteger()
        val items = mutableListOf<Int>()
        val buffered = launch {
            flow {
                for (value in 1..3) {
                    if (value == 3) thirdAttempted.complete(Unit)
                    emit(value)
                    count.incrementAndGet()
                }
            }.buffer(1).collect { value ->
                items += value
                if (value == 1) { entered.complete(Unit); downstream.await() }
            }
        }
        entered.await(); thirdAttempted.await()
        verify(count.get() == 2 && items == listOf(1), "buffer1 permits one queued item while first collector action waits")
        downstream.complete(Unit); buffered.join()
        verify(count.get() == 3 && items == listOf(1, 2, 3), "buffered flow drains all finite items in order")

        val state = MutableStateFlow(0)
        val seen = mutableListOf<Int>()
        val firstSeen = CompletableDeferred<Unit>()
        val collectNext = CompletableDeferred<Unit>()
        val lastSeen = CompletableDeferred<Unit>()
        val collector = launch(start = CoroutineStart.UNDISPATCHED) {
            state.collect { value ->
                seen += value
                if (value == 0) { firstSeen.complete(Unit); collectNext.await() }
                if (value == 2) lastSeen.complete(Unit)
            }
        }
        firstSeen.await(); state.value = 1; state.value = 2
        verify(seen == listOf(0), "paused state collector cannot consume intermediate changes")
        collectNext.complete(Unit); lastSeen.await()
        collector.cancelAndJoin()
        verify(seen == listOf(0, 2), "StateFlow collector sees latest state and skips intermediate state")
        verify(collector.isCancelled && collector.isCompleted, "infinite state collection has explicit cancellation and join")
    }
    println("{\"checks\":$checks,\"result\":\"OK\"}")
}
