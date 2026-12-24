"""Product Service - manages products and orders. Port 5002.
Depends on user-service (validates the user before placing an order)."""
import hashlib
import os

import pymysql
import requests
from flask import Flask, jsonify, request
from prometheus_flask_exporter import PrometheusMetrics

app = Flask(__name__)
metrics = PrometheusMetrics(app)
metrics.info("app_info", "Product service info", version=os.getenv("APP_VERSION", "1.0"))

USER_SERVICE_URL = os.getenv("USER_SERVICE_URL", "http://user-service:5001")


def get_conn():
    return pymysql.connect(
        host=os.getenv("DB_HOST", "mysql"),
        user=os.getenv("DB_USER", "appuser"),
        password=os.getenv("DB_PASSWORD", "apppass"),
        database=os.getenv("DB_NAME", "shopdb"),
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True,
        connect_timeout=5,
    )


def db_query(sql, params=None, fetch=True):
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params or ())
            return cur.fetchall() if fetch else cur.lastrowid
    finally:
        conn.close()


def user_exists(user_id):
    r = requests.get(f"{USER_SERVICE_URL}/users/{user_id}", timeout=5)
    return r.status_code == 200


@app.route("/health")
def health():
    return jsonify(status="ok", service="product-service")


@app.route("/products", methods=["GET"])
def list_products():
    return jsonify(db_query("SELECT id, name, price, stock FROM products ORDER BY id"))


@app.route("/products", methods=["POST"])
def create_product():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    try:
        price = float(data.get("price"))
        stock = int(data.get("stock", 0))
    except (TypeError, ValueError):
        return jsonify(error="price and stock must be numbers"), 400
    if not name or price <= 0:
        return jsonify(error="valid name and price are required"), 400
    new_id = db_query("INSERT INTO products (name, price, stock) VALUES (%s,%s,%s)",
                      (name, price, stock), fetch=False)
    return jsonify(id=new_id, name=name, price=price, stock=stock), 201


@app.route("/orders", methods=["GET"])
def list_orders():
    return jsonify(db_query(
        "SELECT o.id, o.user_id, p.name AS product, o.quantity, o.created_at "
        "FROM orders o JOIN products p ON p.id = o.product_id ORDER BY o.id DESC"))


@app.route("/orders", methods=["POST"])
def create_order():
    data = request.get_json(silent=True) or {}
    try:
        user_id = int(data.get("user_id"))
        product_id = int(data.get("product_id"))
        quantity = int(data.get("quantity", 1))
    except (TypeError, ValueError):
        return jsonify(error="user_id, product_id and quantity must be integers"), 400
    if quantity < 1:
        return jsonify(error="quantity must be at least 1"), 400
    if not user_exists(user_id):
        return jsonify(error="user does not exist"), 404
    order_id = db_query("INSERT INTO orders (user_id, product_id, quantity) VALUES (%s,%s,%s)",
                        (user_id, product_id, quantity), fetch=False)
    return jsonify(id=order_id, user_id=user_id, product_id=product_id, quantity=quantity), 201


@app.route("/compute")
def compute():
    """CPU-heavy endpoint used to generate load for HPA testing."""
    n = min(int(request.args.get("n", 20000)), 200000)
    h = b"seed"
    for _ in range(n):
        h = hashlib.sha256(h).digest()
    return jsonify(iterations=n, digest=h.hex()[:16])


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5002)
