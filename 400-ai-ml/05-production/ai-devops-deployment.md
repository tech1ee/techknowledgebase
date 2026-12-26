---
title: "Delivering AI Services: Release Bundles, Kubernetes DRA (GA), Eval-Gated CI/CD, and Rollback"
created: 2025-01-15
modified: 2026-12-26
sources_checked: 2026-12-26
type: guide
status: published
lang: en
tags:
  - topic/ai-ml
  - topic/devops
  - type/guide
  - level/advanced
prerequisites:
  - "../../300-systems/devops/devops-overview.md"
  - "../../300-systems/devops/ci-cd-pipelines.md"
  - "../01-foundations/llm-fundamentals.md"
related:
  - "../../300-systems/devops/kubernetes-basics.md"
  - "../05-production/llm-inference-optimization.md"
  - "../05-production/ai-cost-optimization.md"
  - "../05-production/ai-observability-monitoring.md"
  - "../07-tutorials/tutorial-rag-chatbot.md"
  - "../04-agents/agent-production-deployment.md"
primary_sources:
  - title: "SLSA — Provenance Specification v1.2"
    url: https://slsa.dev/spec/v1.2/provenance
    accessed: 2026-12-26
  - title: "Kubernetes — Dynamic Resource Allocation (DRA) & Deployments"
    url: https://kubernetes.io/docs/concepts/scheduling-eviction/dynamic-resource-allocation/
    accessed: 2026-12-26
  - title: "Docker — Building Best Practices"
    url: https://docs.docker.com/build/building/best-practices/
    accessed: 2026-12-26
  - title: "Google SRE Workbook — Canarying Releases"
    url: https://sre.google/workbook/canarying-releases/
    accessed: 2026-12-26
  - title: "GitHub — Security Hardening for GitHub Actions"
    url: https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions
    accessed: 2026-12-26
---

# Delivering AI Services: Release Bundles, Kubernetes DRA (GA), Eval-Gated CI/CD, and Rollback

In traditional software delivery, deploying an immutable container digest tells you what is running in production. In AI engineering, **an identical container image can behave completely differently** if a mutable prompt file, tool schema, model alias, retrieval index, or policy config changed underneath it. Reliable AI delivery therefore promotes a **single immutable release bundle** binding code, prompts, schemas, model versions, corpus generation, and the exact evaluation report run against that bundle.

Read [DevOps Overview](../../300-systems/devops/devops-overview.md) and [CI/CD Pipelines](../../300-systems/devops/ci-cd-pipelines.md) for foundational delivery patterns; read [Deploying Agents](../04-agents/agent-production-deployment.md) for durable in-flight jobs and external side-effect recovery.

![Defense-in-Depth Production AI Architecture: Security, Kubernetes DRA & OTel GenAI](../figures/production-ai-defense-and-otel.svg)

---

## 1. Define Every Release as an Immutable Artifact Bundle

Pin every behavior-changing input by digest or exact version—never floating tags like `latest` or unpinned model aliases when reproducibility matters:
- Application container image digest (`sha256:...`) and locked dependencies
- Prompt templates, tool JSON schemas, and policy configs
- Exact model identifier (or self-hosted weight + tokenizer revision)
- Compatible retrieval index / corpus generation ID
- Evaluation dataset revision + signed/verified evaluation report bound to the manifest fingerprint

