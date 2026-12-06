import os
import time

import sentry_sdk
from flask import Flask
from opentelemetry import trace
from opentelemetry.instrumentation.flask import FlaskInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from sentry_sdk.integrations.otlp import OTLPIntegration

trace.set_tracer_provider(TracerProvider(resource=Resource.create({"service.name": "shop"})))

sentry_sdk.init(  # reads SENTRY_DSN from the environment
    integrations=[
        # Sends spans to Tempo, and makes Sentry use the OpenTelemetry trace_id for errors
        OTLPIntegration(collector_url=os.getenv("OTLP_TRACES_URL", "http://localhost:4318/v1/traces")),
    ],
)

app = Flask(__name__)
FlaskInstrumentor().instrument_app(app)

tracer = trace.get_tracer(__name__)


@tracer.start_as_current_span("load_cart")
def load_cart():
    time.sleep(0.02)
    return [{"sku": "mug", "price": 12}, {"sku": "shirt", "price": 20}]


@tracer.start_as_current_span("charge_card")
def charge_card(cart):
    time.sleep(0.05)
    discounted = [item for item in cart if item.get("discount")]
    return sum(item["price"] for item in cart) / len(discounted)  # bug: fails when nothing is discounted


@app.route("/")
def index():
    return "ok\n"


@app.route("/checkout")
def checkout():
    cart = load_cart()
    charge_card(cart)
    return "paid\n"
