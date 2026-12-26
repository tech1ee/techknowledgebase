"""Local-only OpenTelemetry example, tested with opentelemetry-sdk==1.45.1.

Run this file separately; the default stdlib test suite does not import it.
"""
from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.trace import Status, StatusCode


def main() -> None:
    exporter = InMemorySpanExporter()
    provider = TracerProvider(resource=Resource.create({"service.name": "learning-assistant"}))
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    tracer = provider.get_tracer("encyclopedia.telemetry", "1.0")
    with tracer.start_as_current_span("answer.request") as request:
        request.set_attribute("app.release", "fixture-v1")
        request.set_attribute("app.prompt.version", "policy-v2")
        with tracer.start_as_current_span("policy.retrieve") as retrieval:
            retrieval.set_attribute("app.retrieval.result_count", 2)
            retrieval.set_attribute("app.corpus.version", "fixture-v3")
        with tracer.start_as_current_span("model.generate") as generation:
            # These are fixture measurements in our own namespace, not provider data.
            generation.set_attribute("app.fixture.input_tokens", 120)
            generation.set_attribute("app.fixture.output_tokens", 25)
        request.set_attribute("app.answer.supported", False)
        # Transport completion and semantic failure are deliberately separate.
    with tracer.start_as_current_span("answer.request") as failed_request:
        with tracer.start_as_current_span("policy.retrieve") as failed_retrieval:
            failed_retrieval.set_status(Status(StatusCode.ERROR, "dependency_unavailable"))
            failed_retrieval.set_attribute("error.type", "dependency_unavailable")
        failed_request.set_attribute("app.outcome", "needs_retry")

    spans = exporter.get_finished_spans()
    assert len(spans) == 5
    first_trace = [s for s in spans if s.context.trace_id == request.get_span_context().trace_id]
    assert len(first_trace) == 3
    assert {s.parent.span_id for s in first_trace if s.parent} == {request.get_span_context().span_id}
    assert len({s.context.trace_id for s in spans}) == 2
    assert sum(s.status.status_code == StatusCode.ERROR for s in spans) == 1
    assert not any("prompt" == k or "content" in k for s in spans for k in s.attributes)
    assert next(s for s in first_trace if s.name == "answer.request").status.status_code == StatusCode.UNSET
    for span in spans:
        print(span.name, "parent=" + ("yes" if span.parent else "no"),
              span.status.status_code.name, dict(span.attributes))
    provider.shutdown()
    print("Verified: two traces, child relationships, failure status, no content payloads.")


if __name__ == "__main__":
    main()
