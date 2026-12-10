from abc import ABC, abstractmethod
from datetime import date

from ..models import Itinerary, SearchQuery, Trip


class FlightProvider(ABC):
    name = "base"

    @abstractmethod
    async def flights(self, origin: str, destination: str, day: date) -> list[Itinerary]:
        """One-way itineraries for a single day (direct + provider-protected connections)."""

    async def native_search(self, query: SearchQuery) -> list[Trip] | None:
        """Providers that support flexible-date / multi-destination search natively
        return full trips here; None means the engine builds them from `flights`."""
        return None
