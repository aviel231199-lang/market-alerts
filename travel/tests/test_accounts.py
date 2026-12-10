from fastapi.testclient import TestClient


def make_client(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "t.db"))
    import importlib

    import app.config
    importlib.reload(app.config)
    import app.storage
    importlib.reload(app.storage)
    import app.main
    importlib.reload(app.main)
    app.main.settings.gemini_api_key = None
    app.main.settings.anthropic_api_key = None
    return TestClient(app.main.app, base_url="https://testserver")


def test_register_login_and_private_alerts(tmp_path, monkeypatch):
    a = make_client(tmp_path, monkeypatch)
    assert a.post("/api/alerts/from-text", json={"text": "יוון עד 500"}).status_code == 401
    r = a.post("/api/auth/register", json={"username": "dana", "password": "secret1"})
    assert r.status_code == 200 and r.json()["username"] == "dana"
    assert a.post("/api/auth/register", json={"username": "DANA", "password": "secret1"}).status_code == 409
    assert a.post("/api/alerts/from-text", json={"text": "יוון עד 500"}).status_code == 200
    assert len(a.get("/api/alerts").json()) == 1

    b = TestClient(a.app, base_url="https://testserver")
    assert b.get("/api/alerts").json() == []
    assert b.post("/api/auth/login", json={"username": "dana", "password": "wrong!"}).status_code == 401
    b.post("/api/auth/register", json={"username": "yossi", "password": "secret2"})
    alert_id = a.get("/api/alerts").json()[0]["id"]
    b.delete(f"/api/alerts/{alert_id}")  # someone else's alert: must not be deleted
    assert len(a.get("/api/alerts").json()) == 1
    assert b.get("/api/alerts").json() == []

    a.post("/api/auth/logout")
    assert a.get("/api/auth/me").json()["user"] is None


def test_chat_without_ai_searches(tmp_path, monkeypatch):
    c = make_client(tmp_path, monkeypatch)
    r = c.post("/api/chat", json={"messages": [{"role": "user", "text": "סופ\"ש ביוון בחודש הבא"}]})
    assert r.status_code == 200
    body = r.json()
    assert body["reply"] and isinstance(body["trips"], list)
