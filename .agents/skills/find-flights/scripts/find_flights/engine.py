import concurrent.futures
import time
from datetime import datetime
from typing import Callable, List, Optional

from fast_flights import FlightQuery, Passengers, create_filter, get_flights

from find_flights.models import FlightLeg, FlightOption, QueryPair, SearchConfig
from find_flights.url_builder import build_google_flights_url


def format_time_list(t_list: Optional[List[int]]) -> str:
    """Format time list [hour, minute] to 'HH:MM'."""
    if not t_list:
        return "00:00"
    hour = t_list[0] if len(t_list) > 0 else 0
    minute = t_list[1] if len(t_list) > 1 else 0
    return f"{hour:02d}:{minute:02d}"


def fetch_single_pair(
    pair: QueryPair,
    config: SearchConfig,
    retries: int = 2,
) -> List[FlightOption]:
    """Execute a single flight search query for a specific (origin, dest, depart, return) pair."""
    flights_queries = [
        FlightQuery(
            date=pair.depart_date,
            from_airport=pair.origin,
            to_airport=pair.destination,
        )
    ]

    trip_type = "one-way"
    if pair.return_date:
        trip_type = "round-trip"
        flights_queries.append(
            FlightQuery(
                date=pair.return_date,
                from_airport=pair.destination,
                to_airport=pair.origin,
            )
        )

    passengers_obj = Passengers(adults=config.adults)

    filter_query = create_filter(
        flights=flights_queries,
        trip=trip_type,  # type: ignore
        passengers=passengers_obj,
        currency=config.currency,
        language=config.language,
        seat=config.seat_class,  # type: ignore
        max_stops=config.max_stops,
    )

    results: List[FlightOption] = []
    try:
        direct_url = filter_query.url()
    except Exception:
        direct_url = build_google_flights_url(
            origin=pair.origin,
            destination=pair.destination,
            depart_date=pair.depart_date,
            return_date=pair.return_date,
            currency=config.currency,
            language=config.language,
            seat_class=config.seat_class,
            adults=config.adults,
            max_stops=config.max_stops,
        )

    for attempt in range(retries + 1):
        try:
            raw_result = get_flights(filter_query)
            if not raw_result:
                return []

            for item in raw_result:
                airlines = list(item.airlines) if hasattr(item, "airlines") and item.airlines else []

                legs: List[FlightLeg] = []
                total_duration = 0
                if hasattr(item, "flights") and item.flights:
                    for leg in item.flights:
                        dep_time = format_time_list(getattr(leg.departure, "time", None))
                        arr_time = format_time_list(getattr(leg.arrival, "time", None))
                        dur = getattr(leg, "duration", 0) or 0
                        total_duration += dur

                        from_code = (
                            leg.from_airport.code
                            if hasattr(leg.from_airport, "code")
                            else pair.origin
                        )
                        to_code = (
                            leg.to_airport.code
                            if hasattr(leg.to_airport, "code")
                            else pair.destination
                        )
                        plane = getattr(leg, "plane_type", "") or ""

                        legs.append(
                            FlightLeg(
                                from_airport=from_code,
                                to_airport=to_code,
                                departure_time=dep_time,
                                arrival_time=arr_time,
                                duration_minutes=dur,
                                plane_type=plane,
                            )
                        )

                stops_count = max(0, len(legs) - 1) if legs else 0
                price_val = (
                    float(item.price) if hasattr(item, "price") and item.price is not None else 0.0
                )

                if price_val > 0:
                    results.append(
                        FlightOption(
                            origin=pair.origin,
                            destination=pair.destination,
                            depart_date=pair.depart_date,
                            return_date=pair.return_date,
                            price=price_val,
                            currency=config.currency,
                            airlines=airlines,
                            stops=stops_count,
                            total_duration_minutes=total_duration,
                            legs=legs,
                            google_flights_url=direct_url,
                        )
                    )

            break

        except Exception:
            if attempt < retries:
                time.sleep(1.0 * (attempt + 1))

    return results


class SearchEngine:
    """Concurrent flight search engine for multi-origin and flexible-date exploration."""

    def __init__(self, config: SearchConfig):
        self.config = config

    def generate_query_pairs(self) -> List[QueryPair]:
        """Generate Cartesian product of origins x destinations x depart dates x return dates."""
        pairs: List[QueryPair] = []
        for orig in self.config.origins:
            for dest in self.config.destinations:
                if orig == dest:
                    continue
                for dep in self.config.depart_dates:
                    dep_dt = datetime.strptime(dep, "%Y-%m-%d")
                    for ret in self.config.return_dates:
                        if ret:
                            if ret < dep:
                                continue
                            stay_days = (datetime.strptime(ret, "%Y-%m-%d") - dep_dt).days
                            if self.config.min_stay is not None and stay_days < self.config.min_stay:
                                continue
                            if self.config.max_stay is not None and stay_days > self.config.max_stay:
                                continue
                        pairs.append(
                            QueryPair(
                                origin=orig,
                                destination=dest,
                                depart_date=dep,
                                return_date=ret,
                            )
                        )
        return pairs

    def run(
        self,
        progress_callback: Optional[Callable[[QueryPair, int, int, Optional[float]], None]] = None,
    ) -> List[FlightOption]:
        """Run the batch search concurrently with rate limiting."""
        pairs = self.generate_query_pairs()
        total_pairs = len(pairs)
        all_options: List[FlightOption] = []

        if total_pairs == 0:
            return []

        completed_count = 0

        with concurrent.futures.ThreadPoolExecutor(max_workers=self.config.concurrency) as executor:
            future_to_pair = {
                executor.submit(fetch_single_pair, pair, self.config): pair
                for pair in pairs
            }

            for future in concurrent.futures.as_completed(future_to_pair):
                pair = future_to_pair[future]
                completed_count += 1
                best_price: Optional[float] = None

                try:
                    pair_results = future.result()
                    if pair_results:
                        all_options.extend(pair_results)
                        best_price = min(o.price for o in pair_results)
                except Exception:
                    pass

                if progress_callback:
                    progress_callback(pair, completed_count, total_pairs, best_price)

                if self.config.delay_between_requests > 0:
                    time.sleep(self.config.delay_between_requests)

        all_options.sort(key=lambda o: (o.price, o.total_duration_minutes))
        return all_options
