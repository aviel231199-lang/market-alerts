import asyncio
from datetime import date, timedelta

from app.ai import heuristic_parse
from app.alerts import check_alert
from app.learning import learn_from_choice
from app.models import AlertRule, SearchQuery
from app.packages import build_packages
from app.providers.mock import MockProvider
from app.search import search
from app.storage import Store

P = MockProvider()
SOON = date.today() + timedelta(days=10)


def run(c):
    return asyncio.run(c)


def q(**kw):
    base = dict(date_from=SOON, date_to=SOON + timedelta(days=14))
    base.update(kw)
    return SearchQuery(**base)


def test_round_trip_basic():
    trips = run(search(P, q(destination=["ATH"])))
    assert trips
    for t in trips:
        assert t.destination == "ATH"
        assert t.inbound and t.inbound.segments[0].depart > t.outbound.segments[-1].arrive
        assert 3 <= t.nights <= 7


def test_self_transfer_built_and_valid():
    trips = run(search(P, q(destination=["SEY"], date_to=SOON + timedelta(days=30))))
    st = [t.outbound for t in trips if t.outbound.self_transfer]
    assert st, "expected self-transfer itineraries to a destination without direct flights"
    for it in st:
        assert it.tickets == 2 and it.warnings
        gap = (it.segments[1].depart - it.segments[0].arrive).total_seconds() / 60
        assert gap >= 180


def test_filters():
    trips = run(search(P, q(destination=["europe"], max_stops=0, max_price=900, exclude_airlines=["FR"])))
    for t in trips:
        assert t.total_price <= 900
        assert t.outbound.stops == 0
        assert all(s.airline != "FR" for s in t.outbound.segments)


def test_sorting_cheapest():
    trips = run(search(P, q(destination=["anywhere"], sort="cheapest")))
    prices = [t.total_price for t in trips]
    assert prices == sorted(prices)


def test_one_way_and_weekends():
    ow = run(search(P, q(destination=["LCA"], nights_min=None, nights_max=None)))
    assert ow and all(t.inbound is None for t in ow)
    we = run(search(P, q(destination=["ATH"], weekends_only=True, nights_min=2, nights_max=3)))
    assert we and all(t.outbound.segments[0].depart.weekday() in (3, 4) for t in we)


def test_heuristic_parse_hebrew():
    today = date(2026, 12, 10)
    p = heuristic_parse('סופ"ש ביוון בפברואר עד 900 ש"ח לזוג', today)
    assert p.destination == ["greece"] and p.weekends_only and p.max_price == 900 and p.adults == 2
    assert p.date_from == date(2027, 2, 1) and p.date_to == date(2027, 2, 28)
    p = heuristic_parse("מזרח אירופה 4 לילות טיסה ישירה", today)
    assert p.destination == ["east_europe"] and p.nights_min == 4 and p.max_stops == 0
    assert heuristic_parse("רומא במאי", today).destination == ["FCO"]


def test_packages():
    t = run(search(P, q(destination=["BUD"])))[0]
    pk = build_packages(t, adults=2, trip_adults=1)
    assert pk and all(p.total > t.total_price * 2 for p in pk)


def test_alerts_target_and_dedupe(tmp_path):
    s = Store(str(tmp_path / "t.db"))
    rule = s.add_alert(AlertRule(name="x", query=q(destination=["ATH"]), target_price=100000))
    assert run(check_alert(P, s, rule)) is not None
    assert run(check_alert(P, s, rule)) is None  # same price -> no duplicate notification


def test_learning_raises_time_value(tmp_path):
    s = Store(str(tmp_path / "t.db"))
    prefs = learn_from_choice(s, {"price": 900, "duration_min": 240, "stops": 0, "self_transfer": False},
                              [{"price": 600, "duration_min": 420, "stops": 1, "self_transfer": True}])
    assert prefs["time_value"] > 30 and prefs["self_transfer_penalty"] > 90
