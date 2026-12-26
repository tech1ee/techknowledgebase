---
title: "Observability: From Telemetry to Explanations and Service Objectives"
created: 2025-11-24
modified: 2026-10-29
technical_review: 2026-10-29
lang: en
type: concept
status: published
tags:
  - topic/devops
  - devops/monitoring
  - devops/observability
  - tools/opentelemetry
  - type/concept
  - level/intermediate
related:
  - "../architecture/microservices-vs-monolith.md"
  - "kubernetes-basics.md"
  - "ci-cd-pipelines.md"
  - "../networking/03-infrastructure/network-cloud-modern.md"
prerequisites:
  - "docker-for-developers.md"
  - "ci-cd-pipelines.md"
---

# Observability: From Telemetry to Explanations and Service Objectives

A release finishes successfully, yet customers report slow checkout. CPU looks ordinary, the error log is quiet and the dashboard still shows green. Those observations can coexist: the dashboard may measure successful server responses while clients abandon requests, or a dependency queue may delay work before the instrumented operation begins. Useful observability begins by deciding which user outcome needs explanation and where evidence about it can be lost.

Observability combines instrumentation, telemetry delivery and an ability to investigate system behavior. Monitoring supplies recurring checks and alerts within that work. Neither belongs exclusively to monoliths or distributed systems, and neither guarantees that every future question can be answered without new instrumentation. The [OpenTelemetry primer](https://opentelemetry.io/docs/concepts/observability-primer/) provides an introduction; [Performance Optimization](../architecture/performance-optimization.md) and [Devops Incident Management](devops-incident-management.md) connect observations to controlled diagnosis and response.

## Choose signals for the question and population

OpenTelemetry's [signal model](https://opentelemetry.io/docs/concepts/signals/) covers more than a fixed slogan about three pillars. Logs, metrics and traces remain useful starting points, complemented by profiling and other evidence where supported. Their value depends on what they represent, which events are excluded and whether the delivery pipeline preserves them.

| Evidence | Useful question | Important boundary |
|---|---|---|
| Structured event/log | What did this component record about an operation? | Missing or dropped events are not proof that nothing happened |
| Metric | How did an aggregate population change over an interval? | Labels, aggregation and missing samples determine the population |
| Trace/span | How were instrumented units of work related? | Uninstrumented work, sampling and propagation gaps can hide part of the path |
| Profile | Where was sampled execution or allocation activity concentrated? | Sampling method and runtime affect the interpretation |

For a request-serving service, RED organizes rate, errors and duration. The original practitioner's [RED explanation](https://grafana.com/blog/2018/08/02/the-red-method-how-to-instrument-your-services/) is a useful vocabulary for dashboards. Brendan Gregg's [USE method](https://www.brendangregg.com/usemethod.html) asks about resource utilization, saturation and errors. A nearly full CPU and a growing queue describe different constraints; a low CPU percentage does not exclude a lock, connection pool or remote dependency bottleneck.

Begin with a concrete boundary such as eligible checkout attempts observed at the gateway. State what counts as success, how timeouts and cancellations are classified, and whether the attempt can disappear before measurement. A server-only latency histogram can omit time spent in a client queue or an unavailable network. A retry can create several server attempts for one user operation, so request-level success and operation-level success need separate denominators.

## Logs need structure, semantics, and restrained content

A structured log makes fields independently searchable. It does not make its contents true or make free text unsearchable. This synthetic event has a valid-shaped trace identifier and bounded operational attributes; it contains no payment credential or customer payload:

```json
{
  "event": "checkout.dependency_timeout",
  "severity": "ERROR",
  "service": "checkout",
  "release": "candidate-42",
  "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736",
  "dependency": "inventory",
  "timeout_ms": 500
}
```

Decide the meaning of each event before routing it into an alert. A valid card decline can be an expected business outcome, while an inability to contact the payment service can be a service failure. Both may matter, but collapsing them into one “ERROR” count produces a confusing availability indicator. Severity names and their effects also vary by logger; writing FATAL is not a portable instruction to terminate a process.

Include trustworthy service identity, release and relevant correlation when available. Event time, ingestion time and clock uncertainty should remain distinguishable. A trace ID can help find related records, but it is not an authorization credential or proof that every record belongs to a complete trustworthy request. Prefer bounded operation names to raw URLs, and review [sensitive-data handling](https://opentelemetry.io/docs/security/handling-sensitive-data/) before recording headers, exception messages, queries or AI prompts.

## Metrics describe types and aggregations, not universal truth

Prometheus [metric types](https://prometheus.io/docs/concepts/metric_types/) include counters, gauges, histograms and summaries. A counter represents cumulative events but can reset when its process restarts. Use an appropriate counter-aware rate function before aggregating across instances; a decrease is not necessarily negative business activity. Gauges represent current values that can rise or fall. A histogram records a distribution under its representation, while a summary can expose client-calculated quantiles with different aggregation properties.

Names and labels are part of the measurement contract. Following the [naming guidance](https://prometheus.io/docs/practices/naming/), choose consistent units and bounded label dimensions. A route template such as `/orders/{id}` usually makes a better metric label than a raw URL containing every order ID. Trace IDs, user IDs and arbitrary exception text can multiply time-series cardinality without bound. They belong in appropriately protected correlated evidence when needed, rather than every metric label.

For a rough cardinality bound, suppose a classic histogram has two methods, twenty route templates, five status classes and ten instances. Seven bucket series, including `+Inf`, plus `_sum` and `_count` yield up to `2 * 20 * 5 * 10 * 9 = 18,000` series if every label combination is populated. Adding an unbounded user-ID dimension changes the scale completely. Actual active combinations and representation details matter, but this calculation explains why label design belongs in capacity and cost review.

[Histogram guidance](https://prometheus.io/docs/practices/histograms/) now recommends native histograms where the instrumentation and end-to-end path support them. Classic histograms remain useful to understand and have broad compatibility. Their cumulative `le` buckets count observations at or below each boundary. To combine compatible classic histograms, preserve bucket boundaries and aggregate the bucket populations before computing a quantile. Averaging instance p99 values does not produce the population p99.

The native exercise supplies a classic histogram with 80 observations at or below 0.1 seconds and 100 at or below 0.5 seconds. The fraction meeting the 0.1-second threshold is exactly 0.8 for that fixture population. `histogram_quantile(0.9, ...)` interpolates to approximately 0.3 seconds; that is an estimate within a bucket, not evidence that an observed request took exactly 0.3 seconds. Choose threshold-aligned buckets when the service objective concerns a specific latency boundary.

## Trace structure helps investigate causality without proving it

A span describes instrumented work with timing, attributes and context. Related spans can cross processes when [context propagation](https://opentelemetry.io/docs/concepts/context-propagation/) is configured at the actual HTTP, RPC or messaging boundary. Parent/child relationships and span links express different relationships; a background job or batch is not always best represented as one long synchronous child request.

```mermaid
flowchart LR
    U[Eligible user operation] --> G[Gateway span]
    G --> A[Application span]
    A --> D[Database span]
    A --> Q[Published message with propagated context]
    Q -. parent context or explicit link .-> W[Worker span]
    G --> M[Bounded aggregate metrics]
    A --> L[Structured events with correlation]
```

Nested spans can overlap, so summing all their durations can double-count time. Parallel work and uninstrumented waits also affect the critical path. A long external-call span narrows the investigation but does not prove whether the cause was remote execution, a local connection wait, retries or network behavior. Inspect the instrumentation boundary and compare additional evidence before announcing a root cause.

The already reviewed [Ai Observability Monitoring](../../400-ai-ml/05-production/ai-observability-monitoring.md) includes a [real in-memory OpenTelemetry SDK lab](../../400-ai-ml/examples/telemetry_lab.py). It separates a completed generation from a bad answer and a dependency exception from a transport outcome. Reuse that exercise to learn providers, processors, span status and shutdown. It does not establish cross-service propagation or Collector behavior, and this chapter does not count its earlier checks again.

Incoming trace context and baggage may be attacker-controlled. Do not treat an externally supplied sampling flag or trace ID as trusted identity. Baggage can travel downstream and expose data, so avoid placing credentials or personal content in it. SDK initialization order also matters for automatic instrumentation: the [Node.js guide](https://opentelemetry.io/docs/languages/js/getting-started/nodejs/) describes loading instrumentation before instrumented modules, subject to runtime/module support.

## Telemetry delivery and sampling are operational systems

OpenTelemetry supplies APIs, SDKs, protocols and a Collector ecosystem; it is not itself a complete storage/query product. [Collector configuration](https://opentelemetry.io/docs/collector/configuration/) defines receivers, processors, exporters and enabled service pipelines. Declaring a component without using it in a pipeline does not activate that pipeline. Available components depend on the chosen Collector distribution and release.

For example, current documentation uses the `debug` exporter for inspectable output; the old `logging` exporter examples should not be copied as current configuration. A local plaintext OTLP receiver belongs on an intentionally private interface. A production receiver needs reviewed authentication, encryption, network reachability and resource controls appropriate to its deployment. An endpoint listening on every interface is not made safe by being called an observability service.

[Sampling](https://opentelemetry.io/docs/concepts/sampling/) trades representation and cost against retained evidence. Head decisions can drop a trace before its final outcome is known. Tail decisions can consider completed information available to the sampler, but need buffering, suitable routing and a policy for late or incomplete traces. A fixed ten-percent sample is not universally adequate, and a biased sample is not an unbiased population error-rate estimator.

Batching reduces per-export overhead; it does not guarantee durable delivery. Queues, retry limits, memory limits, backpressure and abrupt process loss can create telemetry gaps. Observe dropped/export-failed data and the telemetry system's own health. A missing graph can mean the application stopped, the collector failed or the query no longer matches; the evidence must distinguish those possibilities.

## Define an objective before counting its budget

The [SRE Workbook's SLO guidance](https://sre.google/workbook/implementing-slos/) defines indicators and objectives around user-relevant behavior. A request-based availability indicator can be good eligible events divided by all eligible events over a stated window. The SLO sets its target; an SLA is a separate agreement whose scope and consequences must be read from that agreement. An internal objective is not automatically a contractual promise.

For a 99.9% request-success target over 30 days, the allowed bad-event fraction is 0.001. With exactly 1,000,000 eligible requests, the budget allows 1,000 bad requests. It does not automatically allow 43.2 minutes of failure. That time calculation belongs to a time-based indicator or additional assumptions about uniform traffic and failure exposure. A short high-traffic incident can consume more request budget than a longer quiet interval.

```python
from decimal import Decimal
eligible = Decimal(1_000_000)
slo = Decimal("0.999")
bad_fraction = Decimal("0.02")
allowed_bad = eligible * (1 - slo)
burn_rate = bad_fraction / (1 - slo)
assert allowed_bad == 1000
assert burn_rate == 20
```

The burn rate compares the observed bad fraction with the allowed fraction. At a sustained burn of 20 under the relevant future population assumptions, the budget is consumed twenty times as fast as the target permits. Forecasts still depend on future traffic and the rolling-window history. No requests yields an undefined request fraction, rather than proof of success or failure.

## Test alerts as code and observe their delivery separately

The [Workbook alerting chapter](https://sre.google/workbook/alerting-on-slos/) explains multi-window burn-rate alerts. The [complete rule file](examples/observability-lab/slo.rules.yaml) uses counter-aware rates aggregated by service, then requires a bad fraction above `14.4 * 0.001` over both one hour and five minutes. At constant traffic, that burn over one hour corresponds to 2% of a 30-day budget. The shorter window helps detect whether the problem is still active; those numbers are a declared learning policy, not mandatory thresholds for every service.

```mermaid
flowchart LR
    E[Eligible event counters] --> R[Counter-aware rates by service]
    R --> B[Long and short budget windows]
    B --> P[Prometheus alert state]
    P --> N[Alertmanager routing and notification policy]
    T[Missing expected telemetry] --> X[Separate investigation signal]
```

Prometheus evaluates [alerting rules](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/). [Alertmanager](https://prometheus.io/docs/alerting/latest/overview/) handles alert grouping, deduplication, routing, inhibition and silencing under its configuration. A true rule expression does not prove that a human received a page. A `for` duration holds an alert pending while its condition persists; it is distinct from the query's lookback window and can delay detection of severe impact.

With a compatible verified promtool, run from the fixture directory:

```bash
promtool check rules slo.rules.yaml
promtool test rules slo.tests.yaml
```

The [test fixture](examples/observability-lab/slo.tests.yaml) passes **16 native assertions** on promtool3.15.1: sustained burn, healthy traffic, zero traffic, absent telemetry and its pending interval, a brief spike, recent recovery, unequal instance populations, service isolation, counter reset/rate behavior, histogram interpolation and missing/undefined arithmetic. All six rules validate. Synthetic input evaluation does not exercise scraping, a Prometheus server, notification delivery or a production objective; the [execution record](../../900-system/_audits/operational-route-checks-2026-10-29.json) preserves that scope.

## Choose tools by data and operational requirements

Prometheus-compatible metrics, Grafana visualization, Loki-style log storage and Tempo/Jaeger-style tracing are examples of components to evaluate, alongside managed services. OpenTelemetry can improve instrumentation portability, but backend query languages, retention, feature support and operating practices can still differ. Do not infer that one SDK makes every exporter or backend interchangeable.

Estimate events and bytes per interval, label cardinality, indexing/replication overhead, retained windows, query load, egress and people operating the system. Replacing an unsupported per-host price table with an explicit workload model gives a useful cost discussion. A retention deletion is also a policy decision about evidence, privacy and recovery, not just a storage optimization.

A useful capstone is to explain one slow operation, one unavailable dependency and one missing-telemetry condition without confusing them. Preserve the population definition, release identity, sampling policy and evidence gaps in the explanation. Then continue to [Devops Incident Management](devops-incident-management.md) to decide what action those observations justify.
