data class DraftFlags(
    val isDraft: Boolean,
    val isUnderReview: Boolean,
    val isApproved: Boolean,
    val isPublished: Boolean,
    val isArchived: Boolean
)

val contradictory = DraftFlags(
    isDraft = true,
    isUnderReview = false,
    isApproved = true,
    isPublished = true,
    isArchived = false
)

sealed interface DocumentState {
    data object Draft : DocumentState
    data class Reviewing(val reviewerId: String) : DocumentState
    data object Approved : DocumentState
    data object Published : DocumentState
    data object Archived : DocumentState
}

sealed interface DocumentEvent {
    data class Submit(val reviewerId: String) : DocumentEvent
    data object RequestChanges : DocumentEvent
    data object Approve : DocumentEvent
    data object Publish : DocumentEvent
    data object Archive : DocumentEvent
}

sealed interface TransitionResult {
    data class Applied(val state: DocumentState) : TransitionResult
    data class Rejected(
        val state: DocumentState,
        val event: DocumentEvent
    ) : TransitionResult
}

fun transition(
    state: DocumentState,
    event: DocumentEvent
): TransitionResult = when (state) {
    DocumentState.Draft -> when (event) {
        is DocumentEvent.Submit ->
            TransitionResult.Applied(DocumentState.Reviewing(event.reviewerId))
        else -> TransitionResult.Rejected(state, event)
    }
    is DocumentState.Reviewing -> when (event) {
        DocumentEvent.RequestChanges -> TransitionResult.Applied(DocumentState.Draft)
        DocumentEvent.Approve -> TransitionResult.Applied(DocumentState.Approved)
        else -> TransitionResult.Rejected(state, event)
    }
    DocumentState.Approved -> when (event) {
        DocumentEvent.Publish -> TransitionResult.Applied(DocumentState.Published)
        else -> TransitionResult.Rejected(state, event)
    }
    DocumentState.Published -> when (event) {
        DocumentEvent.Archive -> TransitionResult.Applied(DocumentState.Archived)
        else -> TransitionResult.Rejected(state, event)
    }
    DocumentState.Archived -> TransitionResult.Rejected(state, event)
}

fun main() {
    val draft = DocumentState.Draft
    val submitted = transition(draft, DocumentEvent.Submit("reviewer-7"))
    check(submitted == TransitionResult.Applied(DocumentState.Reviewing("reviewer-7")))

    val invalidPublish = transition(draft, DocumentEvent.Publish)
    check(invalidPublish == TransitionResult.Rejected(draft, DocumentEvent.Publish))

    val reviewing = DocumentState.Reviewing("reviewer-7")
    check(transition(reviewing, DocumentEvent.RequestChanges) ==
        TransitionResult.Applied(DocumentState.Draft))
    check(transition(reviewing, DocumentEvent.Approve) ==
        TransitionResult.Applied(DocumentState.Approved))

    val published = transition(DocumentState.Approved, DocumentEvent.Publish)
    check(published == TransitionResult.Applied(DocumentState.Published))
    check(transition(DocumentState.Published, DocumentEvent.Archive) ==
        TransitionResult.Applied(DocumentState.Archived))
    check(transition(DocumentState.Archived, DocumentEvent.Submit("late")) ==
        TransitionResult.Rejected(DocumentState.Archived, DocumentEvent.Submit("late")))

    println("Document workflow transition checks passed")
}
