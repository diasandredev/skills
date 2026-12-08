from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class FlightLeg:
    from_airport: str
    to_airport: str
    departure_time: str
    arrival_time: str
    duration_minutes: int
    plane_type: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "from_airport": self.from_airport,
            "to_airport": self.to_airport,
            "departure_time": self.departure_time,
            "arrival_time": self.arrival_time,
            "duration_minutes": self.duration_minutes,
            "plane_type": self.plane_type,
        }


@dataclass
class FlightOption:
    origin: str
    destination: str
    depart_date: str
    return_date: Optional[str]
    price: float
    currency: str
    airlines: List[str]
    stops: int
    total_duration_minutes: int
    legs: List[FlightLeg] = field(default_factory=list)
    google_flights_url: str = ""

    @property
    def formatted_price(self) -> str:
        if self.currency == "BRL":
            return f"R$ {self.price:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        if self.currency == "USD":
            return f"${self.price:,.2f}"
        if self.currency == "EUR":
            return f"€{self.price:,.2f}"
        return f"{self.currency} {self.price:,.2f}"

    @property
    def formatted_duration(self) -> str:
        hours = self.total_duration_minutes // 60
        minutes = self.total_duration_minutes % 60
        if hours > 0 and minutes > 0:
            return f"{hours}h {minutes:02d}m"
        if hours > 0:
            return f"{hours}h"
        return f"{minutes}m"

    @property
    def stops_label(self) -> str:
        if self.stops == 0:
            return "Direct"
        if self.stops == 1:
            return "1 stop"
        return f"{self.stops} stops"

    @property
    def airlines_label(self) -> str:
        return ", ".join(self.airlines) if self.airlines else "N/A"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "origin": self.origin,
            "destination": self.destination,
            "depart_date": self.depart_date,
            "return_date": self.return_date,
            "price": self.price,
            "formatted_price": self.formatted_price,
            "currency": self.currency,
            "airlines": self.airlines,
            "stops": self.stops,
            "stops_label": self.stops_label,
            "duration_minutes": self.total_duration_minutes,
            "formatted_duration": self.formatted_duration,
            "legs": [leg.to_dict() for leg in self.legs],
            "google_flights_url": self.google_flights_url,
        }


@dataclass
class SearchConfig:
    origins: List[str]
    destinations: List[str]
    depart_dates: List[str]
    return_dates: List[Optional[str]]
    currency: str = "USD"
    language: str = "en"
    adults: int = 1
    max_stops: Optional[int] = None
    seat_class: str = "economy"  # economy, premium-economy, business, first
    min_stay: Optional[int] = None
    max_stay: Optional[int] = None
    concurrency: int = 4
    delay_between_requests: float = 0.3


@dataclass
class QueryPair:
    origin: str
    destination: str
    depart_date: str
    return_date: Optional[str]

    @property
    def id(self) -> str:
        ret = self.return_date if self.return_date else "oneway"
        return f"{self.origin}->{self.destination}_{self.depart_date}_{ret}"
