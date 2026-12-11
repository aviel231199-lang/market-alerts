import asyncio
import json
from datetime import date
from pathlib import Path

import httpx

from app.models import SearchQuery
from app.providers import kiwi_mcp
from app.providers.google_flights import GoogleHotels
from app.providers.kiwi_mcp import KiwiMcpProvider
from app.providers.mock import MockProvider
from app.providers.multi import MultiProvider

FIX = json.loads((Path(__file__).parent / "fixtures" / "kiwi_search.json").read_text())


def mock_http(monkeypatch, module, handler):
    real = httpx.AsyncClient
    monkeypatch.setattr(module.httpx, "AsyncClient", lambda **kw: real(transport=httpx.MockTransport(handler), **kw))


def test_kiwi_parses_real_response_and_sends_filters(monkeypatch):
    sent = []

    def handler(req):
        sent.append(json.loads(req.content))
        return httpx.Response(200, text="event: message\ndata: " + json.dumps(FIX) + "\n\n",
                              headers={"content-type": "text/event-stream"})
    mock_http(monkeypatch, kiwi_mcp, handler)
    q = SearchQuery(destination=["greece"], date_from=date(2027, 2, 1), date_to=date(2027, 2, 28), nights_min=2, nights_max=3,
                    weekends_only=True, max_price=900, exclude_airlines=["FR"])
    k = KiwiMcpProvider("ILS")
    trips = asyncio.run(k.native_search(q))
    assert len(trips) == 3
    t = trips[0]
    assert t.total_price == 442 and t.destination == "ATH" and t.destination_name == "אתונה" and t.nights == 3
    assert t.outbound.provider == "kiwi" and t.outbound.booking_links[0].startswith("https://kiwi.com/")
    assert t.inbound.segments[0].origin == "ATH" and t.outbound.segments[0].airline == "A3"
    args = sent[0]["params"]["arguments"]
    assert args["flyFrom"] == "TLV" and "ATH" in args["flyTo"] and args["departureDate"] == "01/02/2027"
    assert args["nights_in_dst_from"] == 2 and args["fly_days"] == "4,5" and args["price_to"] == 900
    assert args["exclude_airlines"] == "FR" and args["currency"] == "ILS"
    asyncio.run(k.native_search(q))
    assert len(sent) == 1  # cached


def test_multi_merges_and_survives_a_failing_source():
    class Broken(MockProvider):
        name = "broken"

        async def native_search(self, q):
            raise RuntimeError("down")

    class Fixed(MockProvider):
        name = "fixed"

        async def native_search(self, q):
            return await KiwiMcpProvider()._parse_for_test(q)

    async def parsed(self, q):
        return [t for t in (self._trip(x, q) for x in FIX["result"]["structuredContent"]["itineraries"]) if t]
    KiwiMcpProvider._parse_for_test = parsed
    q = SearchQuery(destination=["ATH"], date_from=date(2027, 2, 1), date_to=date(2027, 2, 28), nights_min=2, nights_max=3)
    m = MultiProvider([Broken(), Fixed(), Fixed()])
    trips = asyncio.run(m.native_search(q))
    assert len(trips) == 3  # duplicates from the two identical sources are merged
    assert m.name == "broken+fixed+fixed"


def test_google_hotels(monkeypatch):
    from app.providers import google_flights

    def handler(req):
        assert req.url.params["engine"] == "google_hotels"
        return httpx.Response(200, json={"properties": [
            {"name": "Athens Center Hotel", "extracted_hotel_class": 3, "overall_rating": 4.3,
             "rate_per_night": {"extracted_lowest": 310}, "link": "https://example.com/h"},
            {"name": "No price"}]})
    mock_http(monkeypatch, google_flights, handler)
    h = asyncio.run(GoogleHotels("k").hotels("Athens", "אתונה", date(2027, 2, 5), date(2027, 2, 8)))
    assert len(h) == 1 and h[0].price_per_night == 310 and h[0].rating == 8.6 and h[0].stars == 3 and not h[0].estimate


def test_merge_endpoint_and_browser_calls(tmp_path, monkeypatch):
    monkeypatch.setenv("KIWI_LIVE", "true")
    from tests.test_accounts import make_client
    c = make_client(tmp_path, monkeypatch)
    import app.main as m
    assert m.KIWI is not None
    q = {"destination": ["greece"], "date_from": "2027-02-01", "date_to": "2027-02-28", "nights_min": 2, "nights_max": 3}
    assert m.kiwi_calls(m.SearchQuery(**q)) == []  # the server can reach Kiwi: nothing for the browser to do
    m.KIWI.blocked_until = 1e12
    calls = m.kiwi_calls(m.SearchQuery(**q))
    assert calls and calls[0]["flyFrom"] == "TLV" and "ATH" in calls[0]["flyTo"]
    its = FIX["result"]["structuredContent"]["itineraries"]
    r = c.post("/api/kiwi/merge", json={"query": q, "trips": [], "itineraries": its + its}).json()
    assert r["added"] == 3 and len(r["trips"]) == 3  # duplicates removed
    r2 = c.post("/api/kiwi/merge", json={"query": q, "trips": r["trips"], "itineraries": its, "deals": True}).json()
    assert len(r2["trips"]) == 1 and r2["added"] == 0  # deals: one per destination, nothing new
    monkeypatch.setenv("KIWI_LIVE", "false")
