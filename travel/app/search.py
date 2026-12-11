"""Flexible search engine: date windows, multi-destination / "anywhere",
self-transfer connections built from separate tickets, and preference-aware ranking."""
from datetime import date, timedelta

from .airports import HUBS, expand, name_he
from .config import settings
from .models import Itinerary, SearchQuery, Trip
from .providers.base import FlightProvider

MAX_WINDOW_DAYS = 62

DEFAULT_PREFS = {"time_value": 30.0, "stop_penalty": 50.0, "self_transfer_penalty": 90.0, "disliked_airlines": []}


class _Cache:
    def __init__(self, provider: FlightProvider):
        self.p = provider
        self.d: dict[tuple, list[Itinerary]] = {}

    async def get(self, a: str, b: str, day: date) -> list[Itinerary]:
        k = (a, b, day)
        if k not in self.d:
            self.d[k] = await self.p.flights(a, b, day) if a != b else []
        return self.d[k]


def score(it_or_trip, prefs: dict) -> float:
    its = [it_or_trip] if isinstance(it_or_trip, Itinerary) else [x for x in (it_or_trip.outbound, it_or_trip.inbound) if x]
    price = it_or_trip.price if isinstance(it_or_trip, Itinerary) else it_or_trip.total_price
    s = price
    for it in its:
        s += prefs["time_value"] * it.duration_min / 60
        s += prefs["stop_penalty"] * it.stops
        if it.self_transfer:
            s += prefs["self_transfer_penalty"]
        if any(seg.airline in prefs.get("disliked_airlines", []) for seg in it.segments):
            s += 150
    return round(s, 1)


def _ok(it: Itinerary, q: SearchQuery) -> bool:
    if it.stops > q.max_stops:
        return False
    if q.exclude_airlines and any(s.airline in q.exclude_airlines for s in it.segments):
        return False
    if q.max_duration_hours and it.duration_min > q.max_duration_hours * 60:
        return False
    return True


async def one_way(cache: _Cache, a: str, b: str, day: date, q: SearchQuery, hubs: list[str]) -> list[Itinerary]:
    k = ("ow", a, b, day)
    if k not in cache.d:
        cache.d[k] = await _one_way(cache, a, b, day, q, hubs)
    return cache.d[k]


async def _one_way(cache: _Cache, a: str, b: str, day: date, q: SearchQuery, hubs: list[str]) -> list[Itinerary]:
    opts = [it for it in await cache.get(a, b, day) if _ok(it, q)]
    if q.allow_self_transfer and q.max_stops >= 1:
        best_single = min((o.price for o in opts), default=float("inf"))
        cands = []
        for hub in hubs:
            if hub in (a, b):
                continue
            first = [x for x in await cache.get(a, hub, day) if x.stops == 0]
            if not first:
                continue
            second = [x for x in await cache.get(hub, b, day) + await cache.get(hub, b, day + timedelta(days=1)) if x.stops == 0]
            for f in first:
                for s in second:
                    if f.price + s.price >= best_single * 0.92:
                        continue
                    gap = (s.segments[0].depart - f.segments[-1].arrive).total_seconds() / 60
                    if settings.min_self_transfer_min <= gap <= settings.max_self_transfer_min:
                        cands.append((f.price + s.price, gap, hub, f, s))
        cands.sort(key=lambda c: c[0])
        combos = []
        for price, gap, hub, f, s in cands[:4]:
            warnings = ["כרטיסים נפרדים: אם הטיסה הראשונה מתעכבת, הטיסה השנייה לא מוגנת",
                        f"זמן החלפה ב{name_he(hub)}: {int(gap // 60)} ש' {int(gap % 60)} ד' — צריך לאסוף מזוודה ולעבור ביקורת מחדש"]
            if gap >= 8 * 60:
                warnings.append(f"עצירה ארוכה — אפשר לצאת לסיור ב{name_he(hub)}")
            combos.append(Itinerary(
                id=f"st-{f.id}-{s.id}", segments=f.segments + s.segments, price=price,
                self_transfer=True, tickets=2, provider=f.provider,
                booking_links=f.booking_links + s.booking_links, warnings=warnings))
        combos.sort(key=lambda x: x.price)
        # keep self-transfers only if they actually save money
        opts += [c for c in combos if _ok(c, q)]
    return opts


def _days(q: SearchQuery) -> list[date]:
    end = min(q.date_to, q.date_from + timedelta(days=MAX_WINDOW_DAYS))
    days = [q.date_from + timedelta(days=i) for i in range((end - q.date_from).days + 1)]
    if q.weekends_only:
        days = [d for d in days if d.weekday() in (3, 4)]  # Thu / Fri
    return [d for d in days if d >= date.today()]


