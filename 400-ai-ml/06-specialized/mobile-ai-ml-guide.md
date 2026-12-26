---
title: "Mobile AI: on-device models, runtime choices, and application lifecycle"
created: 2025-12-29
type: guide
status: published
lang: en
sources_checked: 2026-10-27
tags:
  - mobile
  - topic/ai-ml
  - on-device
  - production
  - type/guide
  - level/intermediate
modified: 2026-10-27
reading_time: 29
difficulty: 6
related:
  - "../01-foundations/ai-ml-overview-v2.md"
  - "../05-production/local-llms-self-hosting.md"
  - "../../200-platforms/android/01-fundamentals/android-overview.md"
  - "../05-production/llm-inference-optimization.md"
---

# Mobile AI: make the model a dependable application component

An on-device summarizer works in a demonstration, then fails for a user whose model assets have not finished downloading. Another user backgrounds the app during generation. A third starts a new request before the old one finishes and sees an obsolete answer replace the new draft. These are application-lifecycle failures, even when the underlying model is capable.

Mobile AI combines model behavior with device constraints and user interaction. The product must decide when a model is available, where computation occurs, how resources are owned, and what the interface shows when work is cancelled or incomplete. A fast inference call is useful only inside that larger contract.

Read [AI and Machine Learning](../01-foundations/ai-ml-overview-v2.md) for the model-development context and [Local LLMs and self-hosting](../05-production/local-llms-self-hosting.md) for artifacts and runtimes. [LLM Inference Optimization](../05-production/llm-inference-optimization.md) explains memory and scheduling, while [Multimodal AI](../03-advanced/multimodal-ai-guide.md) explains image, audio, and video evidence. This chapter focuses on the additional decisions introduced by phones, tablets, and other constrained clients.

## Start with a product capability, not a parameter count

A mobile feature may classify an image, detect an object, transcribe speech, rank search results, summarize text, or run a conversational model. A compact task-specific model can be more suitable than a general language model when the task has a stable input and output contract. Conversely, a language model can help when users express requests in varied ways or the output needs flexible composition.

Define the feature's acceptance criteria before choosing a runtime. For a note summarizer, measure whether important facts survive, whether unsupported details appear, how long users wait, and how cancellation behaves. For camera recognition, include motion blur, low light, orientation, and the rate at which frames arrive. For speech, include interruptions, noisy environments, and microphone permission changes.

On-device inference means the model computation occurs on the device. It does not imply that model acquisition, telemetry, retrieval, or every fallback is offline. A hybrid feature may process some data locally and send other data remotely. Make that route explicit in the product behavior and controls; a silent cloud fallback can violate the reason the user chose a local feature.

### System-provided models and app-managed models differ

A system-provided model can reduce application download size and let the platform manage assets and execution. The application depends on device eligibility, operating-system support, region or language availability, model readiness, quotas, and the platform's update lifecycle. It may not control the exact model weights or version.

An app-managed model gives the developer more control over the artifact and evaluation version. The app must arrange download, integrity checking, storage, compatibility, loading, and retirement. It also carries more responsibility for memory and runtime packaging. Neither approach is inherently the correct default: choose according to the feature, supported devices, and operational control you need.

| Decision | System-provided model | App-managed model |
|---|---|---|
| Artifact ownership | Platform chooses and updates the model | Application pins and distributes an artifact |
| Availability | Runtime capability check is essential | Installed assets and runtime compatibility must be checked |
| Download footprint | Assets may be managed outside the app | Model and tokenizer can dominate feature size |
| Evaluation | Recheck across platform/model updates | Recheck every artifact and runtime release |
| Resource control | Platform applies its scheduling and limits | App controls more settings but owns more failure modes |

## Choose the runtime path by model and platform

The following is a dated orientation, checked on 2026-10-27. It is not a ranking of universal speed or quality. Confirm the exact model, operators, device, operating system, and backend before committing to a path.

