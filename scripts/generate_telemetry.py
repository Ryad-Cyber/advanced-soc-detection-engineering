import logging
import time
import random
import requests

from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.sdk._logs import LoggerProvider, LoggingHandler
from opentelemetry.sdk._logs.export import BatchLogRecordProcessor
from opentelemetry.exporter.otlp.proto.http._log_exporter import OTLPLogExporter

resource = Resource.create({
    "service.name": "advanced-soc-telemetry",
    "deployment.environment": "development"
})

metric_reader = PeriodicExportingMetricReader(
    OTLPMetricExporter(endpoint="http://127.0.0.1:4318/v1/metrics"),
    export_interval_millis=5000
)

meter_provider = MeterProvider(
    resource=resource,
    metric_readers=[metric_reader]
)

meter = meter_provider.get_meter("advanced-soc")

counter = meter.create_counter("soc.http.requests")
errors = meter.create_counter("soc.http.errors")
latency = meter.create_histogram("soc.http.duration", unit="ms")

logger_provider = LoggerProvider(resource=resource)

logger_provider.add_log_record_processor(
    BatchLogRecordProcessor(
        OTLPLogExporter(endpoint="http://127.0.0.1:4318/v1/logs")
    )
)

logger = logging.getLogger("advanced-soc")
logger.setLevel(logging.INFO)
logger.addHandler(LoggingHandler(
    level=logging.INFO,
    logger_provider=logger_provider
))

for i in range(60):
    endpoint = random.choice([
        "/api/dashboard",
        "/api/resources",
        "/api/slow",
        "/api/error"
    ])

    start = time.perf_counter()
    response = requests.get("http://127.0.0.1:8000" + endpoint, timeout=10)
    duration = (time.perf_counter() - start) * 1000

    attributes = {
        "http.route": endpoint,
        "http.status_code": response.status_code
    }

    counter.add(1, attributes)
    latency.record(duration, attributes)

    if response.status_code >= 500:
        errors.add(1, attributes)
        logger.error("Application request failed", extra=attributes)
    elif duration > 700:
        logger.warning("High application latency", extra=attributes)
    else:
        logger.info("Application request successful", extra=attributes)

    print(f"{i+1}/60 | {endpoint} | {response.status_code} | {duration:.2f} ms")

    time.sleep(0.2)

meter_provider.force_flush()
logger_provider.force_flush()
meter_provider.shutdown()
logger_provider.shutdown()

print("Telemetry export completed.")
