"""Deterministic demo data so the whole system works without API keys.
Prices depend on distance, destination demand, weekday and season, and are
stable for the same (route, day) so alerts and price history behave realistically."""
import hashlib
import math
from functools import lru_cache
from datetime import date, datetime, timedelta


def _hrs(h: float) -> timedelta:
    return timedelta(minutes=5 * round(h * 12))

from ..airports import AIRPORTS, HUBS
from ..models import Itinerary, Segment
from .base import FlightProvider

LOW_COST = ["W6", "FR", "U2", "6H", "IZ"]  # Wizz, Ryanair, easyJet, Israir, Arkia
FULL = ["LY", "A3", "TK", "LH", "OS", "EK", "EY", "AZ"]
HUB_CARRIER = {"IST": "TK", "ATH": "A3", "VIE": "OS", "MUC": "LH", "DXB": "EK", "AUH": "EY", "FCO": "AZ"}


@lru_cache(maxsize=200_000)
def _rand(*parts) -> float:
    h = hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()
    return int(h[:8], 16) / 0xFFFFFFFF


@lru_cache(maxsize=None)
def distance_km(a: str, b: str) -> float:
    pa, pb = AIRPORTS[a], AIRPORTS[b]
    lat1, lon1, lat2, lon2 = map(math.radians, (pa["lat"], pa["lon"], pb["lat"], pb["lon"]))
    d = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(d))


@lru_cache(maxsize=None)
def has_direct(a: str, b: str) -> bool:
    if a == b:
        return False
    d = distance_km(a, b)
    if "TLV" in (a, b):
        return d < 9500 and "SEY" not in (a, b) and "HKT" not in (a, b)
    if a in HUBS or b in HUBS:
        return d < 7000 or _rand("route", min(a, b), max(a, b)) < 0.4
    return d < 2500 and _rand("route", min(a, b), max(a, b)) < 0.5


def _season(day: date) -> float:
    m = day.month
    if m in (7, 8):
        return 1.45
    if m in (4, 10) or (m == 12 and day.day > 20):
        return 1.25
    if m in (1, 2, 11):
        return 0.8
    return 1.0


class MockProvider(FlightProvider):
    name = "demo"

    def _direct(self, a: str, b: str, day: date) -> list[Itinerary]:
        if not has_direct(a, b):
            return []
        d = distance_km(a, b)
        hours = d / 780 + 0.6
        out = []
        n = 1 + int(_rand("n", a, b, day) * 3)
        for i in range(n):
            low_cost = d < 4500 and _rand("lc", a, b, day, i) < 0.6
            airline = (LOW_COST if low_cost else FULL)[int(_rand("al", a, b, day, i) * 1000) % (5 if low_cost else 8)]
            base = (150 + d * 0.085) if low_cost else (220 + d * 0.12)
            if d > 3000:
                base *= 1.5
            weekday = 1.18 if day.weekday() in (3, 4, 6) else 0.92
            noise = 0.7 + _rand("p", a, b, day, i) * 0.9
            # occasional flash deal
            if _rand("deal", a, b, day, i) < 0.06:
                noise *= 0.5
            price = round(base * weekday * _season(day) * noise)
            dep_h = 5 + int(_rand("t", a, b, day, i) * 17)
            depart = datetime.combine(day, datetime.min.time()) + timedelta(hours=dep_h, minutes=5 * int(_rand("m", a, b, day, i) * 11))
            arrive = depart + _hrs(hours)
            fn = f"{airline}{100 + int(_rand('fn', a, b, i) * 899)}"
            seg = Segment(origin=a, destination=b, depart=depart, arrive=arrive, airline=airline, flight_no=fn, price=price)
            out.append(Itinerary(id=f"{a}{b}{day:%m%d}{fn}", segments=[seg], price=price, provider=self.name,
                                 booking_links=[f"https://www.google.com/travel/flights?q=Flights%20{a}%20to%20{b}%20on%20{day.isoformat()}"]))
        return out

    async def flights(self, origin: str, destination: str, day: date) -> list[Itinerary]:
        res = self._direct(origin, destination, day)
        # protected (single-ticket) connections on full-service carriers via their hub
        for hub, carrier in HUB_CARRIER.items():
            if hub in (origin, destination):
                continue
            if not (has_direct(origin, hub) and has_direct(hub, destination)):
                continue
            if _rand("conn", origin, destination, hub) > 0.5:
                continue
            l1 = distance_km(origin, hub)
            l2 = distance_km(hub, destination)
            if l1 + l2 > distance_km(origin, destination) * 1.6 + 600:
                continue
            dep = datetime.combine(day, datetime.min.time()) + timedelta(hours=6 + int(_rand("ct", origin, destination, hub, day) * 10))
            arr1 = dep + _hrs(l1 / 780 + 0.6)
            dep2 = arr1 + timedelta(minutes=70 + int(_rand("lay", origin, hub, destination, day) * 200))
            arr2 = dep2 + _hrs(l2 / 780 + 0.6)
            price = round((260 + (l1 + l2) * 0.11) * _season(day) * (0.6 + _rand("cp", origin, destination, hub, day) * 0.9))
            s1 = Segment(origin=origin, destination=hub, depart=dep, arrive=arr1, airline=carrier, flight_no=f"{carrier}{300 + int(_rand(origin, hub) * 600)}", price=price)
            s2 = Segment(origin=hub, destination=destination, depart=dep2, arrive=arr2, airline=carrier, flight_no=f"{carrier}{300 + int(_rand(hub, destination) * 600)}")
            res.append(Itinerary(id=f"{origin}{hub}{destination}{day:%m%d}{carrier}", segments=[s1, s2], price=price, provider=self.name,
                                 booking_links=[f"https://www.google.com/travel/flights?q=Flights%20{origin}%20to%20{destination}%20on%20{day.isoformat()}"]))
        return res
