import java.util.concurrent.CountDownLatch
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger
import java.util.concurrent.atomic.AtomicReference
import kotlinx.coroutines.*
import kotlinx.coroutines.channels.Channel
import kotlinx.coroutines.channels.ClosedSendChannelException
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.Semaphore
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.sync.withPermit

private val labels = mutableListOf<String>()
private fun verify(value: Boolean, label: String) {
    check(value) { label }
    labels += label
}
private inline fun <reified T : Throwable> refuses(label: String, block: () -> Unit) {
    try { block() } catch (expected: Throwable) {
        verify(expected is T, label)
        return
    }
    error("Expected ${T::class.simpleName}: $label")
}
private data class PairState(val debit: Int, val credit: Int)

fun main() = runBlocking {
    withTimeout(15_000) {
        val broken = AtomicInteger()
        val read = CompletableDeferred<Unit>()
        val write = CompletableDeferred<Unit>()
        val readers = AtomicInteger()
        val jobs = List(2) {
            launch(start = CoroutineStart.UNDISPATCHED) {
                val old = broken.get()
                if (readers.incrementAndGet() == 2) read.complete(Unit)
                write.await()
                broken.set(old + 1)
            }
        }
        read.await()
        verify(broken.get() == 0, "both atomic reads precede either write")
        write.complete(Unit)
        jobs.joinAll()
        verify(broken.get() == 1, "atomic get and set do not compose into atomic increment")
        val fixed = AtomicInteger()
        List(2) { launch { fixed.incrementAndGet() } }.joinAll()
        verify(fixed.get() == 2, "atomic read-modify-write retains both increments")

        val debit = AtomicInteger(100)
        val credit = AtomicInteger(100)
        debit.addAndGet(-30)
        verify(debit.get() + credit.get() == 170, "two atomic fields expose a partial transfer")
        credit.addAndGet(30)
        verify(debit.get() + credit.get() == 200, "finished field updates restore the sum")
        val snapshot = AtomicReference(PairState(100, 100))
        val old = snapshot.get()
        verify(snapshot.compareAndSet(old, PairState(70, 130)), "CAS publishes one immutable pair")
        verify(snapshot.get().let { it.debit == 70 && it.credit == 130 }, "pair snapshot contains both changes")
        verify(!snapshot.compareAndSet(old, PairState(60, 140)), "stale expected reference is refused")

        val mutex = Mutex()
        val owner = Any()
        val other = Any()
        mutex.lock(owner)
        refuses<IllegalStateException>("same non-null owner token diagnoses reentry") { mutex.tryLock(owner) }
        verify(!mutex.tryLock(other), "different owner cannot acquire held mutex")
        refuses<IllegalStateException>("wrong owner token cannot unlock") { mutex.unlock(other) }
        verify(mutex.holdsLock(owner), "wrong unlock leaves original ownership intact")
        mutex.unlock(owner)
        refuses<IllegalStateException>("unlocking an unlocked mutex is refused") { mutex.unlock() }
        verify(mutex.tryLock(), "tryLock succeeds on free mutex")
        mutex.unlock()
        var entered = false
        mutex.lock()
        val waiter = launch(start = CoroutineStart.UNDISPATCHED) { mutex.withLock { entered = true } }
        verify(!waiter.isCompleted && !entered, "waiter suspends behind held mutex")
        waiter.cancelAndJoin()
        verify(waiter.isCancelled && !entered, "cancelled waiter never enters critical section")
        mutex.unlock()
        verify(mutex.tryLock(), "cancelled waiter does not consume next ownership")
        mutex.unlock()
        val holderEntered = CompletableDeferred<Unit>()
        val holder = launch(start = CoroutineStart.UNDISPATCHED) {
            mutex.withLock { holderEntered.complete(Unit); awaitCancellation() }
        }
        holderEntered.await()
        verify(mutex.isLocked, "withLock retains ownership while its action suspends")
        holder.cancelAndJoin()
        verify(!mutex.isLocked, "withLock cancellation releases ownership before join returns")
        refuses<IllegalArgumentException>("withLock propagates action failure") {
            mutex.withLock { throw IllegalArgumentException("owned failure") }
        }
        verify(!mutex.isLocked, "withLock action failure releases ownership")

        var left = 100
        var right = 100
        val partial = CompletableDeferred<Unit>()
        val finish = CompletableDeferred<Unit>()
        val writer = launch(start = CoroutineStart.UNDISPATCHED) {
            mutex.withLock {
                left -= 30
                partial.complete(Unit)
                finish.await()
                right += 30
            }
        }
        partial.await()
        var observed: PairState? = null
        val observer = launch(start = CoroutineStart.UNDISPATCHED) {
            mutex.withLock { observed = PairState(left, right) }
        }
        verify(!observer.isCompleted && observed == null, "reader using same mutex cannot see suspended partial update")
        finish.complete(Unit)
        joinAll(writer, observer)
        verify(observed == PairState(70, 130), "cooperating reader sees completed invariant")

        refuses<IllegalArgumentException>("kotlinx Semaphore requires positive capacity") { Semaphore(0) }
        val permits = Semaphore(1, acquiredPermits = 1)
        verify(permits.availablePermits == 0, "positive-capacity semaphore can start fully acquired")
        var acquired = false
        val blocked = launch(start = CoroutineStart.UNDISPATCHED) { permits.withPermit { acquired = true } }
        blocked.cancelAndJoin()
        verify(!acquired && permits.availablePermits == 0, "cancelled semaphore waiter does not steal permit")
        permits.release()
        verify(permits.availablePermits == 1, "release restores initially acquired permit")
        refuses<IllegalStateException>("semaphore over-release is refused") { permits.release() }
        val permitHolder = launch(start = CoroutineStart.UNDISPATCHED) {
            permits.withPermit { awaitCancellation() }
        }
        verify(permits.availablePermits == 0, "withPermit retains permit over suspension")
        permitHolder.cancelAndJoin()
        verify(permits.availablePermits == 1, "withPermit cancellation returns permit")
        permits.acquire()
        val order = mutableListOf<Int>()
        val queued = List(3) { i -> launch(start = CoroutineStart.UNDISPATCHED) { permits.withPermit { order += i } } }
        verify(order.isEmpty(), "three semaphore acquisitions queue while capacity is occupied")
        permits.release()
        queued.joinAll()
        verify(order == listOf(0, 1, 2), "known queued semaphore waiters resume in FIFO order")
        verify(permits.availablePermits == 1, "FIFO handoff leaves final permit returned")

        val channel = Channel<Int>(capacity = 1)
        try {
            channel.send(1)
            val second = launch(start = CoroutineStart.UNDISPATCHED) { channel.send(2) }
            verify(!second.isCompleted, "bounded channel backpressures second send")
            verify(channel.receive() == 1, "first queued item arrives first")
            second.join()
            channel.close()
            val drained = mutableListOf<Int>()
            for (item in channel) drained += item
            verify(drained == listOf(2), "normal close allows buffered item to drain")
            refuses<ClosedSendChannelException>("closed channel refuses new send") { channel.send(3) }
        } finally { channel.cancel() }
    }

    // Force an actual CAS retry in StateFlow.update, using only owned workers.
    val pool = Executors.newFixedThreadPool(2)
    val lambdaEntered = CountDownLatch(1)
    val releaseLambda = CountDownLatch(1)
    val attempts = AtomicInteger()
    val state = MutableStateFlow(0)
    try {
        val first = pool.submit {
            state.update { old ->
                if (attempts.incrementAndGet() == 1) {
                    lambdaEntered.countDown()
                    check(releaseLambda.await(5, TimeUnit.SECONDS))
                }
                old + 1
            }
        }
        check(lambdaEntered.await(5, TimeUnit.SECONDS))
        val second = pool.submit { state.update { it + 1 } }
        second.get(5, TimeUnit.SECONDS)
        verify(state.value == 1, "second update commits while first transform is paused")
        releaseLambda.countDown()
        first.get(5, TimeUnit.SECONDS)
        verify(state.value == 2, "StateFlow update retries against committed value")
        verify(attempts.get() == 2, "one logical update can evaluate transform twice")
    } finally {
        releaseLambda.countDown()
        pool.shutdownNow()
        check(pool.awaitTermination(5, TimeUnit.SECONDS))
    }
    verify(pool.isTerminated, "owned StateFlow workers terminate")
    val encoded = labels.joinToString(",") { "\"$it\"" }
    println("{\"checks\":${labels.size},\"result\":\"OK\",\"flow_transform_attempts\":${attempts.get()},\"assertions\":[$encoded]}")
}