async def search(provider: FlightProvider, q: SearchQuery, prefs: dict | None = None, live=None) -> list[Trip]:
    """live: an optional GoogleFlights checker; when given, one route of this search is also priced live there."""
    prefs = {**DEFAULT_PREFS, **(prefs or {})}
    trips = await provider.native_search(q)
    if trips is None:
        trips = await _build(provider, q, prefs)
    if live:
        trips = trips + await _live_check(live, q, trips, prefs)
    return rank(trips, q, prefs)


def dedupe(trips: list[Trip]) -> list[Trip]:
    """The same flights found by two sources: keep the cheaper copy."""
    best: dict[tuple, Trip] = {}
    for t in trips:
        k = (t.outbound.segments[0].flight_no, t.outbound.segments[0].depart, t.inbound.segments[0].depart if t.inbound else None)
        if k not in best or t.total_price < best[k].total_price:
            best[k] = t
    return list(best.values())


def rank(trips: list[Trip], q: SearchQuery, prefs: dict | None = None) -> list[Trip]:
    prefs = {**DEFAULT_PREFS, **(prefs or {})}
    for t in trips:
        t.score = score(t, prefs)
        t.outbound.score = score(t.outbound, prefs)
        if t.inbound:
            t.inbound.score = score(t.inbound, prefs)
    if q.max_price:
        trips = [t for t in trips if t.total_price <= q.max_price]
    key = {"cheapest": lambda t: t.total_price,
           "fastest": lambda t: t.outbound.duration_min + (t.inbound.duration_min if t.inbound else 0)}.get(q.sort, lambda t: t.score)
    trips.sort(key=key)
    return trips[: q.limit]


async def _live_check(live, q: SearchQuery, trips: list[Trip], prefs: dict) -> list[Trip]:
    """Price the most promising route live (or the asked route, when the cached data found nothing)."""
    if trips:
        best = min(trips, key=lambda t: score(t, prefs))
        origin, dest = best.outbound.origin, best.outbound.destination
        out = best.outbound.segments[0].depart.date()
        back = best.inbound.segments[0].depart.date() if best.inbound else None
    else:
        dests = expand(q.destination, exclude=set(q.origin))
        if not dests or len(dests) > 3:
            return []
        origin, dest, out = q.origin[0], dests[0], q.date_from
        back = out + timedelta(days=q.nights_min) if q.nights_min else None
    found = await live.trips(origin, dest, out, back, q.adults)
    seen = {(t.outbound.segments[0].flight_no, t.outbound.segments[0].depart, round(t.total_price)) for t in trips}
    return [t for t in found if (t.outbound.segments[0].flight_no, t.outbound.segments[0].depart, round(t.total_price)) not in seen]


async def _build(provider: FlightProvider, q: SearchQuery, prefs: dict) -> list[Trip]:
    cache = _Cache(provider)
    dests = expand(q.destination, exclude=set(q.origin))
    hubs = HUBS if len(dests) <= 8 else HUBS[:6]
    days = _days(q)
    trips: list[Trip] = []
    for origin in q.origin:
        for dest in dests:
            per_dest: list[Trip] = []
            for d in days:
                outs = sorted(await one_way(cache, origin, dest, d, q, hubs), key=lambda i: score(i, prefs))[:3]
                if not outs:
                    continue
                if q.nights_min is None:
                    per_dest += [Trip(outbound=o, total_price=o.price * q.adults, destination=dest, destination_name=name_he(dest)) for o in outs]
                    continue
                for n in range(q.nights_min, (q.nights_max or q.nights_min) + 1):
                    back_day = d + timedelta(days=n)
                    if q.weekends_only and back_day.weekday() not in (5, 6, 0):
                        continue
                    backs = sorted(await one_way(cache, dest, origin, back_day, q, hubs), key=lambda i: score(i, prefs))[:3]
                    for o in outs[:2]:
                        for b in backs[:2]:
                            if b.segments[0].depart <= o.segments[-1].arrive:
                                continue
                            per_dest.append(Trip(outbound=o, inbound=b, total_price=(o.price + b.price) * q.adults,
                                                 nights=n, destination=dest, destination_name=name_he(dest)))
            per_dest.sort(key=lambda t: score(t, prefs))
            # diversity: at most 4 trips per destination when searching widely
            trips += per_dest[: (4 if len(dests) > 1 else q.limit)]
    return trips
