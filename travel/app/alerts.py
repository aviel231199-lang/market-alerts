"""Deal detection: run saved searches periodically, keep price history,
and notify when a price hits the target or drops well below the usual median."""
import logging

from .airports import name_he
from .models import AlertRule, Trip
from .providers.base import FlightProvider
from .search import search
from .storage import Store

log = logging.getLogger(__name__)


def route_key(t: Trip) -> str:
    return f"{t.outbound.origin}-{t.destination}-{t.nights or 0}n"


def format_trip(t: Trip, reason: str = "") -> str:
    o, i = t.outbound, t.inbound
    via = ", ".join(name_he(s.destination) for s in o.segments[:-1])
    lines = [f"✈️ {name_he(o.origin)} ← {t.destination_name}" + (f" (דרך {via})" if via else ""),
             f"💰 {t.total_price:,.0f} ₪" + (f" | {t.nights} לילות" if t.nights else " | כיוון אחד"),
             f"🛫 יציאה: {o.segments[0].depart:%d/%m %H:%M} ({', '.join(sorted({s.airline for s in o.segments}))})"]
    if i:
        lines.append(f"🛬 חזרה: {i.segments[0].depart:%d/%m %H:%M}")
    if o.self_transfer or (i and i.self_transfer):
        lines.append("⚠️ כולל קונקשן עצמאי (כרטיסים נפרדים)")
    if reason:
        lines.insert(0, f"🔥 {reason}")
    if o.booking_links:
        lines.append(o.booking_links[0])
    return "\n".join(lines)


async def check_alert(provider: FlightProvider, store: Store, rule: AlertRule, prefs: dict | None = None) -> tuple[Trip, str] | None:
    q = rule.query.model_copy(update={"sort": "cheapest", "limit": 10})
    trips = await search(provider, q, prefs)
    if not trips:
        return None
    medians = {}
    for t in trips:
        k = route_key(t)
        medians[k] = store.median_price(k)
        store.record_price(k, t.outbound.segments[0].depart.date().isoformat(), t.nights, t.total_price)
    best = trips[0]
    reason = ""
    if rule.target_price and best.total_price <= rule.target_price:
        reason = f"מתחת למחיר היעד שלך ({rule.target_price:,.0f} ₪)"
    else:
        med = medians.get(route_key(best))
        if med and best.total_price <= med * (1 - rule.drop_pct / 100):
            reason = f"{100 * (1 - best.total_price / med):.0f}% מתחת למחיר הרגיל (~{med:,.0f} ₪)"
    if not reason:
        return None
    last = store.last_alert_price(rule.id)
    if last and best.total_price >= last * 0.97:
        return None  # already notified about this (or a better) price
    store.mark_alerted(rule.id, best.total_price)
    return best, reason
