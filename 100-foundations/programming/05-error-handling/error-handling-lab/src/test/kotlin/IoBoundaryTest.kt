// src/test/kotlin/IoBoundaryTest.kt
import java.io.IOException
import java.nio.file.Files
import java.util.concurrent.CancellationException
import kotlinx.coroutines.runBlocking
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertSame
import kotlin.test.assertIs

class IoBoundaryTest {
    private fun assertIsIOException(error: Throwable?) {
        assertIs<IOException>(error)
    }

    @Test
    fun existingFileReturnsText() {
        val path = Files.createTempFile("error-lab", ".txt")
        try {
            Files.writeString(path, "hello")
            assertEquals(Result.success("hello"), readText(path))
        } finally {
            Files.deleteIfExists(path)
        }
    }

    @Test
    fun missingFileIsAnIOExceptionFailure() {
        val path = Files.createTempDirectory("error-lab").resolve("missing.txt")
        try {
            val result = readText(path)
            assertIs<IOException>(result.exceptionOrNull())
        } finally {
            Files.deleteIfExists(path.parent)
        }
    }

    @Test
    fun suspendBoundaryRethrowsCancellationInsteadOfReturningFailure() = runBlocking {
        val signal = CancellationException("caller no longer needs this work")
        val thrown = assertFailsWith<CancellationException> {
            catchingIoPreservingCancellation<String> { throw signal }
        }
        assertSame(signal, thrown)
    }
}
