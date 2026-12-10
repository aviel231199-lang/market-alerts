import asyncio

from tests.test_accounts import make_client


def test_telegram_link_and_free_text(tmp_path, monkeypatch):
    c = make_client(tmp_path, monkeypatch)
    import app.main as m
    m.settings.travelpayouts_token = None  # keep the test offline (demo data)
    m.provider = m.make_provider()
    c.post("/api/auth/register", json={"username": "dana", "password": "1234"})

    # no bot configured yet
    assert c.post("/api/auth/telegram-link").status_code == 503
    m.telegram_bot.BOT["username"] = "test_trip_bot"
    url = c.post("/api/auth/telegram-link").json()["url"]
    assert url.startswith("https://t.me/test_trip_bot?start=")
    code = url.split("start=")[1]

    reply = asyncio.run(m.bot_handler("777", f"/start {code}"))
    assert "חובר" in reply[0]
    assert c.get("/api/auth/me").json()["user"]["telegram_chat_id"] == "777"
    assert "לא בתוקף" in asyncio.run(m.bot_handler("777", f"/start {code}"))  # one-time

    # an alert made in Telegram belongs to the linked account
    asyncio.run(m.bot_handler("777", "/watch יוון עד 500"))
    assert len(c.get("/api/alerts").json()) == 1

    # free text without AI is treated as a search and returns trips
    out = asyncio.run(m.bot_handler("777", "סופ\"ש ביוון בפברואר"))
    assert "₪" in out
    m.telegram_bot.BOT["username"] = None


def test_small_talk_without_ai_is_not_a_search(tmp_path, monkeypatch):
    c = make_client(tmp_path, monkeypatch)
    r = c.post("/api/chat", json={"messages": [{"role": "user", "text": "מה איתך אחי"}]}).json()
    assert r["trips"] == [] and "לאן" in r["reply"]
    r = c.post("/api/chat", json={"messages": [{"role": "user", "text": "רומא במאי"}]}).json()
    assert r["trips"]
