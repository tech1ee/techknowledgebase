// src/test/kotlin/UserGreetingTest.kt
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertNull

class UserGreetingTest {
    @Test
    fun `component greets a name returned by its repository`() {
        val component = UserGreeting(FakeUserRepository(mapOf("u-1" to "Ada")))

        assertEquals("Hello, Ada", component.greeting("u-1"))
    }

    @Test
    fun `component returns null when the repository has no user`() {
        val component = UserGreeting(FakeUserRepository(emptyMap()))

        assertNull(component.greeting("missing"))
    }
}
