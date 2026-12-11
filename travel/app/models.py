from datetime import date, datetime

from pydantic import BaseModel, Field, computed_field


class Segment(BaseModel):
    origin: str
    destination: str
    depart: datetime
    arrive: datetime
    airline: str
    flight_no: str
    price: float = 0  # price of the ticket this segment belongs to (first segment of a ticket)


class Itinerary(BaseModel):
    id: str
    segments: list[Segment]
    price: float
    currency: str = "ILS"
    self_transfer: bool = False  # built from separate tickets
    tickets: int = 1
    booking_links: list[str] = []
    provider: str = "demo"
    warnings: list[str] = []
    score: float = 0
    declared_stops: int | None = None  # when the provider reports stops without segment details

    @computed_field
    @property
    def origin(self) -> str:
        return self.segments[0].origin

    @computed_field
    @property
    def destination(self) -> str:
        return self.segments[-1].destination

    @computed_field
    @property
    def stops(self) -> int:
        return self.declared_stops if self.declared_stops is not None else len(self.segments) - 1

    @computed_field
    @property
    def duration_min(self) -> int:
        return int((self.segments[-1].arrive - self.segments[0].depart).total_seconds() // 60)


class Trip(BaseModel):
    """Round trip (or one-way when inbound is None)."""
    outbound: Itinerary
    inbound: Itinerary | None = None
    total_price: float
    nights: int | None = None
    score: float = 0
    destination: str
    destination_name: str = ""


class SearchQuery(BaseModel):
    origin: list[str] = Field(default_factory=lambda: ["TLV"])
    # Airport codes, region names ("europe", "greece") or "anywhere"
    destination: list[str] = Field(default_factory=lambda: ["anywhere"])
    date_from: date
    date_to: date  # outbound window
    nights_min: int | None = 3  # None => one-way
    nights_max: int | None = 7
    max_price: float | None = None
    max_stops: int = 2
    allow_self_transfer: bool = True
    max_duration_hours: int | None = None
    exclude_airlines: list[str] = []
    weekends_only: bool = False  # depart Thu/Fri, return Sat/Sun
    adults: int = 1
    sort: str = "best"  # best | cheapest | fastest
    limit: int = 30


class AlertRule(BaseModel):
    id: int | None = None
    name: str
    query: SearchQuery
    target_price: float | None = None  # alert when total <= this
    drop_pct: float = 15  # or when X% under the historical median
    chat_id: str | None = None
    active: bool = True
    user_id: int | None = None


class Hotel(BaseModel):
    name: str
    city: str
    stars: float
    rating: float
    price_per_night: float
    link: str = ""
    estimate: bool = False  # a price estimate, not a real listing


class Package(BaseModel):
    trip: Trip
    hotel: Hotel
    nights: int
    extras: dict[str, float] = {}
    total: float
    per_person: float
    label: str = ""
