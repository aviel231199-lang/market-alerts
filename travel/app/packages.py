"""Package builder: flight + hotel + real-cost extras (baggage, transfers, daily spend).
Real hotels come from Google Hotels when a SerpApi key is set; otherwise `hotels_for` gives
price estimates by star level (clearly marked as estimates, with a link to search real hotels)."""
import math

from .airports import AIRPORTS, name_he
from .models import Hotel, Package, Trip
from .providers.mock import LOW_COST, _rand

HOTEL_NAMES = {2: ["City Rooms", "Backpackers Inn"], 3: ["Old Town Hotel", "Garden Residence"], 4: ["Central Boutique", "Seaside Suites"], 5: ["Grand Plaza", "Royal Palace Resort"]}


def hotels_for(code: str, checkin: str) -> list[Hotel]:
    cost = AIRPORTS.get(code, {}).get("cost", 1.0)
    out = []
    for stars, n in ((st, n) for st, names in HOTEL_NAMES.items() for n in names):
        price = round((90 + stars ** 2 * 28) * cost * (0.7 + _rand("hp", code, n, checkin[:7]) * 0.6))
        rating = round(min(9.8, 5.8 + stars * 0.6 + _rand("rt", code, n) * 1.6), 1)
        out.append(Hotel(name=f"מלון {stars} כוכבים", city=name_he(code), stars=stars, rating=rating, price_per_night=price,
                         link=f"https://www.booking.com/searchresults.html?ss={AIRPORTS.get(code, {}).get('city', code)}&class={stars}",
                         estimate=True))
    return out


def _value(h: Hotel) -> float:
    return h.rating / math.log(h.price_per_night + 10)


def build_packages(trip: Trip, adults: int = 2, trip_adults: int = 1, hotels: list[Hotel] | None = None) -> list[Package]:
    nights = trip.nights or 3
    hotels = hotels or hotels_for(trip.destination, trip.outbound.segments[0].depart.date().isoformat())
    rooms = math.ceil(adults / 2)
    cost = AIRPORTS.get(trip.destination, {}).get("cost", 1.0)
    legs = [x for x in (trip.outbound, trip.inbound) if x]
    low_cost_legs = sum(1 for leg in legs if any(s.airline in LOW_COST for s in leg.segments))
    flight_total = trip.total_price / max(1, trip_adults) * adults
    extras = {
        "כבודה (טרולי) בחברות לואו-קוסט": 120.0 * low_cost_legs * adults,
        "הסעות משדה התעופה": round(70 * cost) * 2.0 * rooms,
        "אוכל ותחבורה ביעד (הערכה)": round(180 * cost) * nights * adults,
    }
    extras = {k: v for k, v in extras.items() if v}
    picks = {
        "חסכוני": min(hotels, key=lambda h: h.price_per_night),
        "הכי שווה": max(hotels, key=_value),
        "פינוק": max(hotels, key=lambda h: (h.stars, h.rating)),
    }
    pkgs, seen = [], set()
    for label, h in picks.items():
        if h.name in seen:
            continue
        seen.add(h.name)
        total = flight_total + h.price_per_night * nights * rooms + sum(extras.values())
        pkgs.append(Package(trip=trip, hotel=h, nights=nights, extras=extras, total=round(total),
                            per_person=round(total / adults), label=label))
    return pkgs
