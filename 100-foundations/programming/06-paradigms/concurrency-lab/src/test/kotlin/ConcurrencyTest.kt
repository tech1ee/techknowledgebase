// src/test/kotlin/ConcurrencyTest.kt
package concurrency

import java.util.concurrent.atomic.AtomicInteger
import kotlinx.coroutines.delay
import kotlinx.coroutines.runBlocking
import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Assertions.assertThrows
import org.junit.jupiter.api.Test

class ConcurrencyTest {
    @Test
    fun limitsInFlightWorkAndKeepsInputOrder() = runBlocking {
        val active = AtomicInteger()
        val peak = AtomicInteger()
        val result = boundedConcurrentMap((0 until 8).toList(), parallelism = 2) { value ->
            val now = active.incrementAndGet()
            peak.updateAndGet { previous -> maxOf(previous, now) }
            try {
                delay(5)
                value * value
            } finally {
                active.decrementAndGet()
            }
        }

        assertEquals(2, peak.get())
        assertEquals(listOf(0, 1, 4, 9, 16, 25, 36, 49), result)
    }

    @Test
    fun rejectsAZeroConcurrencyLimit() {
        assertThrows(IllegalArgumentException::class.java) {
            runBlocking { boundedConcurrentMap(listOf(1), 0) { it } }
        }
    }
}
