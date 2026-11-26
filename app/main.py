import time
import random
import requests

from flask import Flask, jsonify
from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.flask import FlaskInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor

resource = Resource.create({
    "service.name": "advanced-soc-api",
    "service.version": "1.0.0",
    "deployment.environment": "development"
})

provider = TracerProvider(resource=resource)
provider.add_span_processor(BatchSpanProcessor(
    OTLPSpanExporter(endpoint="http://127.0.0.1:4318/v1/traces")
))

trace.set_tracer_provider(provider)
tracer = trace.get_tracer(__name__)

app = Flask(__name__)
FlaskInstrumentor().instrument_app(app)
RequestsInstrumentor().instrument()

@app.route("/health")
def health():
    return jsonify(status="healthy")

@app.route("/api/resources")
def resources():
    with tracer.start_as_current_span("database.query") as span:
        span.set_attribute("db.system", "simulated")
        time.sleep(random.uniform(0.02, 0.15))
    return jsonify(resources=12, status="success")

@app.route("/api/dashboard")
def dashboard():
    response = requests.get("http://127.0.0.1:8001/api/resources", timeout=5)
    return jsonify(response.json())

@app.route("/api/slow")
def slow():
    with tracer.start_as_current_span("slow.operation"):
        time.sleep(random.uniform(0.8, 1.5))
    return jsonify(status="slow_response")

@app.route("/api/error")
def error():
    span = trace.get_current_span()
    span.set_status(trace.Status(trace.StatusCode.ERROR))
    span.set_attribute("error.type", "SimulatedApplicationError")
    return jsonify(error="Simulated application failure"), 500

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000, threaded=True)

