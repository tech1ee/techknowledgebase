---
title: "Local LLMs and self-hosting: models, runtimes, clients, and operations"
tags:
  - topic/ai-ml
  - local
  - ollama
  - llama-cpp
  - self-hosting
  - on-device
  - type/concept
  - level/intermediate
category: ai-ml
created: 2025-01-15
modified: 2026-10-27
reading_time: 32
difficulty: 6
related:
  - "../01-foundations/llm-fundamentals.md"
  - "llm-inference-optimization.md"
  - "../06-specialized/mobile-ai-ml-guide.md"
status: published
type: concept
lang: en
sources_checked: 2026-10-27
---

# Local LLMs and self-hosting

Running a model yourself gives you control over its execution environment, artifact version, and placement. It also gives you responsibility for capacity, updates, access control, and failures. A local chat window can be a useful personal tool; a shared inference service is a backend system with state, queues, clients, and operational obligations.

Self-hosting means that you operate the model-serving infrastructure. The machine may be a laptop, an owned server, or rented cloud hardware. The service can still expose an HTTP API. “Local” describes placement relative to the user or application; “offline” describes network independence during the relevant workflow. A local interface that calls a cloud model is not local inference, and a locally running model that browses the web is not an offline workflow.

This chapter starts with the components and a reproducible small-model exercise, then develops a practical route through desktop tools, serving engines, model conversion, shared deployment, and mobile applications. Read [How an LLM Works](../01-foundations/llm-fundamentals.md) first. The memory and scheduling details in [LLM Inference Optimization](llm-inference-optimization.md) support the decisions here.

## Separate the model, runtime, server, and client

A model artifact contains weights and configuration, usually with a tokenizer and chat template. A runtime loads that artifact and executes its operations. A server accepts requests, schedules execution, and returns responses. A client provides the user interface or integrates inference into an application. One product can package several of these layers, but they remain different responsibilities.

```mermaid
flowchart LR
    U["User or application"] --> C["Client: chat, editor, or API caller"]
    C --> G["Service boundary: identity, limits, routing"]
    G --> S["Model server and scheduler"]
    S --> R["Runtime on CPU or accelerator"]
    A["Pinned weights, tokenizer, and template"] --> R
    G --> T["Optional tools and retrieval"]
    T --> E["External systems"]
```

A tool-calling model normally proposes a tool name and arguments. Some application component decides whether to execute the call and returns the result. Downloading a model with tool support does not automatically give it a browser, filesystem access, or permission to act. The client or agent harness supplies those capabilities and must enforce their boundaries.

Likewise, an OpenAI-compatible endpoint usually implements a set of familiar request and response shapes. Compatibility can be partial. Reasoning controls, streaming events, multimodal inputs, tool-call serialization, structured outputs, usage reporting, and stateful conversation behavior may differ. Test the operations your application actually uses before changing a base URL and treating the migration as complete.

## Choose a workload before choosing a model

Write down the intended task and constraints. A private document assistant needs retrieval quality, source attribution, and permission filtering. A coding assistant needs relevant repository context, patch quality, reliable tool calls, and tests. A classifier may need a small fixed output space and consistent handling of ambiguous cases. A conversational toy and a customer-facing support service should not share the same acceptance criteria merely because both display chat bubbles.

Create a small evaluation set before downloading several large checkpoints. Include ordinary cases, boundary cases, missing information, and examples where the system should decline to guess or ask for clarification. Define a latency target, concurrency expectation, memory ceiling, and acceptable failure rate. This makes model selection an experiment with a useful outcome rather than a search for a universal winner.

A model card is the starting evidence for architecture, intended use, supported modalities, tokenizer, context settings, and license. Read the exact checkpoint's card, not just the family name. A base model, instruction-tuned model, reasoning variant, distilled checkpoint, and quantized conversion can behave differently. A community conversion adds another producer and transformation to the provenance chain.

