import time
import random
from flask import Flask, jsonify
from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.flask import FlaskInstrumentor

provider = TracerProvider(resource=Resource.create({
    "service.name": "advanced-soc-backend",
    "service.version": "1.0.0"
}))

provider.add_span_processor(BatchSpanProcessor(
    OTLPSpanExporter(endpoint="http://127.0.0.1:4318/v1/traces")
))

trace.set_tracer_provider(provider)
tracer = trace.get_tracer(__name__)

app = Flask(__name__)
FlaskInstrumentor().instrument_app(app)

@app.route("/api/resources")
def resources():
    with tracer.start_as_current_span("backend.database.query"):
        time.sleep(random.uniform(0.03, 0.12))
    return jsonify(resources=12, status="success")

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8001, threaded=True)
