"""Travelpayouts / Aviasales Data API v3 (free with a Travelpayouts account).
Endpoint: GET https://api.travelpayouts.com/aviasales/v3/prices_for_dates
Prices come from the Aviasales cache (searches made by users in recent days), so they
are great for finding deals and trends but must be confirmed on the booking page."""
import asyncio
import logging
from datetime import date, datetime, timedelta

import httpx

from ..airports import expand, name_he
from ..models import Itinerary, SearchQuery, Segment, Trip
from .base import FlightProvider

log = logging.getLogger(__name__)
URL = "https://api.travelpayouts.com/aviasales/v3/prices_for_dates"
SITE = "https://www.aviasales.com"


def _dt(s: str | None) -> datetime | None:
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).replace(tzinfo=None)
    except ValueError:
        return None


def _months(a: date, b: date) -> list[str]:
    out, cur = [], date(a.year, a.month, 1)
    while cur <= b:
        out.append(cur.strftime("%Y-%m"))
        cur = date(cur.year + (cur.month == 12), cur.month % 12 + 1, 1)
    return out


class TravelpayoutsProvider(FlightProvider):
    name = "travelpayouts"

    def __init__(self, token: str, marker: str | None = None, currency: str = "ILS", client: httpx.AsyncClient | None = None):
        self.token = token
        self.marker = marker
        self.currency = currency.lower()
        self.client = client
        self.sem = asyncio.Semaphore(6)

    async def _get(self, params: dict) -> list[dict]:
        params = {**params, "currency": self.currency, "sorting": "price", "limit": 1000, "token": self.token}
        async with self.sem:
            if self.client:
                r = await self.client.get(URL, params=params)
            else:
                async with httpx.AsyncClient(timeout=30) as c:
                    r = await c.get(URL, params=params)
        r.raise_for_status()
        body = r.json()
        if not body.get("success", True):
            log.warning("travelpayouts error: %s", body.get("error"))
            return []
        return body.get("data") or []

    def _link(self, x: dict) -> str:
        link = x.get("link") or ""
        url = link if link.startswith("http") else SITE + link
        if self.marker and url:
            url += ("&" if "?" in url else "?") + f"marker={self.marker}"
        return url

    def _leg(self, x: dict, back: bool) -> Itinerary | None:
        dep = _dt(x.get("return_at") if back else x.get("departure_at"))
        if not dep:
            return None
        o = x.get("destination") if back else x.get("origin")
        d = x.get("origin") if back else x.get("destination")
        mins = x.get("duration_back" if back else "duration_to") or x.get("duration") or 0
        airline = x.get("airline", "")
        seg = Segment(origin=o, destination=d, depart=dep, arrive=dep + timedelta(minutes=int(mins)),
                      airline=airline, flight_no=f"{airline}{x.get('flight_number', '')}")
        return Itinerary(id=f"tp-{o}{d}{dep:%Y%m%d%H%M}{airline}", segments=[seg], price=0 if back else float(x["price"]),
                         currency=self.currency.upper(), provider=self.name, booking_links=[self._link(x)],
                         declared_stops=int(x.get("return_transfers" if back else "transfers") or 0))

    async def flights(self, origin: str, destination: str, day: date) -> list[Itinerary]:
        data = await self._get({"origin": origin, "destination": destination,
                                "departure_at": day.isoformat(), "one_way": "true"})
        out = []
        for x in data:
            it = self._leg(x, back=False)
            if it:
                out.append(it)
        return out

    async def native_search(self, q: SearchQuery) -> list[Trip] | None:
        dests = expand(q.destination, exclude=set(q.origin))
        one_way = q.nights_min is None
        params = []
        for o in q.origin:
            for d in dests:
                for m in _months(q.date_from, q.date_to):
                    p = {"origin": o, "destination": d, "departure_at": m, "one_way": str(one_way).lower()}
                    if q.max_stops == 0:
                        p["direct"] = "true"
                    params.append(p)
        results = await asyncio.gather(*(self._get(p) for p in params), return_exceptions=True)
        trips: list[Trip] = []
        for res in results:
            if isinstance(res, Exception):
                log.warning("travelpayouts request failed: %s", res)
                continue
            for x in res:
                out = self._leg(x, back=False)
                if not out or not (q.date_from <= out.segments[0].depart.date() <= q.date_to):
                    continue
                if out.stops > q.max_stops:
                    continue
                if q.exclude_airlines and x.get("airline") in q.exclude_airlines:
                    continue
                inbound, nights = None, None
                if not one_way:
                    inbound = self._leg(x, back=True)
                    if not inbound:
                        continue
                    nights = (inbound.segments[0].depart.date() - out.segments[0].depart.date()).days
                    if not (q.nights_min <= nights <= (q.nights_max or q.nights_min)) or inbound.stops > q.max_stops:
                        continue
                    if q.weekends_only and (out.segments[0].depart.weekday() not in (3, 4) or inbound.segments[0].depart.weekday() not in (5, 6, 0)):
                        continue
                dest = x.get("destination")
                trips.append(Trip(outbound=out, inbound=inbound, total_price=float(x["price"]) * q.adults, nights=nights,
                                  destination=dest, destination_name=name_he(dest)))
        return trips
