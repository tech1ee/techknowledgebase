---
title: "Network Observability"
created: 2025-01-15
modified: 2026-10-30
type: concept
status: published
tags:
  - topic/networking
  - observability
  - monitoring
  - prometheus
  - grafana
  - tracing
  - type/concept
  - level/intermediate
related:
  - "network-debugging-basics.md"
  - "network-tcpdump-wireshark.md"
  - "network-troubleshooting-advanced.md"
  - "network-performance-optimization.md"
  - "../03-infrastructure/network-kubernetes-deep-dive.md"
  - "../../devops/observability.md"
  - "../../../400-ai-ml/05-production/ai-observability-monitoring.md"
prerequisites:
  - "network-debugging-basics.md"
  - "../01-fundamentals/network-fundamentals-for-developers.md"
reading_time: 50
difficulty: 6
lang: en
---

# Network Observability

A user reports that checkout fails. The network interfaces are active, the exporter answers requests, and the monitoring dashboard is green. Those observations can all be true while the checkout operation is unavailable. Each describes a different boundary: a device, a telemetry endpoint, a query, or the operation the user actually needs to complete.

Network observability is the ability to investigate those boundaries using signals with enough context to explain behavior. It combines instrumentation, collection, retained evidence, and useful questions. The worked exercise in this chapter follows a real local target through blackbox exporter and Prometheus. It deliberately makes the target fail, recover, and remain healthy while the exporter becomes unavailable. A separate SDK exercise checks trace propagation, while a histogram figure shows information that aggregated metrics cannot reconstruct.

Read [Network Debugging Basics](network-debugging-basics.md) for the investigation method and [Network Tcpdump Wireshark](network-tcpdump-wireshark.md) for capture interpretation. [Observability](../../devops/observability.md) develops the broader operational route through signals and service objectives. Here the emphasis is on what network measurements establish, how collection can fail, and how to connect resource observations to a particular application operation.

## 1. Start with an operation and an observation point

Define the operation before choosing a dashboard. An HTTP health probe, a browser checkout, and a database transaction have different success criteria. A probe that receives 200 can establish that its selected endpoint returned an accepted status from that probe's location. It does not establish that a browser executed JavaScript, that a customer was authorized, or that an order committed.

Write down the observer, target, protocol, identity, time window, and result being counted. For a passive counter, also name the interface or namespace and direction. A node's transmitted bytes, a Pod's socket behavior, an ingress request, and a client-visible completed response are different populations. Summing observations from several links can count the same traffic several times.

```mermaid
flowchart LR
    U[User operation and result] --> A[Application request evidence]
    A --> T[Spans and structured events]
    U --> P[Probe from a chosen location]
    P --> R[Probe result]
    N[Interface or datapath observation] --> C[Resource counters and flows]
    T --> Q[Correlate by context and time]
    R --> Q
    C --> Q
    Q --> H[Test an explanation of the failed operation]
```

Metrics, logs, and traces are useful forms of evidence, but installing one product for each does not guarantee that the necessary boundary is instrumented. Profiles, flow records, configuration changes, and packet captures can answer other questions. Every signal also has collection and retention limits; a missing event can reflect missing instrumentation or lost telemetry rather than an operation that never happened.

