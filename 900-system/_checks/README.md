# Vault structure checks

`audit_vault.py` checks YAML frontmatter, required fields, wiki-link resolution, and the existence of local Markdown-link targets. It excludes examples inside fenced code blocks and supports aliases and relative wiki paths. It does not check heading anchors, external URLs, factual accuracy, or explanatory quality. Template links such as `(url)` and teaching placeholders can remain review candidates; the report is not a count of proven defects.

Use Python 3.10+ and the PyYAML version in `requirements.txt`. From the repository root:

```sh
python3 -m pip install -r 900-system/_checks/requirements.txt
python3 900-system/_checks/audit_vault.py
python3 -m unittest discover -s 900-system/_checks -p 'test_*.py' -v
python3 -m unittest discover -s 400-ai-ml/examples -p 'test_*.py' -v
python3 -m unittest discover -s 300-systems/databases/examples -p 'test_*.py' -v
```

To check selected chapters and return a nonzero exit status for structural issues:

```sh
python3 900-system/_checks/audit_vault.py --strict --files \
  400-ai-ml/01-foundations/ai-engineering-intro.md \
  400-ai-ml/01-foundations/llm-fundamentals.md
```

Paths in `--files` can be absolute or relative to the current directory. `--root` selects a different vault or test fixture. The utility does not modify chapters or access the network. Responses API tests use local fixtures only; the paid network example runs separately through `responses_client.py`.


The default example tests use only the standard library. The MCP integration lab is separate and pins `mcp==2.3.0`; see [[mcp-model-context-protocol]] for its in-process and stdio commands. The PostgreSQL isolation lab requires an explicit connection to a learning database and `psycopg[binary]==3.3.6`; see [[databases-transactions-acid]]. It creates and removes a uniquely named schema. Neither integration lab calls a model.

The local OpenTelemetry exercise is a separate integration check: `telemetry_lab.py` uses `opentelemetry-sdk==1.45.1` and exports only to memory. Its assertions verify trace relationships and error status without a collector or network call. The default AI suite also checks the outcome grader, decimal cost ledger, and SQLite job lifecycle. See [[agent-evaluation-testing]], [[ai-cost-optimization]], and [[agent-production-deployment]] for the teaching contracts.

The default AI suite also covers corpus publication, budget reservations, artifact/evaluation binding, and action authorization. `framework_contract_lab.py` is a separate integration exercise pinned to `pydantic-ai-slim==2.62.0`; it uses procedural TestModel responses with provider requests disabled. See [[agent-frameworks-comparison]] for setup and the distinction between SDK validation and factual correctness.

The standard-library suite now includes bounded candidate verification and inference accounting. `lora_mechanics_lab.py` is a separate CPU integration exercise pinned to `torch==2.14.1`, `peft==0.21.2`, and `transformers==5.21.0`; it downloads no model weights. `local_inference_smoke.py` separately requires an installed `llama-server`, downloads and hashes a 1.2 MB public fixture, starts its own authenticated loopback server, and stops only that child process. It checks the protected completion endpoint; model discovery may be public. See [[ai-fine-tuning-guide]] and [[local-llms-self-hosting]] for the verified scope and commands.

The standard-library suite also covers media coordinate/time/cache contracts and document evidence. `document_pdf_fixture.py` separately uses `reportlab==4.4.9` and `pypdf==6.10.0` to create and extract a two-page digital PDF. `mobile_generation_gate.swift` runs deterministic actor lifecycle checks with Swift 6, while `foundation_models_adapter.swift` is an API type-check exercise requiring an Apple SDK. These checks do not invoke a mobile model or establish OCR quality. See [[multimodal-ai-guide]], [[mobile-ai-ml-guide]], and [[tutorial-document-qa]].

The conversation and bounded-calculator tests also use the standard library. Separate tutorial integrations are `qdrant_hybrid_contract.py` (`qdrant-client==1.20.0`, local engine), `langgraph_approval_contract.py` (`langgraph==1.2.18`, `langgraph-checkpoint-sqlite==3.1.2`, temporary files and fresh child processes), and `conversational_rag_ui_check.py` (`streamlit==1.66.1`, AppTest). See [[tutorial-rag-chatbot]] and [[tutorial-ai-agent]] for commands and the distinction between model-free contract checks and model evaluation.