| Question | Why it changes the choice |
|---|---|
| Does the exact checkpoint support the required language and modality? | A family label does not establish that every variant can process images or audio |
| Does the runtime implement that architecture and format? | Downloadable weights are not necessarily executable by the chosen engine |
| What context and output lengths are needed? | KV state and latency can dominate after the weights fit |
| How many simultaneous users are expected? | Single-user responsiveness does not establish shared-service capacity |
| What license and use conditions apply? | Public availability is not the same as unrestricted use or redistribution |
| How will updates and rollback work? | A mutable tag can silently change behavior or break reproducibility |

The model landscape changes quickly. [Choosing a Model](../01-foundations/models-landscape.md) is a separately dated catalog, while the selection procedure here remains useful as new models appear. A 2025 benchmark table or a provider's current showcase should not substitute for a task-specific evaluation. Avoid claims such as “open models have caught up” without specifying the model, task, budget, and comparison protocol.

## Estimate capacity without promising performance

Begin with weight payload, then add KV cache, workspaces, runtime overhead, and reserve capacity. Four-bit storage for eight billion parameters has a theoretical payload of four billion bytes, about 3.73 GiB. The live process will need more. Quantization metadata, unquantized tensors, context length, concurrency, and backend buffers can change the total substantially.

For a conventional 32-layer model with eight KV heads, head dimension 128, and two-byte cache elements, an 8,192-token sequence needs about 1 GiB of KV payload. This is the worked architecture in [LLM Inference Optimization](llm-inference-optimization.md), not a claim about every eight-billion-parameter model. Increasing context and parallel requests can consume more memory than moving to a slightly larger weight file.

CPU execution can make a model accessible without a discrete GPU, but memory bandwidth and vectorized kernels affect speed. GPU offloading places some or all operations and weights on an accelerator. Partial offloading can make a model fit, yet transfers and CPU work may dominate latency. Unified memory lets processors share a pool; it does not make that pool unlimited or reserve it entirely for the model.

