// src/main/kotlin/IoBoundary.kt
import java.io.IOException
import java.nio.file.Files
import java.nio.file.Path
import java.util.concurrent.CancellationException

fun readText(path: Path): Result<String> =
    try {
        Result.success(Files.readString(path))
    } catch (error: IOException) {
        Result.failure(error)
    }

suspend fun <Value> catchingIoPreservingCancellation(
    block: suspend () -> Value,
): Result<Value> = try {
    Result.success(block())
} catch (cancelled: CancellationException) {
    throw cancelled
} catch (io: IOException) {
    Result.failure(io)
}

