"""Kiwi.com live flight search through Kiwi's official public MCP server (https://mcp.kiwi.com).
Free, no account or key. One tool, `search-flight`, over MCP's JSON-RPC (streamable HTTP).
It understands date ranges, nights at the destination, several destinations at once and
many filters, and returns up to ~15 itineraries per call with booking links and baggage info."""
import asyncio
import json
import logging
import time
from datetime import datetime

import httpx

from ..airports import expand, name_he
from ..models import Itinerary, SearchQuery, Segment, Trip
from .base import FlightProvider

log = logging.getLogger(__name__)
URL = "https://mcp.kiwi.com"
CACHE_SECONDS = 20 * 60
HEADERS = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
           "User-Agent": "Mozilla/5.0 (compatible; TravelDealsSite/1.0; MCP client)", "MCP-Protocol-Version": "2025-06-18"}


def _d(x) -> str:
    return x.strftime("%d/%m/%Y")


def _parse_rpc(text: str) -> dict:
    """The server answers as server-sent events ("data: {...}") or as plain JSON."""
    for line in text.splitlines():
        if line.startswith("data:"):
            return json.loads(line[5:].strip())
    return json.loads(text)


class KiwiMcpProvider(FlightProvider):
    name = "kiwi"

    def __init__(self, currency: str = "ILS"):
        self.currency = currency.upper()
        self.sem = asyncio.Semaphore(3)
        self.cache: dict[str, tuple[float, list[dict]]] = {}
        self._id = 0
        self.blocked_until = 0.0  # Kiwi refuses some cloud servers (HTTP 403); then the visitor's browser asks it instead

    @property
    def blocked(self) -> bool:
        return time.time() < self.blocked_until

    def browser_calls(self, q: SearchQuery) -> list[dict]:
        """The search-flight arguments the browser should send to Kiwi itself (only while the server is blocked)."""
        if not self.blocked:
            return []
        dests = expand(q.destination, exclude=set(q.origin))
        return [self._args(q, o, dests[i:i + 25]) for o in q.origin for i in range(0, len(dests), 25)][:4]

    def parse(self, itineraries: list[dict], q: SearchQuery) -> list[Trip]:
        out = []
        for x in itineraries[:200]:
            try:
                t = self._trip(x, q)
            except Exception:
                continue
            if t:
                out.append(t)
        return out

    async def _search(self, args: dict) -> list[dict]:
        key = json.dumps(args, sort_keys=True)
        hit = self.cache.get(key)
        if hit and time.time() - hit[0] < CACHE_SECONDS:
            return hit[1]
        self._id += 1
        body = {"jsonrpc": "2.0", "id": self._id, "method": "tools/call", "params": {"name": "search-flight", "arguments": args}}
        async with self.sem, httpx.AsyncClient(timeout=45) as c:
            r = await c.post(URL, json=body, headers=HEADERS)
        if r.status_code == 403:
            self.blocked_until = time.time() + 6 * 3600
            raise RuntimeError("HTTP 403: Kiwi refuses this server; the visitor's browser will search Kiwi instead")
        if r.status_code >= 400:
            raise RuntimeError(f"HTTP {r.status_code}: {r.text[:200]}")
        msg = _parse_rpc(r.text)
        if msg.get("error"):
            raise RuntimeError(msg["error"].get("message", "kiwi error"))
        res = msg.get("result") or {}
        data = res.get("structuredContent")
        if data is None and res.get("content"):
            data = json.loads(res["content"][0].get("text") or "{}")
        data = data or {}
        if res.get("isError") or data.get("error"):
            raise RuntimeError(str(data.get("error") or res.get("content"))[:300])
        its = data.get("itineraries") or []
        self.cache[key] = (time.time(), its)
        return its

    def _args(self, q: SearchQuery, origin: str, dests: list[str]) -> dict:
        a = {"flyFrom": origin, "flyTo": ",".join(dests), "departureDate": _d(q.date_from), "departureDateTo": _d(q.date_to),
             "adults": q.adults, "currency": self.currency, "sort": "price", "one_for_city": len(dests) > 4,
             "allow_self_transfer": q.allow_self_transfer, "max_sector_stopovers": q.max_stops}
        if q.nights_min is not None:
            a["nights_in_dst_from"] = q.nights_min
            a["nights_in_dst_to"] = q.nights_max or q.nights_min
        if q.weekends_only:
            a["fly_days"], a["ret_fly_days"] = "4,5", "6,0"
        if q.max_price:
            a["price_to"] = int(q.max_price)
        if q.max_duration_hours:
            a["max_fly_duration"] = q.max_duration_hours
        if q.exclude_airlines:
            a["exclude_airlines"] = ",".join(q.exclude_airlines)[:200]
        return a

    def _leg(self, leg: dict, price: float, link: str, baggage: dict) -> Itinerary | None:
        segs = []
        for s in leg.get("segments") or []:
            segs.append(Segment(origin=s["from"], destination=s["to"], depart=datetime.fromisoformat(s["departureTime"][:19]),
                                arrive=datetime.fromisoformat(s["arrivalTime"][:19]), airline=s.get("carrier") or "",
                                flight_no=s.get("flightNumber") or ""))
        if not segs:
            return None
        warns = []
        carriers = {s.airline for s in segs}
        if len(segs) > 1 and len(carriers) > 1:
            warns.append("קונקשן בין חברות שונות: ייתכן שאלו כרטיסים נפרדים (עם ההגנה של Kiwi.com)")
        if price and not (baggage.get("cabinBag") or baggage.get("checkedBag")):
            warns.append("המחיר כולל רק תיק קטן מתחת למושב")
        first = segs[0]
        return Itinerary(id=f"kw-{first.origin}{segs[-1].destination}{first.depart:%Y%m%d%H%M}{first.flight_no}", segments=segs,
                         price=price, currency=self.currency, provider=self.name, booking_links=[link] if link else [],
                         warnings=warns, declared_stops=leg.get("stops"))

    def _trip(self, x: dict, q: SearchQuery) -> Trip | None:
        price, link, bag = float(x.get("price") or 0), x.get("bookingUrl") or "", x.get("baggage") or {}
        out = self._leg(x.get("outbound") or {}, price, link, bag)
        if not out:
            return None
        inbound, nights = None, None
        if x.get("inbound"):
            inbound = self._leg(x["inbound"], 0, link, {})
            if not inbound:
                return None
            nights = (inbound.segments[0].depart.date() - out.segments[-1].arrive.date()).days
        dest = out.segments[-1].destination
        city = ((x.get("outbound") or {}).get("segments") or [{}])[-1].get("toCity") or dest
        return Trip(outbound=out, inbound=inbound, total_price=price, nights=nights, destination=dest,
                    destination_name=name_he(dest) if name_he(dest) != dest else city)

    async def flights(self, origin, destination, day) -> list[Itinerary]:
        q = SearchQuery(destination=[destination], origin=[origin], date_from=day, date_to=day, nights_min=None)
        its = await self._search(self._args(q, origin, [destination]))
        return [t.outbound for t in (self._trip(x, q) for x in its if not x.get("inbound")) if t]

    async def native_search(self, q: SearchQuery) -> list[Trip] | None:
        dests = expand(q.destination, exclude=set(q.origin))
        if not dests or self.blocked:
            return []
        chunks = [dests[i:i + 25] for i in range(0, len(dests), 25)]  # the server takes up to 100 characters per field
        calls = [self._search(self._args(q, o, ch)) for o in q.origin for ch in chunks]
        results = await asyncio.gather(*calls, return_exceptions=True)
        trips, errors = [], []
        for res in results:
            if isinstance(res, Exception):
                log.warning("kiwi search failed: %s", res)
                errors.append(res)
                continue
            trips += [t for t in (self._trip(x, q) for x in res) if t]
        if errors and not trips:
            raise errors[0]  # every call failed: let the caller report it
        return trips
