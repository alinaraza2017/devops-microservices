"""User Service - manages users. Port 5001."""
import os

import pymysql
from flask import Flask, jsonify, request
from prometheus_flask_exporter import PrometheusMetrics

app = Flask(__name__)
metrics = PrometheusMetrics(app)
metrics.info("app_info", "User service info", version=os.getenv("APP_VERSION", "1.0"))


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


def db_list_users():
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id, name, email FROM users ORDER BY id")
            return cur.fetchall()
    finally:
        conn.close()


def db_get_user(user_id):
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id, name, email FROM users WHERE id=%s", (user_id,))
            return cur.fetchone()
    finally:
        conn.close()


def db_create_user(name, email):
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("INSERT INTO users (name, email) VALUES (%s, %s)", (name, email))
            return cur.lastrowid
    finally:
        conn.close()


@app.route("/health")
def health():
    return jsonify(status="ok", service="user-service")


@app.route("/users", methods=["GET"])
def list_users():
    return jsonify(db_list_users())


@app.route("/users/<int:user_id>", methods=["GET"])
def get_user(user_id):
    user = db_get_user(user_id)
    if not user:
        return jsonify(error="user not found"), 404
    return jsonify(user)


@app.route("/users", methods=["POST"])
def create_user():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip()
    if not name or "@" not in email:
        return jsonify(error="valid name and email are required"), 400
    new_id = db_create_user(name, email)
    return jsonify(id=new_id, name=name, email=email), 201


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)
