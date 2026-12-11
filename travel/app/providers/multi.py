"""Several flight sources searched in parallel; their trips are merged and the search engine
scores and sorts them together. A source that fails is skipped, so one outage never empties the results."""
import asyncio
import logging

from ..models import SearchQuery, Trip
from .base import FlightProvider

log = logging.getLogger(__name__)


class MultiProvider(FlightProvider):
    def __init__(self, providers: list[FlightProvider]):
        self.providers = providers
        self.name = "+".join(p.name for p in providers)
        self.status: dict[str, str] = {}  # per source: "ok (N)" or the last error, shown in /api/meta

    async def flights(self, origin, destination, day):
        for p in self.providers:
            try:
                its = await p.flights(origin, destination, day)
            except Exception as e:
                log.warning("%s flights failed: %s", p.name, e)
                continue
            if its:
                return its
        return []

    async def native_search(self, q: SearchQuery) -> list[Trip] | None:
        results = await asyncio.gather(*(p.native_search(q) for p in self.providers), return_exceptions=True)
        if all(r is None for r in results):
            return None
        trips: list[Trip] = []
        for p, r in zip(self.providers, results):
            if isinstance(r, Exception):
                log.warning("%s search failed: %s", p.name, r)
                self.status[p.name] = f"error: {type(r).__name__}: {str(r)[:200]}"
            else:
                self.status[p.name] = f"ok ({len(r or [])})"
                trips += r or []
        # the same flight from two sources: keep the cheaper one
        best: dict[tuple, Trip] = {}
        for t in trips:
            k = (t.outbound.segments[0].flight_no, t.outbound.segments[0].depart,
                 t.inbound.segments[0].depart if t.inbound else None)
            if k not in best or t.total_price < best[k].total_price:
                best[k] = t
        return list(best.values())
