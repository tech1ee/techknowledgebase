// src/main/kotlin/Concurrency.kt
package concurrency

import kotlinx.coroutines.async
import kotlinx.coroutines.awaitAll
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.sync.Semaphore

suspend fun <Input, Output> boundedConcurrentMap(
    inputs: List<Input>,
    parallelism: Int,
    transform: suspend (Input) -> Output,
): List<Output> {
    require(parallelism > 0) { "parallelism must be positive" }
    return coroutineScope {
        val permits = Semaphore(parallelism)
        inputs.map { input ->
            async {
                permits.acquire()
                try {
                    transform(input)
                } finally {
                    permits.release()
                }
            }
        }.awaitAll()
    }
}
