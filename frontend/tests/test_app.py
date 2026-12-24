import app as svc

PRODUCTS = [{"id": 1, "name": "Laptop", "price": 1000, "stock": 5}]
USERS = [{"id": 1, "name": "Ali", "email": "ali@test.com"}]


def client():
    svc.app.config["TESTING"] = True
    return svc.app.test_client()


def fake_get(url):
    return PRODUCTS if "products" in url else USERS


def test_health():
    assert client().get("/health").get_json()["status"] == "ok"


def test_home_renders(monkeypatch):
    monkeypatch.setattr(svc, "api_get", fake_get)
    r = client().get("/")
    assert r.status_code == 200
    assert b"Laptop" in r.data and b"Ali" in r.data


def test_home_backend_down(monkeypatch):
    def boom(url):
        raise ConnectionError()
    monkeypatch.setattr(svc, "api_get", boom)
    r = client().get("/")
    assert r.status_code == 200
    assert b"Backend unavailable" in r.data


def test_add_user_redirects(monkeypatch):
    monkeypatch.setattr(svc, "api_post", lambda url, p: (201, {"id": 2}))
    r = client().post("/add-user", data={"name": "Sara", "email": "s@t.com"})
    assert r.status_code == 302
    assert "User+added" in r.headers["Location"] or "User%20added" in r.headers["Location"]


def test_order_error_message(monkeypatch):
    monkeypatch.setattr(svc, "api_post", lambda url, p: (404, {"error": "user does not exist"}))
    r = client().post("/order", data={"user_id": 9, "product_id": 1, "quantity": 1})
    assert r.status_code == 302
