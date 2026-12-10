"""Kiwi.com Tequila API — native flexible search incl. virtual interlining (self-transfer).
Docs: https://tequila.kiwi.com/portal/docs/tequila_api/search_api
Note: Tequila access requires an approved partner account."""
import logging
from datetime import date, datetime

import httpx

from ..airports import expand, name_he
from ..models import Itinerary, SearchQuery, Segment, Trip
from .base import FlightProvider

log = logging.getLogger(__name__)
URL = "https://api.tequila.kiwi.com/v2/search"


def _dt(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "").split(".")[0])


class KiwiProvider(FlightProvider):
    name = "kiwi"

    def __init__(self, api_key: str, currency: str = "ILS"):
        self.api_key = api_key
        self.currency = currency

    async def _get(self, params: dict) -> list[dict]:
        async with httpx.AsyncClient(timeout=40) as c:
            r = await c.get(URL, params=params, headers={"apikey": self.api_key})
            r.raise_for_status()
            return r.json().get("data", [])

    def _itin(self, legs: list[dict], price: float, link: str, vi: bool) -> Itinerary:
        segs = [Segment(origin=l["flyFrom"], destination=l["flyTo"], depart=_dt(l["local_departure"]),
                        arrive=_dt(l["local_arrival"]), airline=l.get("airline", ""),
                        flight_no=f"{l.get('airline', '')}{l.get('flight_no', '')}") for l in legs]
        return Itinerary(id="kiwi-" + "-".join(str(l.get("id", "")) for l in legs), segments=segs, price=price,
                         currency=self.currency, self_transfer=vi, booking_links=[link], provider=self.name)

    async def flights(self, origin: str, destination: str, day: date) -> list[Itinerary]:
        d = day.strftime("%d/%m/%Y")
        data = await self._get({"fly_from": origin, "fly_to": destination, "date_from": d, "date_to": d,
                                "flight_type": "oneway", "curr": self.currency, "limit": 20, "max_stopovers": 2})
        return [self._itin(x["route"], x["price"], x.get("deep_link", ""), x.get("virtual_interlining", False)) for x in data]

    async def native_search(self, q: SearchQuery) -> list[Trip] | None:
        dests = expand(q.destination, exclude=set(q.origin))
        params = {
            "fly_from": ",".join(q.origin),
            "fly_to": ",".join(dests),
            "date_from": q.date_from.strftime("%d/%m/%Y"),
            "date_to": q.date_to.strftime("%d/%m/%Y"),
            "curr": self.currency,
            "max_stopovers": q.max_stops,
            "adults": q.adults,
            "limit": min(q.limit * 3, 200),
            "sort": "price",
            "one_for_city": 1 if len(dests) > 3 else 0,
        }
        if q.nights_min is not None:
            params.update(flight_type="round", nights_in_dst_from=q.nights_min, nights_in_dst_to=q.nights_max or q.nights_min)
        else:
            params["flight_type"] = "oneway"
        if q.max_price:
            params["price_to"] = int(q.max_price)
        if q.exclude_airlines:
            params.update(select_airlines=",".join(q.exclude_airlines), select_airlines_exclude="true")
        if q.max_duration_hours:
            params["max_fly_duration"] = q.max_duration_hours
        if not q.allow_self_transfer:
            params["vehicle_type"] = "aircraft"
        try:
            data = await self._get(params)
        except httpx.HTTPError as e:
            log.warning("Kiwi search failed: %s", e)
            return None
        trips = []
        for x in data:
            out = [l for l in x["route"] if not l.get("return")]
            back = [l for l in x["route"] if l.get("return")]
            vi = x.get("virtual_interlining", False)
            outbound = self._itin(out, x["price"], x.get("deep_link", ""), vi)
            inbound = self._itin(back, 0, x.get("deep_link", ""), vi) if back else None
            trips.append(Trip(outbound=outbound, inbound=inbound, total_price=x["price"] * q.adults,
                              nights=x.get("nightsInDest"), destination=x["flyTo"], destination_name=name_he(x["flyTo"])))
        return trips
