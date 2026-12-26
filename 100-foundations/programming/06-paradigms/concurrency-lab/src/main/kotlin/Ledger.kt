// src/main/kotlin/Ledger.kt
package concurrency

import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock

class Ledger(initialBalance: Long = 0) {
    private val mutex = Mutex()
    private var balance = initialBalance

    init {
        require(initialBalance >= 0) { "initial balance must not be negative" }
    }

    suspend fun deposit(amount: Long) {
        require(amount >= 0) { "deposit must not be negative" }
        mutex.withLock {
            balance = Math.addExact(balance, amount)
        }
    }

    suspend fun balance(): Long = mutex.withLock { balance }
}
