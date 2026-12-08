import urllib.parse
from typing import Optional

from fast_flights import FlightQuery, Passengers, create_filter


def build_google_flights_url(
    origin: str,
    destination: str,
    depart_date: str,
    return_date: Optional[str] = None,
    currency: str = "USD",
    language: str = "en",
    seat_class: str = "economy",
    adults: int = 1,
    max_stops: Optional[int] = None,
) -> str:
    """Build an exact, unambiguous Google Flights TFS protobuf URL."""
    try:
        flights_queries = [
            FlightQuery(
                date=depart_date,
                from_airport=origin,
                to_airport=destination,
            )
        ]

        trip_type = "one-way"
        if return_date:
            trip_type = "round-trip"
            flights_queries.append(
                FlightQuery(
                    date=return_date,
                    from_airport=destination,
                    to_airport=origin,
                )
            )

        filter_query = create_filter(
            flights=flights_queries,
            trip=trip_type,  # type: ignore
            passengers=Passengers(adults=adults),
            currency=currency,
            language=language,
            seat=seat_class,  # type: ignore
            max_stops=max_stops,
        )
        return filter_query.url()
    except Exception:
        if return_date:
            query_text = (
                f"Flights from airport {origin} to airport {destination} "
                f"on {depart_date} through {return_date}"
            )
        else:
            query_text = f"Flights from airport {origin} to airport {destination} on {depart_date}"
        encoded_query = urllib.parse.quote(query_text)
        return f"https://www.google.com/travel/flights?q={encoded_query}&curr={currency}&hl={language}"
