package functional

sealed interface Maybe<out A> {
    data object Missing : Maybe<Nothing>
    data class Present<out A>(val value: A) : Maybe<A>
}

fun <A, B> Maybe<A>.map(transform: (A) -> B): Maybe<B> =
    when (this) {
        Maybe.Missing -> Maybe.Missing
        is Maybe.Present -> Maybe.Present(transform(value))
    }

fun <A, B> Maybe<A>.flatMap(transform: (A) -> Maybe<B>): Maybe<B> =
    when (this) {
        Maybe.Missing -> Maybe.Missing
        is Maybe.Present -> transform(value)
    }
