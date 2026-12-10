import asyncio
from datetime import date

import httpx

from app.models import SearchQuery
from app.providers.travelpayouts import TravelpayoutsProvider

ROWS = [
    {"origin": "TLV", "destination": "ATH", "price": 420, "airline": "W6", "flight_number": "2301",
     "departure_at": "2027-02-04T06:10:00+02:00", "return_at": "2027-02-07T20:00:00+02:00",
     "transfers": 0, "return_transfers": 0, "duration_to": 120, "duration_back": 125,
     "link": "/search/TLV0402ATH07021?t=W6"},
    {"origin": "TLV", "destination": "ATH", "price": 300, "airline": "A3", "flight_number": "931",
     "departure_at": "2027-02-10T06:10:00+02:00", "return_at": "2027-02-25T20:00:00+02:00",  # 15 nights
     "transfers": 0, "return_transfers": 0, "duration_to": 120, "duration_back": 125, "link": "/x"},
    {"origin": "TLV", "destination": "ATH", "price": 250, "airline": "TK", "flight_number": "1",
     "departure_at": "2027-02-11T06:10:00+02:00", "return_at": "2027-02-15T20:00:00+02:00",
     "transfers": 1, "return_transfers": 1, "duration_to": 400, "duration_back": 400, "link": "/y"},
]
seen = []


def handler(req: httpx.Request) -> httpx.Response:
    seen.append(dict(req.url.params))
    return httpx.Response(200, json={"success": True, "data": ROWS if req.url.params.get("destination") == "ATH" else [], "currency": "ils"})


def test_travelpayouts_round_trip_parsing():
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    p = TravelpayoutsProvider("tok", marker="12345", client=client)
    q = SearchQuery(destination=["ATH"], date_from=date(2027, 2, 1), date_to=date(2027, 2, 28), nights_min=3, nights_max=7, max_stops=0, adults=2)
    trips = asyncio.run(p.native_search(q))
    assert len(trips) == 1  # 15-night trip and 1-stop trip filtered out
    t = trips[0]
    assert t.total_price == 840 and t.nights == 3 and t.outbound.stops == 0
    assert t.outbound.booking_links[0] == "https://www.aviasales.com/search/TLV0402ATH07021?t=W6&marker=12345"
    assert t.inbound.segments[0].origin == "ATH"
    assert seen[-1]["departure_at"] == "2027-02" and seen[-1]["direct"] == "true" and seen[-1]["token"] == "tok"
