import app as svc


def client():
    svc.app.config["TESTING"] = True
    return svc.app.test_client()


def test_health():
    r = client().get("/health")
    assert r.status_code == 200
    assert r.get_json()["status"] == "ok"


def test_list_users(monkeypatch):
    monkeypatch.setattr(svc, "db_list_users", lambda: [{"id": 1, "name": "Ali", "email": "ali@test.com"}])
    r = client().get("/users")
    assert r.status_code == 200
    assert r.get_json()[0]["name"] == "Ali"


def test_get_user_not_found(monkeypatch):
    monkeypatch.setattr(svc, "db_get_user", lambda uid: None)
    assert client().get("/users/99").status_code == 404


def test_create_user(monkeypatch):
    monkeypatch.setattr(svc, "db_create_user", lambda n, e: 7)
    r = client().post("/users", json={"name": "Sara", "email": "sara@test.com"})
    assert r.status_code == 201
    assert r.get_json()["id"] == 7


def test_create_user_invalid():
    r = client().post("/users", json={"name": "", "email": "bad"})
    assert r.status_code == 400
