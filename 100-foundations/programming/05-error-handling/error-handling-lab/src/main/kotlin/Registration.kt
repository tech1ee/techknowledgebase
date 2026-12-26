// src/main/kotlin/Registration.kt
sealed interface RegistrationFailure {
    data object InvalidEmail : RegistrationFailure
    data object AddressAlreadyUsed : RegistrationFailure
}

data class Account(val normalizedEmail: String)

fun register(email: String, existingEmails: Set<String>): Outcome<Account, RegistrationFailure> {
    val normalized = email.trim().lowercase()
    if (!normalized.contains("@")) {
        return Outcome.Rejected(RegistrationFailure.InvalidEmail)
    }
    if (normalized in existingEmails) {
        return Outcome.Rejected(RegistrationFailure.AddressAlreadyUsed)
    }
    return Outcome.Success(Account(normalized))
}
