import time

import sentry_sdk
from flask import Flask

sentry_sdk.init()  # reads SENTRY_DSN from the environment

app = Flask(__name__)


def load_cart():
    time.sleep(0.02)
    return [{"sku": "mug", "price": 12}, {"sku": "shirt", "price": 20}]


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
