import asyncio
from datetime import date, timedelta

from tests.test_accounts import make_client


def test_lastminute_endpoint_bot_and_push(tmp_path, monkeypatch):
    c = make_client(tmp_path, monkeypatch)
    import app.main as m
    m.settings.travelpayouts_token = None  # offline demo data
    m.provider = m.make_provider()

    r = c.get("/api/lastminute?days=10").json()
    assert r["trips"] and r["usual"]
    soon = date.today() + timedelta(days=10)
    assert all(t["outbound"]["segments"][0]["depart"][:10] <= soon.isoformat() for t in r["trips"])

    assert "רגע אחרון" in asyncio.run(m.bot_handler("55", "/lastminute"))
    assert "נרשמת" in asyncio.run(m.bot_handler("55", "/start lm"))
    assert m.store.kv_get("lm_subs") == ["55"]

    # a big drop is pushed once to subscribers
    sent = []
    async def fake_send(chat, text, buttons=None):
        sent.append((chat, text))
    monkeypatch.setattr(m.telegram_bot, "send", fake_send)
    monkeypatch.setattr(m.settings, "telegram_bot_token", "x")
    trip = m.Trip.model_validate(r["trips"][0])
    async def fake_lines(limit=5, only_drops=False):
        return [(trip, 40)]
    monkeypatch.setattr(m, "lastminute_lines", fake_lines)
    assert asyncio.run(m.push_lastminute()) == 1 and "40%" in sent[0][1]
    assert asyncio.run(m.push_lastminute()) == 0  # not sent twice

    assert "ביטלתי" in asyncio.run(m.bot_handler("55", "/lastminute off"))
    assert m.store.kv_get("lm_subs") == []


def test_drop_pct():
    from app import lastminute
    class T:  # minimal stand-in
        destination, total_price = "ATH", 300
    assert lastminute.drop_pct(T, {"ATH": 400}) == 25
    assert lastminute.drop_pct(T, {"ATH": 250}) == 0


def test_guides(tmp_path, monkeypatch):
    c = make_client(tmp_path, monkeypatch)
    import app.main as m
    m.settings.travelpayouts_token = None
    m.provider = m.make_provider()
    assert "מדריכי יעדים" in c.get("/guides").text
    page = c.get("/guide/athens").text
    assert "אתונה" in page and "facebook.com/search/groups" in page
    assert c.get("/guide/nowhere").status_code == 404
    assert c.get("/api/guide-flights?code=ATH").json()["trips"]
    assert c.get("/api/meta").json()["guides"]["ATH"] == "athens"