The stack-selection exercise adds standard-library checks for hard requirements and Pareto comparison. The networking fixtures are separate integrations, not part of the Python unit-test count:

```sh
node 300-systems/networking/examples/http2_multiplexing.cjs
cd 300-systems/networking/examples/http3-lab
go test -v ./...
```

The Node fixture uses cleartext HTTP/2 prior knowledge on loopback. The Go module pins quic-go 0.64.1 and requires Go 1.26; it uses an ephemeral trusted certificate and checks rejection by an untrusted client. Both demonstrate response independence and clean up their listeners. Neither simulates packet loss, early data, or connection migration. See [[network-http-evolution]] for the explanation and exact verification limits.

API contract checks use the standard library:

```sh
python3 -m unittest discover -s 300-systems/architecture/examples -p 'test_*.py'
```

The separate GraphQL exercise pins GraphQL 17.0.2 and DataLoader 2.2.3; the OpenAPI checker requires jsonschema 4.26.0 and validates document structure separately from component values. See [[api-design]] and [[api-rest-deep-dive]] for isolated setup commands, assumptions, and the absence of a deployed HTTP/authentication adapter. The local order fixture performs no external payment or model call.

The separate deep-dive labs add ten GraphQL execution scenarios and twelve gRPC/Protobuf scenarios. These do not change the standard-library test count:

```sh
NODE_PATH=/tmp/tech-graphql-learning/node_modules node 300-systems/architecture/examples/graphql_execution_lab.cjs
/tmp/tech-grpc-learning/bin/python 300-systems/architecture/examples/grpc_contract_lab.py
```

See [[api-graphql-deep-dive]] for the pinned Node dependency setup and [[api-grpc-deep-dive]] for the isolated Python environment and requirements. The GraphQL fixture is in-process. The gRPC fixture generates temporary stubs and a certificate, uses an owned TLS loopback server, rejects an unrelated trust root, and closes its resources. Its fixed credential and in-memory effect are teaching fixtures, not production identity or durable storage. The trust-rejection check can emit an expected TLS diagnostic.

The architecture standard-library suite now also covers `test_webhook_inbox_lab.py` (20 tests) and `test_event_log_lab.py` (14 tests). These verify local receipt/effect atomicity, signature and scope boundaries, revision handling, expected-version appends, command receipts, replay, and the outbox duplicate-publication gap. They do not start Kafka or RabbitMQ and perform no external business effects.

The separate `300-systems/architecture/examples/trpc-lab/` directory contains a portable package lock and `npm run check`, which compiles two expected type failures and performs seven real HTTP checks on an owned loopback server. Copy it into a disposable directory and run `npm ci --ignore-scripts` as documented in [[api-modern-patterns]]. See [[event-driven-architecture]] for the state/replay lab and the exact broker-verification boundary.

The distributed-systems foundation exercise adds `test_distributed_guarantees_lab.py` (23 tests) to the architecture suite. Run `python3 -m unittest discover -s 300-systems/architecture/examples -p 'test_*.py' -v` from the vault root; 75 architecture tests passed after this continuation. The bounded register-history search, quorum enumeration, merge laws, static rights, fencing, and Raft predicates are mathematical teaching models. They do not exercise a real cluster, prove full Raft/ABD, or implement durable ownership transfers. The three chapters contain eight executable Python fences that import the same model library from the examples directory.

The transaction continuation adds `test_saga_recovery_lab.py` (10 tests), bringing the architecture suite to 85. Two SQLite files hold the workflow journal and mock participant receipts/effects; a separate-process recovery test verifies persistence across Python processes. This model assumes one runner per saga. The separate `python3 300-systems/architecture/examples/prepared_transaction_lab.py` command requires local PostgreSQL executables and creates its own private cluster. Six real PostgreSQL 17.11 checks cover prepared-state persistence, MVCC visibility, retained locks, restart, commit, and rollback; the cluster is stopped and removed. It never connects to a default database and is not counted among the standard-library unit tests.
