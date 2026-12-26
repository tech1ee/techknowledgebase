import io.mockk.*
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.test.advanceUntilIdle
import kotlinx.coroutines.test.runTest

interface MessageGateway {
    suspend fun send(recipient: String, body: String)
}

interface ProfileRepository {
    suspend fun find(id: String): String?
}

class WelcomeService(
    private val profiles: ProfileRepository,
    private val gateway: MessageGateway,
) {
    suspend fun welcome(id: String): Boolean {
        val address = profiles.find(id) ?: return false
        gateway.send(address, "Welcome")
        return true
    }
}

class Mailer(private val gateway: MessageGateway) {
    suspend fun send(recipient: String, body: String) = gateway.send(recipient, body)
}

class Counter {
    var value = 0
    fun increment() { value += 1 }
}

object RuntimeIdentity {
    fun current(): String = "production"
}

class MockingStrategiesExamples {
    fun controlledAnswer() = runTest {
        val profiles = mockk<ProfileRepository>()
        val gateway = mockk<MessageGateway>()
        coEvery { profiles.find("member-7") } returns "ada@example.test"
        coEvery { gateway.send(any(), any()) } just Runs

        val welcomed = WelcomeService(profiles, gateway).welcome("member-7")

        check(welcomed)
        coVerify(exactly = 1) { gateway.send("ada@example.test", "Welcome") }
        confirmVerified(gateway)
    }

    fun captureTheCommand() = runTest {
        val gateway = mockk<MessageGateway>()
        val sent = slot<String>()
        coEvery { gateway.send(capture(sent), any()) } just Runs

        Mailer(gateway).send("ada@example.test", "Welcome")

        check(sent.captured == "ada@example.test")
        coVerify(exactly = 1) { gateway.send(any(), "Welcome") }
        confirmVerified(gateway)
    }

    fun relaxOnlyAUnitEffect() = runTest {
        val gateway = mockk<MessageGateway>(relaxUnitFun = true)
        gateway.send("ada@example.test", "Welcome")
        coVerify(exactly = 1) { gateway.send("ada@example.test", "Welcome") }
        confirmVerified(gateway)
    }

    fun spyRetainsRealBehavior() {
        val original = Counter()
        val spy = spyk(original)
        spy.increment()
        check(spy.value == 1)
        verify(exactly = 1) { spy.increment() }
    }

    fun objectMockHasAScopedLifetime() {
        check(RuntimeIdentity.current() == "production")
        mockkObject(RuntimeIdentity) {
            every { RuntimeIdentity.current() } returns "test"
            check(RuntimeIdentity.current() == "test")
            verify(exactly = 1) { RuntimeIdentity.current() }
        }
        check(RuntimeIdentity.current() == "production")
    }

    @OptIn(ExperimentalCoroutinesApi::class)
    fun coroutineDelayUsesVirtualTime() = runTest {
        val gateway = mockk<MessageGateway>()
        coEvery { gateway.send(any(), any()) } coAnswers { delay(1_000) }

        val sending = launch { gateway.send("ada@example.test", "Welcome") }
        advanceUntilIdle()
        sending.join()

        check(testScheduler.currentTime == 1_000L)
        coVerify(exactly = 1) { gateway.send("ada@example.test", "Welcome") }
        confirmVerified(gateway)
    }
}

fun main() {
    val examples = MockingStrategiesExamples()
    examples.controlledAnswer()
    examples.captureTheCommand()
    examples.relaxOnlyAUnitEffect()
    examples.spyRetainsRealBehavior()
    examples.objectMockHasAScopedLifetime()
    examples.coroutineDelayUsesVirtualTime()
    println("6 MockK scenarios passed")
}