Remember the distinction between a raw file hash and **[SLSA provenance](https://slsa.dev/spec/v1.2/provenance)**: a hash confirms bytes match a manifest, while cryptographic build provenance proves *who* built the artifact from *which* source commit inside a hardened CI runner ([GitHub Actions Security Hardening](https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions)).

### Run the Offline Release-Bundle Gate Lab

Execute [`400-ai-ml/examples/release_bundle_lab.py`](../examples/release_bundle_lab.py) and its unit tests from the vault root to see how mutating a single prompt file or model ID invalidates the evaluation fingerprint automatically:

```sh
python3 400-ai-ml/examples/release_bundle_lab.py
python3 -m unittest discover -s 400-ai-ml/examples -p 'test_release_bundle_lab.py' -v
```

---

## 2. Hosted APIs vs Self-Hosted GPU Pools & Kubernetes DRA (GA)

You do **not** need a GPU cluster merely because your backend calls OpenAI, Anthropic, or Gemini APIs—hosted-API services run on ordinary CPU pods constrained by rate limits, token quotas, and tool latency.

When you *do* self-host open-weight models (vLLM, SGLang, TensorRT-LLM) on Kubernetes ([Kubernetes Basics](../../300-systems/devops/kubernetes-basics.md)), **Kubernetes Dynamic Resource Allocation (DRA)**—now **General Availability (GA)**—extends beyond the legacy integer Device Plugin (`nvidia.com/gpu: 2`) model ([Kubernetes DRA docs](https://kubernetes.io/docs/concepts/scheduling-eviction/dynamic-resource-allocation/)):
- **`ResourceClaim` & `ResourceClaimTemplate`:** Decouple accelerator selection from rigid integer limits, enabling fractional GPU partitioning (MIG/slicing), multi-instance sharing, and **topology-aware placement** (e.g., guaranteeing NVLink/RDMA fabric locality across multi-GPU serving pods).
- **Autoscaling on real AI signals:** Scale inference pods on **queue age, active sequence depth, or KV-cache pressure** via custom metrics—never CPU utilization alone (GPU pods sit at 15% CPU while saturating HBM!). Account for cold-start stages separately (node provisioning → image pull → weight download → CUDA graph warmup).

---

## 3. Health Probes, Eval-Gated CI/CD, Canaries, and Honest Rollback

1. **Startup vs Readiness vs Liveness Probes:** Use a `startupProbe` for slow model weight loading; have `readinessProbe` confirm the intended model revision is loaded and serving (without burning expensive paid tokens every 5 seconds!); **never** tie `livenessProbe` to an external model provider's uptime or a provider outage will trigger endless pod crash-loops.
2. **Layered CI/CD Promotion:**
   - **PR gate (fast, zero API cost):** Deterministic unit/contract tests (`auth`, `budgets`, `parsers`, schema validation).
   - **Pre-merge / Release gate:** Regression suite + OWASP adversarial tests + held-out task evaluation bound to the manifest fingerprint ([Agent Evaluation & Testing](../04-agents/agent-evaluation-testing.md)).
   - **Canary rollout ([Google SRE Canarying](https://sre.google/workbook/canarying-releases/)):** Route a representative traffic slice to the candidate bundle while monitoring p95 TTFT, error rate, spend per task, and delayed quality metrics. In **shadow mode**, mock or block all external writes so a shadow agent never sends duplicate emails or refunds!
3. **What Rollback Actually Undoes:** Rolling back a Kubernetes Deployment restores the previous executable bundle (note `progressDeadlineSeconds` only *reports* a stalled rollout; it does not auto-rollback). Rollback **cannot** unsend emails, reverse committed payments, or revert incompatible database/index migrations—pair rollouts with backward-compatible schema migrations and external operation reconciliation.

---

## Where This Breaks

- **Mutable prompts loaded outside the bundle:** Editing a prompt directly in a cloud console bypasses CI/CD evaluation and makes incident attribution impossible.
- **Weight delivery surprises:** Baking 70B weights into a Docker image creates slow multi-gigabyte pulls, whereas downloading from a remote hub at container startup adds an external outage dependency during autoscaling—use versioned local/NVMe-cached model volumes verified by digest.
- **Readiness ≠ correctness:** A healthy container with `200 OK` on `/ready` can still run a stale embedding index or wrong chat template unless verified in integration smoke checks.

---

## Check Your Understanding

<details>
<summary>1. Your production pod runs the exact same container image digest as staging, yet answer quality dropped overnight. What else could have changed?</summary>

An external model alias could have shifted, a mutable prompt/config store or retrieval corpus index could have updated, or upstream document permissions/content could have drifted. Pin all behavioral artifacts inside a versioned release bundle.

</details>

<details>
<summary>2. What limitation of legacy Kubernetes Device Plugins (`nvidia.com/gpu: 1`) does Kubernetes DRA (GA) solve?</summary>

Legacy Device Plugins expose GPUs only as opaque integer counts, lacking fractional slicing, flexible parameter sharing, and hardware topology constraints. Kubernetes DRA (`ResourceClaim`) lets the scheduler match fractional GPUs and NVLink/fabric topology dynamically.

</details>

<details>
<summary>3. Why should a shadow deployment of a customer-support agent never invoke live write tools?</summary>

Shadow traffic replays live user requests to compare candidate vs baseline behavior invisibly; allowing live writes would execute duplicate refunds, tickets, or emails for real customers.

</details>

---

## Sources and Further Reading

- **[Kubernetes DRA Documentation](https://kubernetes.io/docs/concepts/scheduling-eviction/dynamic-resource-allocation/) & [Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/):** Modern GPU scheduling and rollout semantics.
- **[SLSA Provenance v1.2](https://slsa.dev/spec/v1.2/provenance), [Docker Build Best Practices](https://docs.docker.com/build/building/best-practices/), & [Google SRE Canarying](https://sre.google/workbook/canarying-releases/):** Reproducible artifacts, provenance, and safe progressive delivery.
- **Next in this curriculum:** Connect release manifests to live request traces in [AI Observability & Monitoring](ai-observability-monitoring.md), and study 4 end-to-end production architectures in [AI System Design Blueprints](ai-system-design-blueprints.md).
