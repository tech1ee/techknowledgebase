// API type-check fixture only. No model invocation is performed by compilation.
import Foundation
import FoundationModels

enum SummaryError: Error { case unavailable, emptyInput }

@available(macOS 26.0, iOS 26.0, visionOS 26.0, *)
func summarizeLocally(_ source: String) async throws -> String {
    guard !source.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
        throw SummaryError.emptyInput
    }
    let model = SystemLanguageModel.default
    guard case .available = model.availability else { throw SummaryError.unavailable }
    let session = LanguageModelSession(
        model: model,
        instructions: "Summarize the supplied text in two sentences. Do not invent missing facts."
    )
    try Task.checkCancellation()
    let response = try await session.respond(
        to: source,
        options: GenerationOptions(maximumResponseTokens: 128)
    )
    try Task.checkCancellation()
    return response.content
}
