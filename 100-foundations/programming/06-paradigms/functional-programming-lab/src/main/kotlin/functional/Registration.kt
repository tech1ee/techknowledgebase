package functional

import arrow.core.Either
import arrow.core.NonEmptyList
import arrow.core.raise.ExperimentalRaiseAccumulateApi
import arrow.core.raise.accumulate
import arrow.core.raise.either
import arrow.core.raise.ensureOrAccumulate

sealed interface RegistrationProblem {
    data object BlankName : RegistrationProblem
    data class InvalidAge(val value: Int) : RegistrationProblem
}

class Registration private constructor(val name: String, val age: Int) {
    companion object {
        @OptIn(ExperimentalRaiseAccumulateApi::class)
        operator fun invoke(
            name: String,
            age: Int
        ): Either<NonEmptyList<RegistrationProblem>, Registration> = either {
            accumulate {
                ensureOrAccumulate(name.isNotBlank()) { RegistrationProblem.BlankName }
                ensureOrAccumulate(age in 0..130) { RegistrationProblem.InvalidAge(age) }
                Registration(name.trim(), age)
            }
        }
    }
}