Tom Wilkie's **RED** method organizes service observations around request rate, errors, and duration. Brendan Gregg's **USE** method asks about utilization, saturation, and errors for each resource. A request rate is not a packet rate, and resource utilization is not automatically application impact. Use the two methods together to connect a user symptom to a constrained resource. [RED method](https://grafana.com/blog/2018/08/02/the-red-method-how-to-instrument-your-services/), [USE method](https://www.brendangregg.com/usemethod.html), [Google SRE monitoring chapter](https://sre.google/sre-book/monitoring-distributed-systems/).

## 2. Give counters, rates, and ratios precise meanings

A counter accumulates events or quantities. Its current value alone does not describe the most recent interval, and a process restart can reset it. A gauge represents a value that can rise or fall, such as the number of checked-out connections. Label sets identify separate time series; they do not change an instrument's underlying meaning. [Prometheus data model](https://prometheus.io/docs/concepts/data_model/), [instrumentation guidance](https://prometheus.io/docs/practices/instrumentation/).

Use counter-aware functions before aggregating independently resetting series. If one process resets while another continues, summing their raw counters can create a synthetic reset that no individual process experienced. Prometheus documents `rate()` as a per-second estimate over a range, with counter-reset handling and boundary extrapolation. It is not an exact packet-by-packet reconstruction. The rule fixture tests a case where `sum(rate(counter[5m]))` differs from applying `rate()` to an already aggregated counter. A separate steady, non-resetting control agrees under those two expressions. [PromQL functions](https://prometheus.io/docs/prometheus/latest/querying/functions/).

A fleet error fraction also needs the correct denominator. The synthetic rule inputs increase these counters every virtual minute:

| Instance | Good increments | Bad increments | Its bad fraction |
|---|---:|---:|---:|
| Large | 990 | 10 | 1% |
| Small | 1 | 1 | 50% |

The combined population has 11 bad events among 1,002 events, about **1.10%**. Averaging the two instance percentages gives **25.5%**, which answers a different question. The executed recording rule is:

```promql
sum(rate(lesson_requests_total{outcome="bad"}[5m]))
/
sum(rate(lesson_requests_total[5m]))
```

Choose eligibility and error definitions deliberately. A rejected request, a timed-out body, and an application-declared failure can all matter even when a status-only counter appears successful. Retries can also increase attempt counts without increasing completed business operations. [Network Troubleshooting Advanced](network-troubleshooting-advanced.md) connects these populations to deadlines, queues, and ambiguous outcomes.

No traffic is another state. A zero numerator divided by a zero denominator produces NaN in the tested query; an absent series produces no result. Neither is a measured zero-percent error fraction. Blindly filling gaps with zero can erase the distinction between no eligible operations, missing instrumentation, and known success. The rule fixture checks these cases separately. [PromQL operators](https://prometheus.io/docs/prometheus/latest/querying/operators/).

## 3. Understand what a histogram preserves

A classic histogram retains cumulative counts at configured boundaries, plus a count and sum. A bucket labeled `le="0.5"` includes observations at or below half a second. Cumulative buckets overlap, so adding all bucket counts does not produce the number of requests. To combine compatible classic histograms, aggregate the bucket rates while retaining the `le` dimension, then estimate the quantile:

```promql
histogram_quantile(
  0.99,
  sum by (le) (rate(lesson_duration_seconds_bucket[5m]))
)
```

This exact expression is tested by the rule fixture. For a real multi-service query, retain the service grouping as well as `le`; otherwise the query merges those services into one population. Averaging separately computed instance p99 values does not recover the population p99. Compatible bucket boundaries and matching units are also essential. [Histogram guidance](https://prometheus.io/docs/practices/histograms/).

The tested aggregate bucket rates correspond to 50 observations at or below 0.1 seconds and 110 at or below 0.5 seconds per virtual interval. Classic linear interpolation estimates p99 at about **0.493 seconds**. That number is an estimate inside a bucket, not an observed request duration.

![Two synthetic populations with identical classic histogram fields but different actual tails](../../figures/netobs-histogram-ambiguity.png)

Both synthetic populations in the figure have the same 110 observations, the same total duration of 16.5625 seconds, and the same retained bucket counts. Their actual nearest-rank p99 values are 0.250 and 0.453125 seconds. The classic estimate is identical for both because their retained fields are identical. Even knowing the mean does not reconstruct the missing distribution. The [plot source](../examples/network-observability-lab/histogram_ambiguity.py) checks those equalities; the [SVG version](../../figures/netobs-histogram-ambiguity.svg) is available for export.

This is a reason to choose resolution around the decisions the measurement must support. A dashboard displaying many decimal places does not restore lost information. For an SLO threshold that is an explicit bucket boundary, a suitable bucket count can answer a threshold-population question more directly than an estimated p99. Different questions require different retained information.

### Current native-histogram guidance

Prometheus currently recommends native histograms where the instrumentation and pipeline support them. They represent histogram samples without the independent classic `_bucket` series layout, but their resolution, sample size, and backend support still matter. Do not assume that a lower series count implies lower cost for every workload. [Native-histogram specification](https://prometheus.io/docs/specs/native_histograms/).

The configuration details are version-sensitive. Native histograms became stable in Prometheus 3.8. From 3.9 onward, the old `--enable-feature=native-histograms` flag is a no-op; the documented scrape setting is `scrape_native_histograms`, and remote-write transmission has its own setting. The tested Prometheus 3.15.1 configuration explicitly enables native-histogram scraping. This exercise's live probes emit ordinary gauge samples, while its quantile fixtures use classic buckets; accepting that configuration does not constitute a native-histogram data test. [Scrape configuration](https://prometheus.io/docs/prometheus/latest/configuration/configuration/).

## 4. Separate a target probe from the scrape that transports it

A blackbox exporter runs a selected probe and exposes the result as metrics. Prometheus fetches those metrics. There are therefore two operations: the probe of the target and the scrape of the exporter endpoint that performs or reports the probe. An unsuccessful target probe can be described perfectly well by a successful scrape.

The exercise uses this complete module file:

```yaml
modules:
  owned_http_2xx:
    prober: http
    timeout: 1s
    http:
      preferred_ip_protocol: ip4
```

The Prometheus job sends the owned target URL through the exporter's `target` parameter and selects this module. Its relabeling preserves the target URL as `instance` while directing the actual scrape to the exporter. `up` therefore describes that scrape, whereas `probe_success` describes the selected target test. Read the module's status, redirect, protocol, and TLS behavior when interpreting a probe. [Blackbox configuration](https://raw.githubusercontent.com/prometheus/blackbox_exporter/v0.29.1/CONFIGURATION.md), [multi-target exporter pattern](https://raw.githubusercontent.com/prometheus/blackbox_exporter/v0.29.1/README.md).

The actual local execution produces these states:

| Controlled condition | Probe-job `up` | `probe_success` | Direct target observation |
|---|---:|---:|---|
| Target returns HTTP 503 | 1 | 0 | 503 |
| Target changes to HTTP 200 | 1 | 1 | 200 |
| Owned exporter is paused | 0 | Absent after failed scrape | Target still returns 200 |
| Exporter resumes | 1 | 1 | Target remains healthy |

Pausing the owned exporter preserves its listening port, so another local process cannot take that port during the outage exercise. The target and Prometheus continue running. This creates an unavailable monitoring path without making the target fail. The exercise verifies the child processes' own listeners before sending its local HTTP requests and cleans up only those owned processes.

```mermaid
flowchart TD
    S[Scrape the probe endpoint] --> U{Scrape succeeded?}
    U -->|No| M[up is 0: probe evidence unavailable]
    U -->|Yes| P{Probe succeeded?}
    P -->|No| F[up is 1 and probe_success is 0]
    P -->|Yes| H[up is 1 and probe_success is 1]
    M --> I[Check monitoring path and independent target evidence]
    F --> T[Inspect target result and probe location]
    H --> L[Success within this probe contract]
```

The exporter itself also has a separately scraped metrics endpoint. Its self-scrape can succeed while a target fails. Conversely, a green exporter process does not establish that every configured target succeeded. A missing `up` series has further possible explanations, such as discovery or configuration changes; determining that an expected target disappeared requires an expected-target inventory, not only a query for any series in the job.

A probe's location is part of its contract. A check from the monitoring host can use different DNS, routing, credentials, or address family from an end user. An HTTP status probe is also different from a browser transaction. Use multiple deliberate observation points when the affected population requires them; do not interpret one local probe as global availability.

## 5. Select passive network telemetry by its measurement boundary

Several technologies expose useful network evidence, with different retained information and failure modes:

| Signal | What it can observe | Context needed before drawing a conclusion |
|---|---|---|
| Interface counters through an OS collector or SNMP | Bytes, packets, errors, drops and interface state at a named point | Counter definitions, resets, interface identity, namespace and direction |
| IPFIX flow records | Exported flow-level fields under an observation domain and templates | Exporter configuration, aggregation and sampling, export delay or loss |
| sFlow | Sampled packet/flow information and counter samples | Sampling design, rate and estimator; samples are not a complete request log |
| gNMI telemetry | Structured device values through subscriptions | Paths/models, subscription mode, timestamps and change/sample policy |
| Hubble/datapath events | Supported observations from a configured Cilium datapath | Node/policy/protocol visibility, event retention and export health |
| Application spans and events | Instrumented work and its context | Instrumentation coverage, propagation, sampling and delivery |

### Counters and device telemetry

Linux's receive/transmit drop counters describe specific interface-stack accounting. They are not a direct measurement of every packet lost between an application and a remote peer. A local dropped-transmit ratio can be useful when its numerator and denominator are understood, but labeling it “Internet packet loss” changes the claim. The node-exporter collector maps platform observations into metrics; it does not remove their original scope. [Linux network statistics](https://docs.kernel.org/networking/statistics.html), [Linux netdev collector](https://raw.githubusercontent.com/prometheus/node_exporter/master/collector/netdev_linux.go).

For device counters, preserve interface identity and discontinuity context. A reused interface index or reset counter can look like a traffic change when labels lose that history. High-capacity counters and the IF-MIB's semantics matter on fast links. SNMP collection also has its own authorization and transport configuration. “SNMPv3” alone does not mean that authentication and privacy are enabled; select the intended security level and mutually supported algorithms. [IF-MIB](https://www.rfc-editor.org/rfc/rfc2863.html), [SNMPv3 USM](https://www.rfc-editor.org/rfc/rfc3414.html), [AES privacy](https://www.rfc-editor.org/rfc/rfc3826.html), [SHA-2 authentication](https://www.rfc-editor.org/rfc/rfc7860.html), [SNMP exporter](https://raw.githubusercontent.com/prometheus/snmp_exporter/main/README.md).

IPFIX records can compress a large packet population into flow summaries. Templates define fields, and exporters can have sampling, cache expiration, and export-loss behavior. The five-tuple is a useful grouping, not a guarantee that every record describes a complete application operation. Encrypted HTTP traffic does not reveal its business outcome merely because a flow record exists. [IPFIX protocol](https://www.rfc-editor.org/rfc/rfc7011.html), [sFlow version 5](https://sflow.org/sflow_version_5.txt).

Streaming telemetry also needs a collection contract. gNMI defines ONCE, POLL, and STREAM subscriptions, with stream behavior such as sample or on-change updates. A push stream can be delayed or disconnected, and values from different paths need not form one atomic snapshot. Use the device's model and timestamp semantics when comparing them. [gNMI specification](https://raw.githubusercontent.com/openconfig/reference/master/rpc/gnmi/gnmi-specification.md).

### Kernel and Cilium visibility

BPF programs and their user-space consumers can provide valuable datapath and syscall evidence. Their overhead depends on the hooks, program work, event volume, and export path. A single kernel version number does not establish support for every BPF program, helper, driver mode, or observability product. [Linux BPF documentation](https://docs.kernel.org/bpf/index.html).

Hubble adds observability to a Cilium deployment, including supported flow observations, metrics, and dependency views. It does not automatically observe every application operation or recover all encrypted contents. Its L7 visibility has additional requirements: the current Cilium guide explains L7 proxy support and policies that both expose and restrict matching traffic. Enabling such a policy is a traffic-policy change, not a passive dashboard setting. Event buffers, sampling/export choices, and collection failures can also remove observations. [Hubble overview](https://docs.cilium.io/en/stable/observability/hubble/), [metrics](https://docs.cilium.io/en/stable/observability/metrics/), [L7 visibility](https://docs.cilium.io/en/stable/observability/visibility/).

Continue with [Os Networking](../03-infrastructure/os-networking.md) for kernel/socket boundaries and [Network Kubernetes Deep Dive](../03-infrastructure/network-kubernetes-deep-dive.md) for namespaces, Services, and policy. This chapter installs no agent into a cluster and reads no host-wide network inventory; the network lab observes only its own processes and loopback target.

## 6. Propagate trace context and validate correlation identities

A trace represents instrumented operations and relationships. It can connect a request's pool wait, connection attempt, and downstream query when those stages are actually instrumented. It does not reveal an uninstrumented interval merely because another span is present. Parent and child durations can overlap, so summing span durations is not generally end-to-end latency.

For cross-process relationships, the sender injects context into a carrier and the receiver extracts it. A span context is data; use the propagator API to encode HTTP-compatible headers. This complete local example creates an active context and checks the resulting relationship without configuring a remote exporter:

```python
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.sampling import ALWAYS_ON
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator

provider = TracerProvider(
    sampler=ALWAYS_ON,
    resource=Resource({"service.name": "owned-context-lesson"}),
)
tracer = provider.get_tracer("lesson")
propagator = TraceContextTextMapPropagator()
try:
    with tracer.start_as_current_span("client") as client:
        carrier = {}
        propagator.inject(carrier)
        incoming = propagator.extract(carrier)
        with tracer.start_as_current_span("server", context=incoming) as server:
            assert server.get_span_context().trace_id == client.get_span_context().trace_id
            print(carrier["traceparent"])
finally:
    provider.shutdown()
```

The [SDK contract](../examples/network-observability-lab/otel_context_contract.py) additionally checks remote-parent identity, parent span ID, valid log correlation, missing propagation, and malformed input. It uses an in-memory exporter, so it tests local SDK behavior rather than Collector or backend delivery. [Python propagation](https://opentelemetry.io/docs/languages/python/propagation/), [OpenTelemetry trace API](https://opentelemetry.io/docs/specs/otel/trace/api/).

A W3C trace ID has 32 hexadecimal characters and a span ID has 16; a valid context also requires nonzero identifiers. Guard log enrichment with `is_valid` so an inactive context does not create misleading all-zero correlation fields. The tested SDK emits flags `03`: the sampled bit is `01`, and the random-trace-ID bit is `02`. Test bits rather than assuming that a sampled flags byte must equal `01`. Trace Context Level 2 documents the added random flag; its published page identifies itself as a Candidate Recommendation Draft. [Trace Context](https://www.w3.org/TR/trace-context/), [Level 2 publication](https://www.w3.org/TR/trace-context-2/).

The SDK fixture also accepts a well-formed caller-chosen trace header. Parsing it does not authenticate the caller or its business claims. Treat inbound context as correlation metadata, constrain what crosses trust boundaries, and keep credentials and sensitive data out of telemetry. For a real HTTP service, use the framework's supported instrumentation or carrier integration rather than copying a fictitious span-context method. [Handling sensitive telemetry](https://opentelemetry.io/docs/security/handling-sensitive-data/).

## 7. Design collection and sampling as a delivery pipeline

An instrumentation API, a Collector, a storage backend, and a query UI have different responsibilities. A typical pipeline receives telemetry, applies bounded processing and redaction, batches or queues it, then exports it. Transport success at one stage does not prove that a later storage or query stage retained the data. Monitor queue occupancy, export failures, dropped data, and the collection process itself.

The OpenTelemetry Collector uses explicit receivers, processors, exporters, and service pipelines. Component availability and defaults depend on the chosen distribution and version. The current configuration documentation uses the `debug` exporter for diagnostic output; old `logging` examples should not be copied blindly. Debug output is also a data destination, so choose its detail level and content deliberately. [Collector configuration](https://opentelemetry.io/docs/collector/configuration/).

Head sampling decides early which traces to retain. Tail sampling can use information from spans that reach the decision point, but requires appropriate routing, buffering, and decision windows. It cannot reconstruct spans discarded upstream, repair a missing parent header, or guarantee retention of every error when collection is overloaded. Metrics from the full event population and sampled traces therefore answer different questions. [Sampling guidance](https://opentelemetry.io/docs/concepts/sampling/).

```mermaid
flowchart LR
    A[Instrumented operation] --> H[Head sampling decision]
    H -->|Retained spans| C[Collection and bounded queues]
    H -->|Dropped spans| X[Unavailable to later sampling]
    C --> T[Tail decision using available spans]
    T --> S[Storage and query]
    M[Population counters] --> Q[Compare populations with sampled evidence]
    S --> Q
```

Use current deployment guidance for the selected backend. Jaeger v2 is built on the OpenTelemetry Collector framework and can configure collection, query, and other roles in one binary. An in-memory all-in-one setup is useful for a controlled exercise but loses data on restart; choosing a production storage and delivery design is a separate task. [Jaeger v2 architecture](https://www.jaegertracing.io/docs/latest/architecture/).

For logs, distinguish index labels from event fields or structured metadata. A trace ID is useful for lookup and correlation but can be an expensive index label if every request creates a new stream. Loki documents its label model and query behavior; adapt those choices to the backend rather than applying Prometheus's label rules mechanically. Promtail reached end of life on **March 2, 2026**. Current Grafana guidance directs migration toward Alloy; an old Promtail installation snippet is no longer a maintained starting point. [Loki labels](https://grafana.com/docs/loki/latest/get-started/labels/), [LogQL](https://grafana.com/docs/loki/latest/query/log_queries/), [Promtail lifecycle](https://grafana.com/docs/loki/latest/send-data/promtail/), [Alloy migration](https://grafana.com/docs/alloy/latest/set-up/migrate/from-promtail/).

## 8. Define objectives and alerts on the intended population

An SLI is a measurement with a defined population and time window. An SLO adds a target for that measurement. A contractual service commitment is another layer with its own terms. A p99 latency panel, a fraction of eligible requests completed within a threshold, and a probe-success fraction are different measurements; choose the one that matches the promise being evaluated.

For a request-based 99.9% objective, the allowed bad-event fraction is 0.001. The synthetic weighted bad fraction of about 0.010978 burns that allowance at about **10.98 times** the target rate over the selected measurement interval. That is a rate comparison, not a statement that 10.98% of a monthly budget has already been consumed. Burn-window arithmetic and the eligible-event count determine budget consumption. [SRE workbook: alerting on SLOs](https://sre.google/workbook/alerting-on-slos/).

The lab's target-failure alert uses both signals:

```promql
probe_success{job="owned-probe"} == 0
and on (instance)
up{job="owned-probe"} == 1
```

A separate rule handles failed probe scrapes. The fixture tests pending and firing states with its declared `for` duration, and verifies that an unavailable scrape does not become a known failed target probe. Those are teaching rules with explicit labels, not a production paging policy. A fixed minimum such as “every alert needs five minutes” ignores both the failure's urgency and the measurement's noise. [Alerting-rule semantics](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/), [rule unit testing](https://prometheus.io/docs/prometheus/latest/configuration/unit_testing_rules/).

Prometheus evaluates rule state; Alertmanager handles routing, grouping, inhibition, and notification behavior. A firing rule is not proof that a person received or acknowledged a page. Group related symptoms to make incidents understandable, and use inhibition only when the suppression relationship is justified. The monitoring system itself also needs an independent availability path; a stopped Prometheus server cannot reliably report its own current condition through its query API. [Alertmanager](https://prometheus.io/docs/alerting/latest/alertmanager/).

## 9. Budget cardinality, retention, and collection work

A new label combination creates another time series. Useful dimensions such as service, route template, and bounded outcome class support investigation; raw URLs, user IDs, or request IDs can create unbounded combinations. Cardinality also changes through churn when Pods, processes, or endpoint identities are replaced. Retained series history can cost resources after a particular label set is no longer active. [Metric naming](https://prometheus.io/docs/practices/naming/), [storage considerations](https://prometheus.io/docs/prometheus/latest/storage/).

This declared classic-histogram model counts five finite bucket boundaries, the `+Inf` bucket, sum, and count. It excludes optional created-time series and other instruments:

```python
instances, routes, methods, outcomes = 40, 20, 2, 3
finite_buckets = 5
series_per_label_set = finite_buckets + 3
active_series = instances * routes * methods * outcomes * series_per_label_set
scrape_seconds = 15
samples_per_day = active_series * (86400 // scrape_seconds)
assert active_series == 38400
assert samples_per_day == 221184000
print(active_series, samples_per_day)
```

The calculation assumes every combination is present at every scrape. It is a planning model, not a measured bill. Actual storage and cost also depend on histogram representation, compression, head/WAL overhead, retention, replication, remote-write behavior, and the backend's billing population. Measure those quantities before treating a sample estimate as stored bytes or money.

Choose information with its diagnostic value in mind. Fewer buckets can reduce retained data while widening the uncertainty shown in the histogram figure. Dropping a label can make fleet aggregation cheaper while removing the ability to isolate one failing route or client class. High-cardinality event lookup, exemplars, and traces can provide other paths to detail, subject to their own sampling and backend limits. This tradeoff connects network telemetry to [Ai Observability Monitoring](../../../400-ai-ml/05-production/ai-observability-monitoring.md), where model/tool stages and token populations need equally precise definitions.

## 10. Make a dashboard support a next decision

A useful dashboard follows an investigation from impact to a narrower mechanism. It keeps units, population filters, window lengths, and collection health visible. An instant-query result's timestamp can be the query evaluation time; use the appropriate sample-timestamp function when asking about collection age. Panels queried at different times are not one atomic snapshot.

| Question | Useful evidence | Next step |
|---|---|---|
| Are eligible operations failing? | Completed-operation fraction and duration distribution, split by affected route/client class | Identify the affected population and deadline stage |
| Is the observation path available? | Scrape health, probe result, freshness and expected-target inventory | Separate a target failure from missing telemetry |
| Is a resource constraining progress? | Queue/saturation and scoped interface/socket/error observations | Inspect the resource owner and compare successful operations |
| Which work consumed the interval? | Correlated spans/events with sampling and coverage context | Follow the specific dependency or uninstrumented gap |

Place impact and telemetry health near the top, then offer drill-downs that preserve relevant dimensions. A service map records observed relationships under the collection policy; it is not necessarily a complete dependency graph. A trace link is useful only if the context exists in the selected backend and retention window. [Grafana dashboard practices](https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/best-practices/).

For deeper study, read Gregg's USE method alongside Wilkie's RED method, then the Google SRE monitoring and SLO chapters cited above. They develop the connection between resource behavior, service impact, and an actionable response. Current protocol and implementation documentation supplies the version-specific details when those methods reach a concrete tool.

## 11. Reproduce the observations and challenge the conclusions

The [network runner](../examples/network_observability_contract.py) creates only its own loopback target and child processes. It renders the [Prometheus configuration template](../examples/network-observability-lab/prometheus.yml.tmpl), loads the [blackbox module](../examples/network-observability-lab/blackbox.yml), and runs the [recording/alert rules](../examples/network-observability-lab/recording.rules.yml) against the [virtual-time fixtures](../examples/network-observability-lab/rules.tests.yml). The declared [Python requirements](../examples/network-observability-lab/requirements.txt) name the tested top-level versions; they are not a complete transitive lock.

The recorded release binaries are **Prometheus/promtool 3.15.1** and **blackbox exporter 0.29.1**, verified against published release digests and checksum files before execution. Python is 3.14.4; the SDK test uses OpenTelemetry 1.45.1. The [Prometheus release](https://github.com/prometheus/prometheus/releases/tag/v3.15.1) and [blackbox release](https://github.com/prometheus/blackbox_exporter/releases/tag/v0.29.1) identify the tested implementations. The runner requires POSIX signals and `lsof` for listener ownership; supply the appropriate verified executables explicitly.

From this chapter's directory, with the requirements installed in your selected environment:

```bash
: "${PROMETHEUS_BIN:?Set the absolute verified prometheus path}"
: "${PROMTOOL_BIN:?Set the absolute verified promtool path}"
: "${BLACKBOX_BIN:?Set the absolute verified blackbox_exporter path}"
python3 ../examples/network_observability_contract.py \
  --prometheus "$PROMETHEUS_BIN" --promtool "$PROMTOOL_BIN" --blackbox "$BLACKBOX_BIN"
python3 ../examples/network-observability-lab/otel_context_contract.py
```

The [execution record](../../../900-system/_audits/network-observation-checks-2026-10-30.json) separates **11 live checks**, **14 Promtool query/alert outcomes**, and **8 SDK checks**. Configuration/rule validation and the arithmetic/figure checks have their own evidence. No Alertmanager notification, Grafana deployment, Collector export, SNMP device, Cilium cluster, or public target is substituted for those tests.

Explain the three monitoring states in the probe table without calling an absent measurement a successful target. Then explain why the two plotted populations produce one histogram estimate despite different tails, and why the small instance's 50% error rate cannot be averaged directly with the large instance's 1%. Finally, identify what evidence would be missing if a span were dropped before tail sampling. Continue to [Network Security Fundamentals](network-security-fundamentals.md) and [Network Performance Optimization](network-performance-optimization.md) with those measurement boundaries in place; linked chapters keep their own review status.
