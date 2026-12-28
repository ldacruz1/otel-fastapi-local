from __future__ import annotations

import os
import time

from fastapi import FastAPI, HTTPException
from opentelemetry import metrics, trace
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.logging import LoggingInstrumentor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

name = os.getenv("OTEL_SERVICE_NAME", "fastapi-local-demo")
endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://collector:4318")
resource = Resource.create({"service.name": name, "deployment.environment": "local"})

tp = TracerProvider(resource=resource)
tp.add_span_processor(BatchSpanProcessor(
    OTLPSpanExporter(endpoint=f"{endpoint}/v1/traces")))
trace.set_tracer_provider(tp)
tracer = trace.get_tracer(__name__)

reader = PeriodicExportingMetricReader(
    OTLPMetricExporter(endpoint=f"{endpoint}/v1/metrics"),
    export_interval_millis=5000,
)
metrics.set_meter_provider(MeterProvider(resource=resource, metric_readers=[reader]))
counter = metrics.get_meter(__name__).create_counter("demo_requests_total")

app = FastAPI(title="OpenTelemetry FastAPI local demo")
FastAPIInstrumentor.instrument_app(
    app, tracer_provider=tp, meter_provider=metrics.get_meter_provider())
LoggingInstrumentor().instrument()


@app.get("/")
def root():
    counter.add(1, {"route": "/"})
    return {"service": name, "mode": "local"}


@app.get("/health")
def health():
    counter.add(1, {"route": "/health"})
    return {"status": "ok"}


@app.get("/items/{item_id}")
def item(item_id: int):
    counter.add(1, {"route": "/items/{item_id}"})
    with tracer.start_as_current_span("load-local-item") as span:
        span.set_attribute("item.id", item_id)
        time.sleep(0.01)
        if item_id < 0:
            error = ValueError("item_id must be non-negative")
            span.record_exception(error)
            raise HTTPException(status_code=400, detail=str(error))
    return {"item_id": item_id}
