"""Last-minute deals: flights leaving in the next days whose price fell under the usual price.

Airlines don't publish "empty seats", but when a flight isn't filling up its fare drops close to departure.
We compare each destination's price in the next `days` with its usual price (median fare 3 weeks to 3 months
out) and flag the drops.
"""
import asyncio
from datetime import date, timedelta
from statistics import median

from .models import SearchQuery, Trip
from .search import search

DROP_ALERT_PCT = 25  # Telegram subscribers get a message when a fare is this far under the usual price


def query(days: int = 14, max_price: float | None = None) -> SearchQuery:
    t = date.today()
    return SearchQuery(destination=["anywhere"], date_from=t + timedelta(days=1), date_to=t + timedelta(days=max(2, days)),
                       nights_min=2, nights_max=7, max_price=max_price, sort="cheapest", limit=80)


def _baseline_query() -> SearchQuery:
    t = date.today()
    return SearchQuery(destination=["anywhere"], date_from=t + timedelta(days=21), date_to=t + timedelta(days=90),
                       nights_min=2, nights_max=7, sort="cheapest", limit=300)


def usual_prices(trips: list[Trip]) -> dict[str, float]:
    by: dict[str, list[float]] = {}
    for t in trips:
        by.setdefault(t.destination, []).append(t.total_price)
    return {d: round(median(p)) for d, p in by.items()}


def drop_pct(trip: Trip, usual: dict[str, float]) -> int:
    u = usual.get(trip.destination)
    return round((u - trip.total_price) / u * 100) if u and trip.total_price < u else 0


async def last_minute(provider, prefs: dict, days: int = 14, max_price: float | None = None):
    """Returns (query, trips sorted cheapest first, usual price per destination)."""
    q = query(days, max_price)
    now, later = await asyncio.gather(search(provider, q, prefs), search(provider, _baseline_query(), prefs),
                                      return_exceptions=True)
    if isinstance(now, Exception):
        raise now
    usual = usual_prices(later) if not isinstance(later, Exception) else {}
    return q, now, usual


def key(t: Trip) -> str:
    return f"{t.destination}|{t.outbound.segments[0].depart:%Y-%m-%d}|{round(t.total_price)}"
