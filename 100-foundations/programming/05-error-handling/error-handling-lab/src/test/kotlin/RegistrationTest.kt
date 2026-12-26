// src/test/kotlin/RegistrationTest.kt
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertIs

class RegistrationTest {
    @Test
    fun invalidAddressIsADomainOutcome() {
        assertEquals(
            Outcome.Rejected(RegistrationFailure.InvalidEmail),
            register("not-an-address", emptySet()),
        )
    }

    @Test
    fun duplicateAddressIsDistinctFromInvalidInput() {
        assertEquals(
            Outcome.Rejected(RegistrationFailure.AddressAlreadyUsed),
            register("ada@example.test", setOf("ada@example.test")),
        )
    }

    @Test
    fun acceptedAddressIsNormalized() {
        val result = register(" Ada@Example.Test ", emptySet())
        assertEquals(Outcome.Success(Account("ada@example.test")), result)
    }

    @Test
    fun sealedWhenMapsEveryOutcome() {
        val result = register("ada@example.test", emptySet())
        val message = when (result) {
            is Outcome.Success -> "accepted: " + result.value.normalizedEmail
            is Outcome.Rejected -> "rejected: " + result.reason
        }
        assertIs<Outcome.Success<Account>>(result)
        assertEquals("accepted: ada@example.test", message)
    }
}
