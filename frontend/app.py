"""Frontend Service - web UI. Port 5000.
Calls user-service and product-service over Kubernetes service DNS."""
import os

import requests
from flask import Flask, jsonify, redirect, render_template_string, request, url_for
from prometheus_flask_exporter import PrometheusMetrics

app = Flask(__name__)
metrics = PrometheusMetrics(app)

APP_VERSION = os.getenv("APP_VERSION", "1.0")
USER_SERVICE_URL = os.getenv("USER_SERVICE_URL", "http://user-service:5001")
PRODUCT_SERVICE_URL = os.getenv("PRODUCT_SERVICE_URL", "http://product-service:5002")
metrics.info("app_info", "Frontend info", version=APP_VERSION)

PAGE = """<!doctype html>
<html><head><title>Mini Shop</title>
<style>body{font-family:Arial;margin:30px;color:#222}table{border-collapse:collapse}
td,th{border:1px solid #999;padding:4px 10px}form{margin:10px 0}</style></head>
<body>
<h1>Mini Shop</h1>
<p id="version">Version: {{ version }}</p>
<p><a id="home-link" href="/">Home</a> | <a id="orders-link" href="/orders">Orders</a></p>
{% if msg %}<p id="message">{{ msg }}</p>{% endif %}
{% if error %}<p id="error">{{ error }}</p>{% endif %}
{% block content %}{% endblock %}
</body></html>"""

HOME = PAGE.replace("{% block content %}{% endblock %}", """
<h2>Products</h2>
<table id="products-table"><tr><th>ID</th><th>Name</th><th>Price</th><th>Stock</th></tr>
{% for p in products %}<tr><td>{{p.id}}</td><td>{{p.name}}</td><td>{{p.price}}</td><td>{{p.stock}}</td></tr>{% endfor %}
</table>

<h2>Add User</h2>
<form id="add-user-form" method="post" action="/add-user">
  <input id="name" name="name" placeholder="Name" required>
  <input id="email" name="email" placeholder="Email" required>
  <button id="add-user-btn" type="submit">Add User</button>
</form>

<h2>Users</h2>
<table id="users-table"><tr><th>ID</th><th>Name</th><th>Email</th></tr>
{% for u in users %}<tr><td>{{u.id}}</td><td>{{u.name}}</td><td>{{u.email}}</td></tr>{% endfor %}
</table>

<h2>Place Order</h2>
<form id="order-form" method="post" action="/order">
  <select id="user_id" name="user_id">{% for u in users %}<option value="{{u.id}}">{{u.name}}</option>{% endfor %}</select>
  <select id="product_id" name="product_id">{% for p in products %}<option value="{{p.id}}">{{p.name}}</option>{% endfor %}</select>
  <input id="quantity" name="quantity" type="number" value="1" min="1">
  <button id="order-btn" type="submit">Place Order</button>
</form>
""")

ORDERS = PAGE.replace("{% block content %}{% endblock %}", """
<h2>Orders</h2>
<table id="orders-table"><tr><th>ID</th><th>User ID</th><th>Product</th><th>Qty</th></tr>
{% for o in orders %}<tr><td>{{o.id}}</td><td>{{o.user_id}}</td><td>{{o.product}}</td><td>{{o.quantity}}</td></tr>{% endfor %}
</table>
""")


def api_get(url):
    r = requests.get(url, timeout=10)
    r.raise_for_status()
    return r.json()


def api_post(url, payload):
    r = requests.post(url, json=payload, timeout=10)
    return r.status_code, r.json()


@app.route("/health")
def health():
    return jsonify(status="ok", service="frontend", version=APP_VERSION)


@app.route("/")
def home():
    error = None
    try:
        products = api_get(f"{PRODUCT_SERVICE_URL}/products")
        users = api_get(f"{USER_SERVICE_URL}/users")
    except Exception as exc:  # backend unavailable
        products, users, error = [], [], f"Backend unavailable: {exc.__class__.__name__}"
    return render_template_string(HOME, products=products, users=users, version=APP_VERSION,
                                  msg=request.args.get("msg"), error=error)


@app.route("/add-user", methods=["POST"])
def add_user():
    status, body = api_post(f"{USER_SERVICE_URL}/users",
                            {"name": request.form.get("name"), "email": request.form.get("email")})
    msg = "User added successfully" if status == 201 else f"Error: {body.get('error')}"
    return redirect(url_for("home", msg=msg))


@app.route("/order", methods=["POST"])
def order():
    status, body = api_post(f"{PRODUCT_SERVICE_URL}/orders", {
        "user_id": request.form.get("user_id"),
        "product_id": request.form.get("product_id"),
        "quantity": request.form.get("quantity", 1)})
    msg = "Order placed successfully" if status == 201 else f"Error: {body.get('error')}"
    return redirect(url_for("home", msg=msg))


@app.route("/orders")
def orders():
    try:
        data, error = api_get(f"{PRODUCT_SERVICE_URL}/orders"), None
    except Exception as exc:
        data, error = [], f"Backend unavailable: {exc.__class__.__name__}"
    return render_template_string(ORDERS, orders=data, version=APP_VERSION, msg=None, error=error)


@app.route("/compute")
def compute():
    """Forwards CPU-heavy requests to product-service (used for load testing)."""
    return jsonify(api_get(f"{PRODUCT_SERVICE_URL}/compute?n={request.args.get('n', 20000)}"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
