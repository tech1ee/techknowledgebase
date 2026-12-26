// src/test/kotlin/LedgerTest.kt
package concurrency

import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.launch
import kotlinx.coroutines.runBlocking
import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Assertions.assertThrows
import org.junit.jupiter.api.Test

class LedgerTest {
    @Test
    fun concurrentDepositsPreserveTheFinalBalance() = runBlocking {
        val ledger = Ledger()
        coroutineScope {
            repeat(100) {
                launch { ledger.deposit(1) }
            }
        }
        assertEquals(100L, ledger.balance())
    }

    @Test
    fun rejectsNegativeDepositWithoutChangingBalance() {
        val ledger = Ledger(10)
        assertThrows(IllegalArgumentException::class.java) {
            runBlocking { ledger.deposit(-1) }
        }
        assertEquals(10L, runBlocking { ledger.balance() })
    }

    @Test
    fun overflowDoesNotPublishAPartialBalance() {
        val ledger = Ledger(Long.MAX_VALUE)
        assertThrows(ArithmeticException::class.java) {
            runBlocking { ledger.deposit(1) }
        }
        assertEquals(Long.MAX_VALUE, runBlocking { ledger.balance() })
    }
}
