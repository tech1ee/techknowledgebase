package functional

import arrow.core.Either
import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Assertions.assertFalse
import org.junit.jupiter.api.Assertions.assertTrue
import org.junit.jupiter.api.Assertions.fail
import org.junit.jupiter.api.Test

class FunctionalExamplesTest {
    @Test
    fun normalizingTheSameInputProducesTheSameValue() {
        assertEquals("ada", normalizeLabel("  Ada  "))
        assertEquals(normalizeLabel("  Ada  "), normalizeLabel("  Ada  "))
    }

    @Test
    fun nullableDisplayPolicyIsExplicit() {
        assertEquals("Guest", displayName(null))
        assertEquals("Guest", displayName("  "))
        assertEquals("Ada", displayName(" Ada "))
    }

    @Test
    fun compositionRunsLeftFunctionBeforeRightFunction() {
        assertEquals("ada", normalizeUsingComposition(" Ada "))
        assertEquals(64, arithmeticCompositionFromThree())
    }

    @Test
    fun curryingCanFixOneArgument() {
        val startsWithKotlin = startsWithPrefix("Kotlin")
        assertTrue(startsWithKotlin("Kotlinx"))
        assertFalse(startsWithKotlin("Scala"))
    }

    @Test
    fun maybeMapAndFlatMapPreserveTheMissingCase() {
        val missing: Maybe<Int> = Maybe.Missing
        assertEquals(Maybe.Missing, missing.map { it + 1 })
        assertEquals(Maybe.Missing, missing.flatMap { Maybe.Present(it + 1) })
    }

    @Test
    fun maybeMapObeysFunctorLawsForSampleValues() {
        val original: Maybe<String> = Maybe.Present("Ada")
        val length: (String) -> Int = String::length
        val describe: (Int) -> String = { "length=$it" }
        assertEquals(original, original.map { it })
        assertEquals(original.map(length).map(describe), original.map { describe(length(it)) })
    }

    @Test
    fun maybeFlatMapObeysIdentityAndAssociativityForSampleValues() {
        val pure: (Int) -> Maybe<Int> = { Maybe.Present(it) }
        val text: (Int) -> Maybe<String> = { Maybe.Present("n=$it") }
        val length: (String) -> Maybe<Int> = { Maybe.Present(it.length) }
        val original = Maybe.Present(7)
        assertEquals(text(7), pure(7).flatMap(text))
        assertEquals(original, original.flatMap(pure))
        assertEquals(
            original.flatMap(text).flatMap(length),
            original.flatMap { value -> text(value).flatMap(length) }
        )
    }

    @Test
    fun maybeFlatMapDoesNotNestTheResult() {
        val parsed = Maybe.Present("42").flatMap { it.toIntOrNull()?.let(Maybe<Int>::Present) ?: Maybe.Missing }
        assertEquals(Maybe.Present(42), parsed)
    }

    @Test
    fun eagerCollectionPipelineAndFoldHandleEmptyInput() {
        assertEquals(listOf("ADA", "GRACE"), visibleLabels(listOf(" Ada ", "", "Grace")))
        assertEquals(0, countLongLabels(emptyList()))
        assertEquals(2, countLongLabels(listOf("Ada", "Grace", "Alan")))
    }

    @Test
    fun sequencePipelineTrimsFiltersAndLimitsResults() {
        assertEquals(
            listOf("Grace", "Katherine", "Margaret"),
            firstThreeLongLabels(listOf(" Ada ", " Grace ", "Katherine", "Margaret", "Dorothy"), 5)
        )
    }

    @Test
    fun fibonacciSequenceProducesValuesOnlyAsRequested() {
        assertEquals(listOf(0L, 1L, 1L, 2L, 3L, 5L, 8L, 13L, 21L, 34L), fibonacci().take(10).toList())
    }

    @Test
    fun firstShortCircuitConsumesOnlyRequiredElements() {
        var visited = 0
        val first = (1..20).asSequence().onEach { visited++ }.first { it == 3 }
        assertEquals(3, first)
        assertEquals(3, visited)
    }

    @Test
    fun scopeFunctionsReturnTheDocumentedValues() {
        assertEquals(Profile("Ada"), toProfile(RawProfile(" Ada ")))
        assertEquals(null, toProfile(null))
        val observed = mutableListOf<Int>()
        assertEquals(7, observeAndReturn(7, observed::add))
        assertEquals(listOf(7), observed)
    }

    @Test
    fun inlineTypeCheckAndCallbacksWork() {
        assertEquals("Ada", "Ada".asInstanceOrNull<String>())
        assertEquals(null, 42.asInstanceOrNull<String>())
        val events = mutableListOf<String>()
        callbackPair(after = { events += "after" }, task = { events += "task" }).run()
        assertEquals(listOf("task", "after"), events)
    }

    @Test
    fun arrowValidationReturnsAValueForValidFields() {
        val result = Registration(" Ada ", 37)
        assertTrue(result is Either.Right)
        if (result is Either.Right) {
            assertEquals("Ada", result.value.name)
            assertEquals(37, result.value.age)
        }
    }

    @Test
    fun arrowValidationAccumulatesIndependentFailures() {
        val result = Registration("  ", -1)
        assertTrue(result is Either.Left)
        if (result is Either.Left) {
            assertEquals(2, result.value.size)
            assertTrue(RegistrationProblem.BlankName in result.value)
            assertTrue(RegistrationProblem.InvalidAge(-1) in result.value)
        } else {
            fail("Invalid fields should be reported")
        }
    }
}