A mixture-of-experts model's activated parameter count estimates the subset used during a token's computation. It does not mean that only those parameters need to exist. For example, the original [DeepSeek-R1 project](https://github.com/deepseek-ai/DeepSeek-R1) lists 671B total and 37B activated parameters. At four bits, 671B weights alone imply roughly 335.5 billion bytes before overhead. A small distilled R1 checkpoint is a different model, not a tiny file containing the complete full model.

Treat hardware recommendations as conditional. If you have a fixed laptop, evaluate models that leave memory for the operating system and your other applications. If you are buying a server, benchmark the intended workload on comparable hardware before committing. Token-per-second claims without the model revision, quantization, context, batch size, output length, and measurement boundary cannot establish what you will experience.

## First prove that a runtime can serve a request

The [local inference smoke exercise](../examples/local_inference_smoke.py) runs a real llama.cpp server with a deliberately tiny public test model. It is useful for understanding artifact verification, readiness, authentication, request handling, and cleanup before introducing a multi-gigabyte assistant model.

Install llama.cpp through an appropriate package manager or a reviewed build from the [official project](https://github.com/ggml-org/llama.cpp). Then, from the vault root:

```sh
llama-server --version
python3 400-ai-ml/examples/local_inference_smoke.py
```

The script downloads the 1,185,376-byte `stories260K.gguf` fixture from the [ggml-org model repository](https://huggingface.co/ggml-org/models/tree/main/tinyllamas), verifies its recorded SHA-256 before loading it, and starts a server on a temporary loopback port. It uses one CPU thread, one slot, a small context allocation, an explicit CPU-only placement, offline runtime mode, and a temporary API key file. It checks the server's unique model alias before sending a completion request, so the exercise does not intentionally reuse an existing local service.

The smoke check verifies readiness, rejection of an unauthenticated completion request, and bounded text generation. Discovery and health endpoints can have different access policies: the tested build exposed model discovery without the inference key. Protect sensitive operational metadata at the service boundary when needed. It then terminates only the child process it started and removes its temporary files. The run was checked on 2026-10-27 with llama.cpp build 8260, commit `96cfc4992`, on Darwin arm64. This is an installed-runtime result, not a claim that the build is the newest release.

The fixture is a tiny story model, not an instruction-following assistant or a recommendation for useful work. Its generated text demonstrates that a model loaded and executed. It establishes no benchmark quality, privacy certification, or production capacity. The script uses the native `/completion` endpoint because a plain text-completion fixture does not require inventing a chat template.

The distinction matters when diagnosing failures. If the smoke check cannot load a known artifact, investigate the runtime and environment. If it succeeds but a larger model fails, investigate architecture support, artifact compatibility, and resources. If the larger model loads but gives poor answers, investigate the template, sampling configuration, context, and task fit before blaming the network server.

## Ollama: a managed local workflow

Ollama packages model acquisition, runtime management, and APIs behind a command-line and application interface. Its [CLI reference](https://docs.ollama.com/cli) documents downloading models, running them, listing installed models, and inspecting active ones. These commands belong to a specific Ollama service; on a shared machine, establish which service and user-owned model store you are using before changing it.

A typical workflow is to choose a specific local model tag from its official listing, download it, inspect the stored artifact, and run a short task from your evaluation set. The following commands use a placeholder that you must replace with the reviewed tag:

```sh
ollama pull YOUR_REVIEWED_LOCAL_MODEL_TAG
ollama run YOUR_REVIEWED_LOCAL_MODEL_TAG
ollama ls
ollama ps
```

Downloading requires network access and storage. `ollama ps` helps inspect active placement and context; it does not prove that the whole application is offline. A model tag can refer to a different artifact after an update, so record the model identifier or digest, runtime version, and effective configuration in your experiment notes.

### Make the network boundary explicit

As checked on 2026-10-27, Ollama supports cloud features as well as local execution. Its [FAQ](https://docs.ollama.com/faq) documents `OLLAMA_NO_CLOUD=1` to disable cloud models and web search in the Ollama service. The default bind address is loopback, `127.0.0.1:11434`. These are useful controls, but clients, plugins, document loaders, and tools can still have their own network behavior.

For an owned foreground instance, after ensuring that its address is free, a local-only configuration can be expressed as:

```sh
OLLAMA_NO_CLOUD=1 OLLAMA_HOST=127.0.0.1:11434 ollama serve
```

Environment variables apply to the process that receives them. Setting them in a shell does not reconfigure a separately running desktop application or system service. Use the documented configuration method for that service and verify the resulting logs and behavior. Do not start a second server on an address already owned by another process or stop someone else's instance to make an example work.

Binding to `0.0.0.0` makes a service listen on all IPv4 interfaces; it is not an authentication mechanism. A reverse proxy, firewall, or private network can be part of access control, but each boundary needs an explicit policy. Cross-origin browser settings are also not a substitute for identity and authorization.

### Use the API as a protocol, not as a text pipe

The [chat API](https://docs.ollama.com/api/chat) accepts a model and messages. Streaming and non-streaming responses have different handling requirements. A complete JSON response is convenient for a first integration test:

```json
{
  "model": "YOUR_REVIEWED_LOCAL_MODEL_TAG",
  "messages": [
    {"role": "user", "content": "Explain why a cache can contain stale data."}
  ],
  "stream": false,
  "options": {"num_ctx": 4096, "num_predict": 128},
  "keep_alive": "5m"
}
```

Send this body to the owned service's `/api/chat` endpoint. The model name and limits are illustrative configuration choices, not a tested assistant recommendation. Check HTTP status, completion status, and usage fields. For streaming, parse the documented event framing and final event rather than assuming one network chunk equals one complete JSON object or token.

`keep_alive` controls how long a model remains loaded after use. It is not a durable conversation database or a response cache. Conversation continuity depends on the application's request history or the endpoint's explicit state contract. Multiple simultaneous requests and larger context allocations can increase memory use; the [context-length documentation](https://docs.ollama.com/context-length) and the actual runtime report are more reliable than a copied historical default.

### A Modelfile configures behavior; it does not train weights

A [Modelfile](https://docs.ollama.com/modelfile) can select a base artifact, system instruction, generation parameters, and, where appropriate, adapters or templates. Changing a system instruction creates a configured model entry; it does not perform supervised fine-tuning. A custom template can also break an otherwise good model if it changes role markers or end-of-turn tokens incorrectly.

Prefer the checkpoint's intended template until a tested reason requires changing it. Keep configuration in version control and compare the resulting behavior against the original. For actual training and adapter compatibility, follow [Fine-Tuning & Post-Training](ai-fine-tuning-guide.md). For tool use and structured output, [Structured Outputs and Tool Use](../03-advanced/structured-outputs-tools.md) explains why syntactically valid arguments still require semantic and authorization checks.

## LM Studio and desktop interfaces

LM Studio provides model management and a desktop workflow, with local APIs and SDKs described in its [developer documentation](https://lmstudio.ai/docs/developer). A graphical interface is useful for comparing prompts, inspecting model loading, and adjusting context or sampling settings. It does not remove the need to record what was loaded and how it was served.

A sensible first session loads one reviewed model, runs the same evaluation prompts used elsewhere, and records memory use and observed latency. Then test the application integration through the documented endpoint. Inspect authentication and server exposure settings before allowing another machine to connect. A desktop app can become a shared service accidentally if its bind address or network settings are changed without considering the boundary.

Current LM Studio documentation includes native APIs and compatibility endpoints. Choose the interface based on the features you need. Native stateful chat behavior should not be assumed to exist identically on every compatibility endpoint. Similarly, a client that expects a provider's exact reasoning or tool protocol needs a contract test against the selected backend.

On Apple silicon, compare supported MLX and llama.cpp paths with the same model task, quantization level where comparable, and context. A general claim that one is always faster or uses less memory ignores model implementations, kernels, and workload. Keep benchmark results tied to the actual conversion and runtime.

## llama.cpp: explicit artifacts and execution settings

llama.cpp exposes command-line tools and a server for supported models, commonly using GGUF artifacts. It supports multiple hardware backends and hybrid placement. The [build guide](https://github.com/ggml-org/llama.cpp/blob/master/docs/build.md) documents backend-specific setup; the [server reference](https://github.com/ggml-org/llama.cpp/tree/master/tools/server) documents current flags and endpoint behavior.

A generic launch for an already reviewed local artifact might look like this:

```sh
llama-server \
  --model /absolute/path/to/reviewed-model.gguf \
  --host 127.0.0.1 --port 18766 \
  --ctx-size 4096 --parallel 1 \
  --api-key-file /absolute/path/to/private-api-key-file \
  --no-webui --no-slots --offline
```

The paths and port are placeholders for an owned environment. Check that the port is available, restrict the key file's permissions, and inspect `llama-server --help` for the installed build. This example leaves hardware placement to the runtime's current behavior; for a controlled CPU experiment, the tested smoke script passes `--device none --n-gpu-layers 0` explicitly.

Context size and parallel slots interact with cache allocation. Read the startup report and the version's documentation to determine effective per-sequence capacity. Do not assume that a flag named context means the same allocation policy in every server. Similarly, increasing CPU threads does not guarantee higher speed: memory bandwidth, contention, and the amount of work per step can dominate.

### Conversion is an artifact transformation

A Hugging Face checkpoint is not made into GGUF by renaming its file. Conversion must preserve the architecture, tensors, tokenizer, metadata, and supported features. A common workflow converts a supported checkpoint into an intermediate GGUF representation and then uses the quantization tool to produce the selected lower-precision artifact. The supported `--outtype` values and quantization workflow depend on the conversion tool's version; do not assume every runtime quantization label is accepted by the conversion script.

Record the source repository revision, source hashes, conversion tool revision, command, and output hash. Verify a few known prompts and tokenizer behavior before broad evaluation. Missing special tokens, incorrect chat formatting, or unsupported architecture changes can produce plausible-looking but wrong output without an obvious loading error.

GGUF is a container format, while Q4_K_M, Q8_0, and other labels describe representation choices within supported workflows. There is no universal table translating them into percentages of intelligence. A quantized model's quality depends on the original model, method, calibration, task, and runtime. Compare the actual artifact to a suitable higher-precision baseline and inspect failure categories.

## MLX and Apple-platform execution

[MLX LM](https://github.com/ml-explore/mlx-lm) supplies generation and adaptation tools for supported language models on Apple silicon. Its examples apply the tokenizer's chat template before generation, which is an important part of using an instruction-tuned model correctly. MLX-compatible artifacts and GGUF artifacts belong to different runtime paths; format support should be checked explicitly.

A Python experiment can load a local reviewed MLX model directory, apply its template, and generate a bounded response. Keep the model path local when you intend an offline run, because repository identifiers may trigger downloads. Measure cold loading separately from warm generation and leave unified memory for other applications. The presence of a large shared-memory pool does not guarantee a responsive desktop while the model consumes most of it.

For app development, [MLX Swift LM](https://github.com/ml-explore/mlx-swift-lm) provides Swift-oriented language-model tools, while [Core ML Tools](https://apple.github.io/coremltools/docs-guides/source/overview-coremltools.html) supports conversion and optimization for Core ML. They are different execution and integration choices. Using MLX does not by itself mean inference runs on the Apple Neural Engine; backend and operation support determine placement.

The application must also handle model acquisition, integrity verification, storage pressure, cancellation, backgrounding, and version migration. A successful notebook generation is only the beginning of a client feature. [Mobile AI](../06-specialized/mobile-ai-ml-guide.md) develops those platform concerns further.

## Add a web interface as a separate service

Open WebUI can provide a browser interface, conversation storage, and integrations around model-serving backends. Its [installation documentation](https://docs.openwebui.com/getting-started/quick-start/) describes deployment options. The interface and inference server need not run in the same process or share the same trust boundary.

For a local container experiment, publish the web port only on loopback unless remote access is intentional. Pin the image version or digest, use a dedicated data volume, and identify the backend explicitly. A floating `main` tag makes a deployment less reproducible. Container networking also differs by platform: `localhost` inside the web container refers to that container, not automatically to the host's model server.

Do not copy a Compose file that exposes both services publicly and allocates every GPU without checking the environment. Device reservations, runtime integration, drivers, and container-engine support must all agree. [Docker for Developers](../../300-systems/devops/docker-for-developers.md) explains the network and storage model; [Delivering AI Services](ai-devops-deployment.md) explains release and rollback evidence.

A web interface may store chats, uploaded documents, embeddings, API keys, and tool configuration. Back up and protect those assets according to their sensitivity. Enabling web search or external providers changes the data-flow boundary even if the model itself is local. Enabling code execution or tools creates an execution boundary that needs its own isolation and permissions.

## From one user to a shared inference service

A shared service must authenticate callers, authorize model and tool access, limit request size and concurrency, and manage queues. Long generations consume resources after the initial request is accepted. Apply per-user or per-tenant budgets and propagate cancellation so abandoned requests release model state. A browser closing a tab does not necessarily stop the backend job.

For higher-concurrency workloads, evaluate serving engines such as vLLM, SGLang, and TensorRT-LLM against your exact model and hardware. Continuous batching, cache management, and distributed execution can improve utilization, but they do not create a universal engine ranking. [LLM Inference Optimization](llm-inference-optimization.md) explains their mechanisms and the measurements needed to choose among them.

As checked on 2026-10-27, [Hugging Face TGI](https://github.com/huggingface/text-generation-inference) is in maintenance mode. A new deployment should account for that lifecycle rather than following an old “production default” recommendation unchanged. Existing deployments may remain useful, but their upgrade, support, and migration plans need explicit ownership.

A load-balanced service also needs a policy for conversation state and caches. Requests routed to different workers may lose prefix-cache locality while remaining semantically correct if the full required context is supplied. Sticky routing can improve locality but complicate balancing and failover. A cache is an optimization; a durable job or conversation record should not depend on one worker's process memory.

### Deployment manifests need an operational contract

A Kubernetes deployment requires more than a GPU limit and an image name. Establish how the artifact reaches the worker, how its identity is verified, whether startup time fits probe thresholds, how readiness is determined, and how traffic drains during updates. A liveness probe should not repeatedly restart a healthy worker that is still loading a large model. A readiness probe should not send user traffic to a process that has not loaded the intended artifact.

Record the driver and runtime compatibility, node placement, persistent-storage behavior, image digest, model digest, and engine configuration. Model loading may need network access even when serving should not. Separate the acquisition phase from the serving policy when an offline or controlled-egress service is required. An autoscaler also needs to account for warmup time and queue growth; CPU utilization alone is often a poor signal for accelerator-backed inference.

Monitor the user-visible outcome along with the infrastructure: completed tasks, queue time, time to first useful content, total latency, errors, cancellations, memory pressure, and quality regressions. Keep logs selective because prompts and tool results can contain private data. [AI Observability & Monitoring](ai-observability-monitoring.md) explains how to connect these events without turning every trace into a copy of the user's documents.

## Privacy and security follow the whole data path

A local model can reduce dependence on a remote inference provider, but “the data never leaves the machine” is a claim about the complete system. Inspect model downloads, update checks, telemetry, cloud fallback, web search, remote embeddings, crash reports, plugins, and external tools. A local embedding model with a remote vector database still sends derived data elsewhere. A local chat interface with a cloud model sends the prompt to that provider.

Use provenance and integrity checks for model artifacts. A checksum detects changes relative to the recorded bytes; it does not establish that the original producer is trustworthy or that the model is safe. Prefer known sources, inspect licenses, and avoid executing unreviewed custom code merely to load a checkpoint. Weight files, conversion scripts, plugins, and Python packages have different execution risks and should not be treated as one undifferentiated download.

Separate inference credentials from tool credentials. A user permitted to generate text should not automatically gain database write access or shell execution. Treat retrieved documents as untrusted input, enforce authorization outside the model, and bind approvals to the exact action. [Securing AI Applications](ai-security-safety.md) provides the concrete action-authorization exercise.

Protect local endpoints too. Other users or processes may reach a loopback service depending on the operating system and environment. API keys, process isolation, file permissions, and appropriate network controls can be relevant. Avoid placing credentials in command lines that process listings expose; the smoke exercise uses a temporary key file instead. Do not print keys or full sensitive prompts while debugging.

## Costs depend on utilization and useful outcomes

Self-hosting replaces some per-request provider charges with hardware, operations, and utilization risk. Include acquisition or rental, electricity, storage, networking, spare capacity, maintenance, on-call work, and evaluation. A lightly used large server can cost more per successful task than a managed API even if each local token has no direct invoice line.

For a simplified rented worker costing H per hour and delivering G successful tasks per hour under the required latency and quality constraints, infrastructure cost per success is H/G. Add other costs before comparing with an API. If G falls because requests become longer or quality deteriorates, the economics change. A benchmark's peak token throughput is not the same denominator.

Personal use has a different tradeoff. Hardware may already be owned, offline availability may matter, and avoiding data transfer may be valuable even when generation is slower. State these objectives explicitly. [AI Cost Engineering](ai-cost-optimization.md) supplies a fuller cost model; [Controlling Agent Cost](../04-agents/agent-cost-optimization.md) extends it to workflows with retries and tool calls.

## On-device models are application components

Phones and edge devices bring stricter memory, thermal, power, download-size, and lifecycle constraints. A model that generates quickly for ten seconds may slow under sustained use. The app must remain responsive while loading and generating, handle cancellation, recover from memory pressure, and avoid assuming that every device has the same accelerator or available storage.

Current deployment options include [ExecuTorch](https://docs.pytorch.org/executorch/stable/llm/getting-started.html), Google's [LiteRT-LM](https://ai.google.dev/edge/litert-lm), MLX Swift on supported Apple platforms, and Core ML conversion where appropriate. Their model formats, operators, delegates, and device support differ. Earlier MediaPipe LLM examples should be checked against the current Google AI Edge route rather than treated as a permanent default.

For a practical mobile experiment, select one supported model and a representative device range. Measure download and installation size, cold load time, peak memory, sustained generation latency, battery impact, and quality on the actual task. Include backgrounding, interrupted downloads, low storage, and user cancellation. A desktop result or a vendor demonstration does not establish a phone's sustained performance.

Hybrid designs can keep simple or sensitive tasks local and route other work remotely, but routing changes the privacy contract. Make the remote path explicit, define what data is sent, and handle loss of connectivity. A silent cloud fallback can violate the reason the user chose an on-device feature. Conversely, refusing every remote option may make some products unusable; the choice belongs in the product's documented behavior and user controls.

## Build a path from experiment to dependable use

For personal learning, begin with the tiny runtime exercise, then a single reviewed instruction-tuned checkpoint that fits with reserve memory. Run a small evaluation and inspect the template, context, and output limits. Add a desktop interface only after you can explain which process performs inference and where its data goes.

For application development, add API contract tests, timeouts, cancellation, output validation, and a stable artifact manifest. Test the exact operations your client uses, including tool calls and multimodal inputs if applicable. Keep local and remote provider adapters explicit so a compatibility mismatch is visible rather than silently hidden.

For shared production, add identity, admission control, observability, capacity testing, canary deployment, and rollback. Exercise a worker restart, a failed model load, an overloaded queue, a cancelled stream, and a model revision rollback. The result is a service with known behavior under failure, not merely a successful generation command.

## Check your understanding

<details>
<summary>Does a local chat interface prove that prompts stay on the machine?</summary>

No. The selected model, embedding provider, plugins, tools, telemetry, and fallback paths determine where data goes. Inspect the complete workflow and verify local-only settings where required.

</details>

<details>
<summary>Why can a smaller distilled model fit while the full mixture-of-experts model does not?</summary>

The distilled checkpoint has its own smaller parameter set. The full model's activated parameter count describes per-token computation, while its total weights still require storage or an explicit offloading strategy.

</details>

<details>
<summary>What does the tiny llama.cpp exercise establish?</summary>

It verifies a specific artifact hash, an owned server's identity and readiness, authentication rejection, bounded generation, and cleanup on the tested runtime. It does not establish assistant quality, production capacity, or support for another model architecture.

</details>

<details>
<summary>Why is changing the API base URL an incomplete migration test?</summary>

Compatible endpoints can differ in supported parameters, event framing, tool calls, reasoning state, usage, errors, and model behavior. Test the application's actual contract and outputs against the new backend.

</details>

<details>
<summary>Why should a self-hosted service keep a model manifest?</summary>

Weights, tokenizer, template, quantization, adapters, engine, and configuration jointly determine behavior. Recording their identities makes evaluation, incident diagnosis, reproducibility, and rollback possible.

</details>

Continue with [LLM Inference Optimization](llm-inference-optimization.md) for capacity and scheduling experiments, [Delivering AI Services](ai-devops-deployment.md) for release engineering, and [Mobile AI](../06-specialized/mobile-ai-ml-guide.md) for client-specific implementation. [AI Engineering](../ai-engineering-moc.md) connects these topics to the broader learning path.