| Path | Useful role | Important distinction |
|---|---|---|
| Apple Foundation Models | Access to platform language-model capabilities | Select the model and check availability; framework membership alone does not establish local execution |
| ML Kit GenAI | System-managed Gemini Nano capabilities on supported Android devices | Device support, model readiness, task API, and quotas are part of the contract |
| LiteRT and LiteRT-LM | App-integrated inference, including supported generative models | General model execution and an LLM orchestration layer are different surfaces |
| Core ML | Apple-platform model execution and conversion | Compute-unit configuration permits placement; it does not prove every operation uses the Neural Engine |
| ExecuTorch | Exported PyTorch models with supported mobile backends | Export, operator support, backend lowering, and runtime packaging must agree |
| ONNX Runtime Mobile | ONNX model execution with suitable execution providers | Provider support and graph partitioning determine actual acceleration |
| llama.cpp or MLX paths | Supported language-model execution in appropriate client environments | Model format and platform support differ; they are not drop-in replacements for every mobile ML task |

The primary references are [Apple Foundation Models](https://developer.apple.com/documentation/foundationmodels), [ML Kit GenAI](https://developers.google.com/ml-kit/genai), [LiteRT-LM](https://github.com/google-ai-edge/LiteRT-LM), [Core ML Tools](https://apple.github.io/coremltools/docs-guides/source/overview-coremltools.html), [ExecuTorch Android](https://docs.pytorch.org/executorch/stable/using-executorch-android.html), and [ONNX Runtime Mobile](https://onnxruntime.ai/docs/tutorials/mobile/). Read their compatibility and lifecycle sections as well as quickstarts.

A model file extension is not a performance guarantee. GGUF, ONNX, a Core ML package, an ExecuTorch program, and a LiteRT model describe different serialization or execution ecosystems. Quantization format, tensor layout, operator implementation, and preprocessing must match the selected runtime. Renaming a file does not convert it.

### Android has multiple routes

ML Kit's GenAI APIs expose system-managed capabilities through AICore on supported devices. The [Prompt API documentation](https://developers.google.com/ml-kit/genai/prompt/android), checked on this date, marks that API as beta and describes text and image-plus-text input with text or structured output. AICore can enforce per-application inference quotas. A device being “an Android phone” is not sufficient evidence that a particular model or feature is ready.

LiteRT-LM provides a different route for integrating supported generative models and runtimes. Task-specific ML Kit APIs or MediaPipe components can still be appropriate for perception features. Choose the abstraction that fits the task rather than forcing every camera, speech, or text feature through a general prompt API.

Android's [NNAPI documentation](https://developer.android.com/ndk/guides/neuralnetworks) states that NNAPI was deprecated in Android 15. Deprecation does not mean every existing invocation instantly stops working, but new architecture decisions should use current supported runtime and acceleration paths. The device's vendor SDK and the runtime's delegates or backends need their own compatibility checks.

### Apple model selection is an execution boundary

Apple's [Foundation Models guide](https://developer.apple.com/documentation/foundationmodels/generating-content-and-performing-tasks-with-foundation-models) describes checking `SystemLanguageModel.default.availability` before creating a session. Availability depends on more than the operating-system version: eligibility, configuration, region, and downloaded assets can matter. A valid SDK symbol at compile time does not establish runtime readiness.

The current framework also documents [Private Cloud Compute integration](https://developer.apple.com/documentation/foundationmodels/adding-server-side-intelligence-with-private-cloud-compute). Therefore, “uses Foundation Models” is not a sufficient statement that every request runs locally. Choose the intended model explicitly and document the corresponding data path and availability requirements. The example in this chapter selects `SystemLanguageModel.default` and does not invoke a cloud model.

For a custom model, Core ML and MLX-related paths offer different integration choices. Core ML can schedule supported work across available compute units; MLX uses its own execution model on supported Apple hardware. Do not equate MLX with automatic Neural Engine execution. Compare the actual converted model and device behavior, not framework names alone.

## Understand the resource envelope

A phone shares memory among the operating system, interface, camera buffers, application data, and model runtime. The model's weight file is only one component. Activations, KV cache, temporary workspaces, tokenizer state, and duplicated buffers can raise peak memory. Loading may briefly require both a compressed artifact and a transformed in-memory representation.

At four bits per parameter, one billion weights have a theoretical payload of 0.5 billion bytes, about 0.466 GiB. Three billion have 1.5 billion bytes before quantization metadata and other tensors. This corrects a common mistake: multiplying a parameter count by a vague “model size” rule without stating bit width or units. A payload estimate is not a safe application memory budget.

For a language model, context and generated output add state. A model that fits with a short prompt may fail with a long document or several concurrent sessions. For vision, high-resolution frames and intermediate tensors may dominate. For audio, buffering an entire recording differs from streaming bounded windows. Follow the actual data lifetime through the application.

### TOPS does not predict your feature's latency

TOPS describes trillions of operations per second under specified arithmetic and counting conventions. It is not directly comparable with every GPU FLOPs figure, nor does it establish end-to-end latency. Precision, sparsity assumptions, memory bandwidth, supported operators, graph partitioning, and transfer overhead all matter.

An accelerator may execute only part of the graph. Unsupported operations can fall back to CPU, with conversions or transfers between partitions. A theoretically faster backend can lose on a small model because setup and transfer overhead dominate. Inspect backend assignment and benchmark the complete request, including preprocessing and postprocessing.

Power and energy are also different. Power is measured in watts; energy in watt-hours or joules. A battery capacity is an energy quantity, while sustained inference draws power over time. A claim that every phone has a “3–5 Wh battery” or that every NPU uses a fixed fraction of GPU power is not a reliable sizing rule. Measure the supported device range and the actual workload.

Thermal behavior makes sustained tests necessary. A short run on a cool device can differ from repeated inference while charging, navigating, recording video, or using a bright display. Include the conditions users will encounter and record device temperature or thermal state where the platform supports it. A single peak tokens-per-second figure hides these effects.

## Compression must preserve the task

Quantization reduces representation precision; pruning removes or structures parts of a model; distillation trains a smaller model using a teacher-derived signal. They affect different components and do not have fixed quality-loss percentages. A smaller artifact is useful only if the runtime can execute it efficiently and the feature remains acceptable.

Quantization-aware training and post-training quantization have different workflows. Calibration data should represent the inputs that influence ranges or scaling. Rare but important labels, unfamiliar languages, or numerical outputs can degrade even when an aggregate metric changes little. Evaluate the final exported artifact, not only the original training checkpoint.

Pruning does not automatically reduce latency. An unstructured sparse tensor may need kernels and hardware that exploit its sparsity; otherwise the runtime can still perform dense work. Structured changes may require retraining and architecture support. Distillation can improve a compact model for a narrow task while losing capabilities that were never represented in the teacher data.

For generative models, compare a smaller higher-precision model with a larger more aggressively quantized one under the same memory and latency budget. There is no universal winner. Check context handling, tool arguments, and language coverage as well as response fluency. [Fine-Tuning & Post-Training](../05-production/ai-fine-tuning-guide.md) and [LLM Inference Optimization](../05-production/llm-inference-optimization.md) explain how adaptation and serving transformations interact.

## Treat availability as a state machine

A feature can be unsupported, waiting for assets, ready, loading, generating, cancelled, completed, or failed. These are not all the same as a Boolean `modelLoaded`. The interface should explain the current state and offer an appropriate next action without claiming that incomplete text is a finished result.

```mermaid
stateDiagram-v2
    [*] --> Unavailable
    Unavailable --> Ready: capability and assets available
    Ready --> Generating: start
    Generating --> Completed: validated final result
    Generating --> Ready: cancel
    Generating --> Failed: runtime error
    Generating --> Unavailable: capability lost
    Failed --> Ready: recoverable condition resolved
    Completed --> Generating: new request
    Ready --> Unavailable: capability lost
```

This is an application model, not a claim that every SDK emits these exact enum values. Map provider and runtime states into your own domain states. Keep error categories useful: unsupported device, missing assets, insufficient resources, invalid input, cancellation, and backend failure call for different responses.

Preloading can improve responsiveness but competes with startup time, memory, battery, and other features. Do not launch an unowned background coroutine from application startup and assume it will finish safely. Assign a lifecycle owner, choose when prewarming is justified, and release resources when the owning feature no longer needs them. On Android, use structured concurrency and appropriate lifecycle scopes; on Apple platforms, keep task ownership and actor isolation explicit.

### Cancellation and stale results are different problems

Cancelling a task requests that work stop. A native runtime may not stop immediately, and a callback may already be queued. The UI therefore needs a second defense: accept a result only if it belongs to the currently active request. A generation identifier or ticket prevents an obsolete response from replacing a newer one.

The [Swift generation gate](../examples/mobile_generation_gate.swift) is an actor that owns the active ticket, phase, and displayed text. Starting a new request invalidates the old ticket. Cancellation clears it. Completion ends acceptance of further updates. Losing availability also invalidates current work. These rules hold even when a delayed callback arrives afterward.

Run the deterministic checks with Swift 6:

```sh
swiftc -swift-version 6 -parse-as-library \
  400-ai-ml/examples/mobile_generation_gate.swift \
  -o /tmp/tech-mobile-generation-gate
/tmp/tech-mobile-generation-gate
```

The checks deliberately deliver old output, old completion, and old failure after a new request begins. They also test updates after cancellation and completion, loss of availability, and failure of the current request. This is a lifecycle simulation using a real Swift actor, not a test of a mobile model runtime.

The gate's input is a **cumulative snapshot**. Receiving `Hello` and then `Hello world` replaces the displayed text with `Hello world`. Appending both would produce `HelloHello world`. Some streaming APIs emit snapshots; others emit deltas. Normalize the SDK's contract at the adapter boundary before sending updates to shared UI code.

The gate does not itself cancel native computation, free a model, or enforce a deadline. The task owner must call the runtime's cancellation or close operation and observe its completion where supported. The gate establishes which results may affect the UI while those operational steps occur. Separating these responsibilities prevents a false claim that hiding a result stopped its resource use.

## A small native API adapter with an explicit verification boundary

The [Foundation Models adapter](../examples/foundation_models_adapter.swift) checks nonempty input, verifies system-model availability, creates a fresh session, requests a bounded summary, and checks cancellation before returning it. The essential call is:

```swift
let response = try await session.respond(
    to: source,
    options: GenerationOptions(maximumResponseTokens: 128)
)
return response.content
```

The complete file defines the session and error handling. Creating a fresh session for a single-turn task avoids unintentionally carrying another document's conversation state into the request. A multiturn feature may intentionally reuse a session, but its ownership, context growth, and reset behavior must be designed.

The adapter was type-checked with Apple Swift 6.4 and the installed macOS 27 and iOS 27 SDKs on 2026-10-27 (including an arm64 iOS 26 deployment target). Compilation checks API shape and types; it does not establish device eligibility, downloaded model readiness, output quality, or successful inference on a phone. No system-model generation was invoked for this check. The separate actor exercise ran locally without model or network calls.

For an application, connect this adapter to the ticket gate and a UI-owned task. Map unavailable and cancellation outcomes to appropriate UI states. If using guided structured generation, validate domain constraints after decoding: a generated date can have the right type while being unsupported by the source. [Structured Outputs and Tool Use](../03-advanced/structured-outputs-tools.md) explains that boundary.

An Android adapter should expose the same product-level concepts—availability, start, streamed update, completion, failure, and cancellation—while using the selected Android API's actual lifecycle. Avoid inventing a universal `FloatArray → FloatArray` interface for every model. Images, token sequences, attention state, structured outputs, and streaming sessions require different contracts.

## Cross-platform code should share policy, not pretend runtimes are identical

Flutter, React Native, and Kotlin Multiplatform can share significant application logic, but native model execution still depends on platform libraries, memory ownership, and lifecycle. A wrapper must correctly handle tensor layout, buffer lifetime, cancellation, errors, and threading. “Has a plugin” is not enough evidence that the required model and backend are supported.

Share the task specification, output schema, evaluation cases, artifact metadata, routing policy, and UI state machine where practical. Keep native adapters responsible for model loading, capability checks, backend selection, and platform-specific errors. This makes a fallback or a missing feature explicit instead of forcing both platforms through an interface that hides important differences.

Test the adapter contract independently on each platform. A model may use different kernels or conversions and produce different numerical results. Exact bitwise equality may be inappropriate, but task-level equivalence and acceptable tolerances should be defined. For generative output, compare required content and failure behavior rather than expecting identical wording.

The same principle applies to a cloud adapter. Sharing a result type does not make cloud and local privacy, latency, availability, or cost equivalent. A routing policy should expose those differences to the product and respect the user's selected data boundary.

## Deliver model updates as versioned releases

An app-managed model update is a software release. The compatible bundle may include weights, tokenizer, labels, normalization, chat template, runtime requirements, and postprocessing. Updating only one file can break the contract even when the new weights load successfully.

Download into a staging location, verify the artifact against a trusted manifest, check compatibility, and run a small functional validation before activation. Activate through an atomic reference or transaction supported by the platform's storage model. Keep the previous usable version until the new one has passed the intended release checks and rollback remains possible.

A checksum proves that bytes match a recorded digest; the manifest itself needs a trusted origin or signature. An attacker who can replace both file and untrusted checksum can preserve that superficial check. Also distinguish resumable downloads from complete artifacts: a partial file should never be treated as a ready model merely because it has the expected name.

Account for storage during update. Staging a new model beside the active model temporarily requires both copies, plus conversion or compilation artifacts if applicable. Handle low-storage conditions, process death, interrupted downloads, and cleanup of abandoned staging files. Do not delete the only working version before the replacement is verified.

For a system-provided model, the app may not control weight rollout. Maintain an evaluation suite across supported operating-system and model updates, record observable version information when available, and avoid depending on undocumented wording. [Delivering AI Services](../05-production/ai-devops-deployment.md) connects release evidence to artifact identity; the same reasoning applies on a client even when the platform owns part of the bundle.

## Cache according to what is actually reusable

Loaded-model caches avoid repeated loading. KV caches retain model state for compatible prefixes or sessions. Response caches reuse outputs. These are different mechanisms with different validity conditions. A loaded model is not a persistent conversation, and a similar prompt is not necessarily entitled to the same answer.

A response cache may need model and artifact identity, prompt, source-data version, locale, user or tenant scope, and preprocessing configuration. A document summary becomes stale when the document changes. A personalized answer must not be reused for another account simply because its embedding is nearby. [AI Cost Engineering](../05-production/ai-cost-optimization.md) discusses semantic caching and its evaluation risks.

Keep cache memory within the application budget. An aggressive prewarm or multiple retained sessions can cause memory pressure that harms the interface or triggers process termination. Measure the complete application with realistic concurrent features, not an isolated inference benchmark whose only resident data is the model.

## Privacy techniques solve different problems

Local inference can reduce transmission of raw inputs to a remote inference service. It does not prevent sensitive data from appearing in application logs, crash reports, screenshots, backups, or tool requests. Trace the whole data path, including telemetry and any hybrid route. Keep observability useful without storing every user document or audio segment.

Federated learning trains across distributed data holders by aggregating updates; it is different from simply running inference locally. [McMahan et al.](https://arxiv.org/abs/1602.05629) describe a foundational approach. Model updates can still reveal information, so keeping raw training examples on a device is not a complete privacy guarantee.

Secure aggregation, as studied by [Bonawitz et al.](https://arxiv.org/abs/1611.04482), protects individual updates within an aggregation protocol under its assumptions. Differential privacy bounds how much a mechanism's output can depend on an individual's data under a specified definition and privacy budget. These are distinct guarantees; neither should be reduced to a checkbox labeled “private.” A mobile inference feature does not need federated training merely to qualify as on-device AI.

User permission and task authority remain application concerns. A model that can read a local note should not automatically gain permission to upload it, send a message, or modify a file. Tool actions need explicit authorization and current-state checks even when all model computation is local. [Securing AI Applications](../05-production/ai-security-safety.md) provides the corresponding backend-independent principles.

## Evaluate on the devices and conditions you support

Build a device matrix that reflects actual users: operating-system versions, memory classes, accelerator support, storage availability, language settings, and model readiness. Include at least one resource-constrained supported device, not only the newest flagship. Document unsupported combinations and give the UI a meaningful unavailable state.

Measure cold asset acquisition, cold load, warm inference, first useful output, full completion, peak memory, sustained latency, and energy impact. Record preprocessing and postprocessing time. For camera and audio pipelines, measure dropped frames or buffered delay. Run sustained workloads long enough to expose thermal effects and repeat under representative foreground and background conditions.

Quality evaluation should use the final exported model and application preprocessing. Include task correctness, unsupported claims, critical fields, and user-visible failure behavior. A benchmark model score does not cover a broken tokenizer conversion or an image rotated incorrectly by the app. [Evaluating Agents](../04-agents/agent-evaluation-testing.md) and [Multimodal AI](../03-advanced/multimodal-ai-guide.md) explain how to separate these error sources.

Test lifecycle cases deliberately: a second request superseding the first, cancellation during load, loss of availability, app backgrounding, process recreation, low storage during download, and update rollback. Preserve enough state to explain what happened without resuming a cancelled user action automatically. A durable action and a disposable generated draft require different recovery policies.

### Route to the cloud only under an explicit policy

A classifier's calibrated confidence may support routing, but a language model saying “I am 80% confident” is not automatically calibrated evidence. Validate the routing signal against held-out cases and consider out-of-distribution behavior. A fixed threshold copied from another task has no general meaning.

A hybrid policy can use a local result when it passes a defined check and offer remote processing when the user permits it and the task needs it. Compare the routed policy with always-local and always-remote baselines on quality, latency, cost, and data exposure. The first local attempt may be wasted work, and cloud escalation may still fail. Measure the whole policy rather than celebrating routing as an optimization by itself.

If the user's requirement is offline operation, the fallback should remain within that boundary: defer, offer a smaller local capability, request missing input, or report unavailability. Network failure and model unavailability should not quietly change the privacy contract.

## Check your understanding

<details>
<summary>Why is a cancellation flag insufficient to prevent an old answer from appearing?</summary>

Native work or a queued callback may complete after cancellation. The UI must also reject updates whose request ticket is no longer active. Cancelling computation and controlling result acceptance are separate responsibilities.

</details>

<details>
<summary>Why does a model's four-bit file size underestimate application memory?</summary>

It omits metadata, unquantized tensors, activations, KV state, workspaces, conversion buffers, and the rest of the app. Peak loading and concurrent features can require more than steady-state inference.

</details>

<details>
<summary>Does selecting all Core ML compute units guarantee Neural Engine execution?</summary>

No. It permits the framework to choose among supported units. Operator support, graph partitioning, shapes, and runtime behavior determine actual placement. Inspect and measure the resulting execution.

</details>

<details>
<summary>What does the Foundation Models compilation check establish?</summary>

The adapter matches the installed SDK's types and API surface. It does not establish model readiness, phone performance, successful generation, or factual quality. Those require separate runtime and task evaluation.

</details>

<details>
<summary>Why must an over-the-air model release include tokenizer and preprocessing identity?</summary>

The model consumes representations produced by those components. Changing them can alter meaning or break execution even when the weights are unchanged. Evaluation and rollback need the complete compatible bundle.

</details>

Continue through [Android](../../200-platforms/android/01-fundamentals/android-overview.md) for platform foundations, [Delivering AI Services](../05-production/ai-devops-deployment.md) for release evidence, and [LLM Inference Optimization](../05-production/llm-inference-optimization.md) for resource accounting. [AI Engineering](../ai-engineering-moc.md) places mobile execution within the broader route from model behavior to dependable products.
