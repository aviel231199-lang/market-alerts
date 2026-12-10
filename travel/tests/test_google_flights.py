import asyncio
from datetime import date

from app.models import SearchQuery
from app.providers.google_flights import GoogleFlights
from app.providers.mock import MockProvider
from app.search import search


def leg(a, b, dep, arr, num):
    return {"departure_airport": {"id": a, "time": dep}, "arrival_airport": {"id": b, "time": arr},
            "airline": "El Al", "flight_number": num, "duration": 240}


OUT = {"search_metadata": {"google_flights_url": "https://www.google.com/travel/flights?x"},
       "best_flights": [{"flights": [leg("TLV", "FCO", "2027-05-05 06:00", "2027-05-05 09:15", "LY 381")], "price": 1450,
                         "departure_token": "tok"}],
       "other_flights": [{"flights": [leg("TLV", "FCO", "2027-05-05 11:00", "2027-05-05 14:10", "W6 2310")], "price": 1520,
                          "departure_token": "tok2"}]}
BACK = {"best_flights": [{"flights": [leg("FCO", "TLV", "2027-05-09 16:00", "2027-05-09 20:30", "LY 382")], "price": 1450}]}


def fake(calls):
    async def _get(params):
        calls.append(params)
        return BACK if "departure_token" in params else OUT
    return _get


def test_round_trip_and_cache_and_limit():
    calls = []
    gf = GoogleFlights("k", daily_limit=4)
    gf._get = fake(calls)
    trips = asyncio.run(gf.trips("TLV", "FCO", date(2027, 5, 5), date(2027, 5, 9)))
    assert len(trips) == 1 and trips[0].total_price == 1450 and trips[0].nights == 4
    t = trips[0]
    assert t.outbound.segments[0].airline == "LY" and t.inbound.segments[0].flight_no == "LY382"
    assert t.outbound.provider == "google_flights" and t.outbound.booking_links[0].startswith("https://www.google.com/travel")
    assert len(calls) == 2
    asyncio.run(gf.trips("TLV", "FCO", date(2027, 5, 5), date(2027, 5, 9)))
    assert len(calls) == 2  # cached
    asyncio.run(gf.trips("TLV", "ATH", date(2027, 5, 5), date(2027, 5, 9)))
    assert len(calls) == 4
    assert asyncio.run(gf.trips("TLV", "BUD", date(2027, 5, 5), None)) == []  # daily limit reached
    assert len(calls) == 4


def test_search_adds_live_trips():
    gf = GoogleFlights("k")
    gf._get = fake([])
    q = SearchQuery(destination=["FCO"], date_from=date(2027, 5, 5), date_to=date(2027, 5, 5), nights_min=4, nights_max=4, limit=30)
    trips = asyncio.run(search(MockProvider(), q, live=gf))
    assert any(t.outbound.provider == "google_flights" for t in trips)
