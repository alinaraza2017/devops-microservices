import app as svc


def client():
    svc.app.config["TESTING"] = True
    return svc.app.test_client()


def test_health():
    assert client().get("/health").status_code == 200


def test_list_products(monkeypatch):
    monkeypatch.setattr(svc, "db_query", lambda *a, **k: [{"id": 1, "name": "Laptop", "price": 1000, "stock": 5}])
    r = client().get("/products")
    assert r.status_code == 200
    assert r.get_json()[0]["name"] == "Laptop"


def test_create_product_invalid():
    assert client().post("/products", json={"name": "X", "price": "abc"}).status_code == 400


def test_create_order_unknown_user(monkeypatch):
    monkeypatch.setattr(svc, "user_exists", lambda uid: False)
    r = client().post("/orders", json={"user_id": 5, "product_id": 1, "quantity": 1})
    assert r.status_code == 404


def test_create_order_ok(monkeypatch):
    monkeypatch.setattr(svc, "user_exists", lambda uid: True)
    monkeypatch.setattr(svc, "db_query", lambda *a, **k: 11)
    r = client().post("/orders", json={"user_id": 1, "product_id": 1, "quantity": 2})
    assert r.status_code == 201
    assert r.get_json()["id"] == 11


def test_compute():
    r = client().get("/compute?n=100")
    assert r.status_code == 200
    assert r.get_json()["iterations"] == 100
