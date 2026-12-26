"""Local SDK propagation/identification contract; no model calls or remote exporter."""
import importlib.metadata
import json
import platform
import re
from opentelemetry import trace
from opentelemetry.context import Context
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.sdk.trace.sampling import ALWAYS_ON
from opentelemetry.trace import SpanKind
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator


def run():
    checks = []
    def check(name, condition):
        if not condition:
            raise AssertionError(name)
        checks.append(name)
    exporter = InMemorySpanExporter()
    provider = TracerProvider(sampler=ALWAYS_ON, resource=Resource({'service.name': 'owned-context-lesson'}))
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    tracer = provider.get_tracer('owned-network-lesson')
    propagator = TraceContextTextMapPropagator()
    try:
        check('inactive context is not a usable correlation identity', not trace.get_current_span(Context()).get_span_context().is_valid)
        with tracer.start_as_current_span('client', kind=SpanKind.CLIENT) as client:
            carrier = {}
            propagator.inject(carrier)
            check('propagator injects a complete W3C traceparent', bool(re.fullmatch(r'00-[0-9a-f]{32}-[0-9a-f]{16}-[0-9a-f]{2}', carrier.get('traceparent', ''))) and bool(int(carrier['traceparent'].split('-')[-1], 16) & 1))
            extracted = propagator.extract(carrier)
            remote = trace.get_current_span(extracted).get_span_context()
            check('extract preserves a remote parent with the caller trace ID', remote.is_valid and remote.is_remote and remote.trace_id == client.get_span_context().trace_id)
            with tracer.start_as_current_span('server', context=extracted, kind=SpanKind.SERVER) as server:
                context = server.get_span_context()
                log = {'event': 'owned-demo-span', 'service': 'owned-context-lesson'}
                if context.is_valid:
                    log.update(trace_id=format(context.trace_id, '032x'), span_id=format(context.span_id, '016x'))
                check('log correlation uses valid full-length trace/span IDs', bool(re.fullmatch('[0-9a-f]{32}', log.get('trace_id', ''))) and bool(re.fullmatch('[0-9a-f]{16}', log.get('span_id', ''))))
        spans = {span.name: span for span in exporter.get_finished_spans()}
        check('server span shares trace and names caller span as parent', spans['server'].context.trace_id == spans['client'].context.trace_id and spans['server'].parent.span_id == spans['client'].context.span_id)
        with tracer.start_as_current_span('without-propagation', context=Context()) as independent:
            check('missing propagation creates a separate root in this fixture', independent.get_span_context().trace_id != spans['client'].context.trace_id)
        invalid = trace.get_current_span(propagator.extract({'traceparent': 'abc123'})).get_span_context()
        check('short illustrative trace header is rejected', not invalid.is_valid)
        forged_carrier = {'traceparent': '00-0123456789abcdef0123456789abcdef-0123456789abcdef-01'}
        forged = trace.get_current_span(propagator.extract(forged_carrier)).get_span_context()
        check('well-formed caller-chosen context parses without authenticating identity', forged.is_valid and forged.is_remote and forged.trace_id == int('0123456789abcdef0123456789abcdef', 16))
        return {'checks': len(checks), 'passed': checks, 'carrier': carrier, 'log': log,
                'span_names': sorted(span.name for span in exporter.get_finished_spans()),
                'python': platform.python_version(), 'opentelemetry_sdk': importlib.metadata.version('opentelemetry-sdk'),
                'scope': 'In-process explicit W3C propagator and AlwaysOn SDK with SimpleSpanProcessor/in-memory exporter. No HTTP instrumentation,Collector,OTLP/backend delivery,sampling-policy or authenticated-identity certification.'}
    finally:
        provider.shutdown()


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
