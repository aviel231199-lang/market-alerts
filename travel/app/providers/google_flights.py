"""Google Flights through SerpApi (https://serpapi.com/google-flights-api).
A live price check that covers almost every airline, including El Al, Israir and Arkia.
The free SerpApi plan has a small monthly allowance, so it is used sparingly: one route per
user search (never for the deals page or background alerts), with a daily cap and a cache."""
import logging
import time
from datetime import date, datetime

import httpx

from ..airports import name_he
from ..models import Itinerary, Segment, Trip

log = logging.getLogger(__name__)
URL = "https://serpapi.com/search.json"
CACHE_SECONDS = 6 * 3600


def _dt(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%d %H:%M")


def _itinerary(option: dict, price: float, link: str) -> Itinerary | None:
    legs = option.get("flights") or []
    if not legs:
        return None
    segs = []
    for f in legs:
        code = (f.get("flight_number") or "").split(" ")[0] or (f.get("airline") or "")[:2]
        segs.append(Segment(origin=f["departure_airport"]["id"], destination=f["arrival_airport"]["id"],
                            depart=_dt(f["departure_airport"]["time"]), arrive=_dt(f["arrival_airport"]["time"]),
                            airline=code, flight_no=(f.get("flight_number") or "").replace(" ", "")))
    first, last = segs[0], segs[-1]
    return Itinerary(id=f"gf-{first.origin}{last.destination}{first.depart:%Y%m%d%H%M}{first.flight_no}", segments=segs,
                     price=price, provider="google_flights", booking_links=[link] if link else [])


def _options(body: dict) -> list[dict]:
    return [o for o in (body.get("best_flights") or []) + (body.get("other_flights") or []) if o.get("price")]


class GoogleFlights:
    name = "google_flights"

    def __init__(self, api_key: str, currency: str = "ILS", daily_limit: int = 8):
        self.key, self.currency, self.daily_limit = api_key, currency.upper(), daily_limit
        self.cache: dict[tuple, tuple[float, list[Trip]]] = {}
        self.usage = {"day": None, "calls": 0}

    def _allowed(self, calls: int) -> bool:
        today = date.today()
        if self.usage["day"] != today:
            self.usage.update(day=today, calls=0)
        if self.usage["calls"] + calls > self.daily_limit:
            log.info("google flights: daily limit reached")
            return False
        self.usage["calls"] += calls
        return True

    async def _get(self, params: dict) -> dict:
        params = {"engine": "google_flights", "currency": self.currency, "hl": "en", "gl": "il", "api_key": self.key, **params}
        async with httpx.AsyncClient(timeout=40) as c:
            r = await c.get(URL, params=params)
        r.raise_for_status()
        body = r.json()
        if body.get("error"):
            raise RuntimeError(body["error"])
        return body

    async def trips(self, origin: str, dest: str, out: date, back: date | None, adults: int = 1) -> list[Trip]:
        """Up to 3 live trips for one route and exact dates (round trip when `back` is given)."""
        key = (origin, dest, out, back, adults)
        hit = self.cache.get(key)
        if hit and time.time() - hit[0] < CACHE_SECONDS:
            return hit[1]
        if not self._allowed(2 if back else 1):
            return []
        try:
            params = {"departure_id": origin, "arrival_id": dest, "outbound_date": out.isoformat(), "adults": adults,
                      "type": 1 if back else 2, **({"return_date": back.isoformat()} if back else {})}
            body = await self._get(params)
            link = (body.get("search_metadata") or {}).get("google_flights_url", "")
            outs = sorted(_options(body), key=lambda o: o["price"])[:3]
            result: list[Trip] = []
            if not back:
                for o in outs:
                    it = _itinerary(o, float(o["price"]), link)
                    if it:
                        result.append(Trip(outbound=it, total_price=float(o["price"]), destination=dest, destination_name=name_he(dest)))
            elif outs and outs[0].get("departure_token"):
                # round trip: the cheapest outbound, then the return flights that go with it (prices are for the whole trip)
                ret = await self._get({**params, "departure_token": outs[0]["departure_token"]})
                backs = sorted(_options(ret), key=lambda o: o["price"])[:2]
                for b in backs:
                    o_it, b_it = _itinerary(outs[0], float(b["price"]), link), _itinerary(b, 0, link)
                    if o_it and b_it:
                        result.append(Trip(outbound=o_it, inbound=b_it, total_price=float(b["price"]),
                                           nights=(back - out).days, destination=dest, destination_name=name_he(dest)))
            self.cache[key] = (time.time(), result)
            return result
        except Exception as e:
            log.warning("google flights failed: %s", e)
            return []
