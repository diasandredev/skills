import json
import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Set

from find_flights.models import SearchConfig

# Common metropolitan and regional airport expansions
METRO_EXPANSIONS: Dict[str, List[str]] = {
    # Metropolitan Areas
    "SAO": ["GRU", "CGH", "VCP"],
    "SAOPAULO": ["GRU", "CGH", "VCP"],
    "SAO_PAULO": ["GRU", "CGH", "VCP"],
    "RIO": ["GIG", "SDU"],
    "RIODEJANEIRO": ["GIG", "SDU"],
    "RIO_DE_JANEIRO": ["GIG", "SDU"],
    "BHZ": ["CNF", "PLU"],
    "BELOHORIZONTE": ["CNF", "PLU"],
    "BUE": ["EZE", "AEP"],
    "BUENOSAIRES": ["EZE", "AEP"],
    "BUENOS_AIRES": ["EZE", "AEP"],
    "NYC": ["JFK", "EWR", "LGA"],
    "NEWYORK": ["JFK", "EWR", "LGA"],
    "NEW_YORK": ["JFK", "EWR", "LGA"],
    "WAS": ["IAD", "DCA", "BWI"],
    "CHI": ["ORD", "MDW"],
    "SFO_AREA": ["SFO", "OAK", "SJC"],
    "LAX_AREA": ["LAX", "BUR", "SNA", "ONT"],
    "LON": ["LHR", "LGW", "STN", "LCY"],
    "LONDON": ["LHR", "LGW", "STN", "LCY"],
    "PAR": ["CDG", "ORY"],
    "PARIS": ["CDG", "ORY"],
    "ROM": ["FCO", "CIA"],
    "ROME": ["FCO", "CIA"],
    "MIL": ["MXP", "LIN", "BGY"],
    "MILAN": ["MXP", "LIN", "BGY"],
    "VEN": ["VCE", "TSF"],
    "VENICE": ["VCE", "TSF"],
    "TYO": ["HND", "NRT"],
    "TOKYO": ["HND", "NRT"],
    # Regional Presets
    "ITALY": [
        "FCO", "CIA", "MXP", "LIN", "BGY", "VCE", "BLQ", "NAP", "FLR", "TRN", "CTA", "PMO",
    ],
    "ITALIA": [
        "FCO", "CIA", "MXP", "LIN", "BGY", "VCE", "BLQ", "NAP", "FLR", "TRN", "CTA", "PMO",
    ],
    "EUROPE": [
        "LIS", "OPO", "MAD", "BCN", "FCO", "MXP", "CDG", "ORY", "LHR", "LGW",
        "AMS", "FRA", "MUC", "ZRH", "VIE", "BRU", "DUB", "BER",
    ],
    "EUROPA": [
        "LIS", "OPO", "MAD", "BCN", "FCO", "MXP", "CDG", "ORY", "LHR", "LGW",
        "AMS", "FRA", "MUC", "ZRH", "VIE", "BRU", "DUB", "BER",
    ],
    "LATAM": [
        "EZE", "AEP", "COR", "MDZ", "BRC", "SCL", "MVD", "ASU",
        "LIM", "CUZ", "BOG", "MDE", "CTG", "UIO", "GYE", "PTY",
        "SJO", "MEX", "CUN", "PUJ", "CUR", "AUA", "VVI", "LPB",
    ],
    "LATIN_AMERICA": [
        "EZE", "AEP", "COR", "MDZ", "BRC", "SCL", "MVD", "ASU",
        "LIM", "CUZ", "BOG", "MDE", "CTG", "UIO", "GYE", "PTY",
        "SJO", "MEX", "CUN", "PUJ", "CUR", "AUA", "VVI", "LPB",
    ],
    "SOUTH_AMERICA": [
        "EZE", "AEP", "COR", "MDZ", "BRC", "SCL", "MVD", "ASU",
        "LIM", "CUZ", "BOG", "MDE", "CTG", "UIO", "GYE", "VVI", "LPB",
    ],
    "CARIBBEAN": [
        "CUN", "PUJ", "CUR", "AUA", "SDQ", "SJO", "PTY", "SXM", "HAV",
    ],
    "CARIBE": [
        "CUN", "PUJ", "CUR", "AUA", "SDQ", "SJO", "PTY", "SXM", "HAV",
    ],
}


def normalize_airport_code(code: str) -> List[str]:
    """Normalize input string to a list of IATA airport codes, expanding metro/regional aliases."""
    cleaned = code.strip().upper()
    if cleaned in METRO_EXPANSIONS:
        return list(METRO_EXPANSIONS[cleaned])
    return [cleaned]


def parse_airports_list(raw_input: str) -> List[str]:
    """Parse comma/space-separated list of airport or city codes and expand aliases."""
    if not raw_input:
        return []
    parts = re.split(r"[,;\s]+", raw_input.strip())
    results: List[str] = []
    seen: Set[str] = set()

    for part in parts:
        part = part.strip().upper()
        if not part:
            continue
        for c in normalize_airport_code(part):
            if c not in seen:
                seen.add(c)
                results.append(c)

    return results


def parse_single_date(date_str: str, default_year: Optional[int] = None) -> datetime:
    """Parse a date string in YYYY-MM-DD, DD/MM/YYYY, DD.MM.YYYY, or DD/MM format."""
    date_str = date_str.strip()
    if default_year is None:
        default_year = datetime.now().year

    for fmt in ["%Y-%m-%d", "%d/%m/%Y", "%d.%m.%Y", "%d-%m-%Y"]:
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            pass

    for fmt in ["%d/%m", "%d.%m", "%d-%m"]:
        try:
            dt = datetime.strptime(date_str, fmt)
            target = dt.replace(year=default_year)
            if target.date() < datetime.now().date():
                target = target.replace(year=default_year + 1)
            return target
        except ValueError:
            pass

    raise ValueError(f"Invalid date format: '{date_str}'. Use YYYY-MM-DD (e.g. 2026-12-26).")


def parse_date_expression(expr: str) -> List[str]:
    """
    Parse date expressions such as:
    - Single date: '2026-12-26' or '26/12/2026' or '26.12'
    - Multiple dates: '2026-12-26,2026-12-27'
    - Date range: '2026-12-26..2026-12-28' or '2026-12-26 to 2026-12-28'
    """
    if not expr:
        return []

    tokens = [t.strip() for t in re.split(r"[,;]+", expr.strip()) if t.strip()]
    dates_set: Set[str] = set()
    result: List[str] = []

    for token in tokens:
        lower = token.lower()
        separator = None
        if ".." in token:
            separator = ".."
        elif " to " in lower:
            separator = " to "

        if separator:
            parts = re.split(re.escape(separator), token, flags=re.IGNORECASE)
            if len(parts) != 2:
                raise ValueError(f"Invalid date range: '{token}'")

            start_dt = parse_single_date(parts[0])
            end_dt = parse_single_date(parts[1], default_year=start_dt.year)

            if end_dt < start_dt:
                raise ValueError(
                    f"End date ({end_dt.date()}) is before start date ({start_dt.date()})."
                )

            curr = start_dt
            while curr <= end_dt:
                d_str = curr.strftime("%Y-%m-%d")
                if d_str not in dates_set:
                    dates_set.add(d_str)
                    result.append(d_str)
                curr += timedelta(days=1)
        else:
            dt = parse_single_date(token)
            d_str = dt.strftime("%Y-%m-%d")
            if d_str not in dates_set:
                dates_set.add(d_str)
                result.append(d_str)

    result.sort()
    return result


def load_config_from_file(file_path: str) -> SearchConfig:
    """Load search configuration from a JSON file."""
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    origins: List[str] = []
    for orig in data.get("origins", []):
        origins.extend(normalize_airport_code(orig))
    origins = list(dict.fromkeys(origins))

    destinations: List[str] = []
    for dest in data.get("destinations", []):
        destinations.extend(normalize_airport_code(dest))
    destinations = list(dict.fromkeys(destinations))

    depart_dates: List[str] = []
    for d in data.get("depart_dates", []):
        depart_dates.extend(parse_date_expression(str(d)))
    depart_dates = sorted(set(depart_dates))

    return_dates: List[Optional[str]] = []
    raw_returns = data.get("return_dates", [])
    if raw_returns:
        for r in raw_returns:
            if r is None or r == "":
                return_dates.append(None)
            else:
                return_dates.extend(parse_date_expression(str(r)))
        cleaned_returns = sorted(set(r for r in return_dates if r is not None))
        return_dates = cleaned_returns if cleaned_returns else [None]
    else:
        return_dates = [None]

    return SearchConfig(
        origins=origins,
        destinations=destinations,
        depart_dates=depart_dates,
        return_dates=return_dates,
        currency=data.get("currency", "USD"),
        language=data.get("language", "en"),
        adults=int(data.get("adults", 1)),
        max_stops=data.get("max_stops", None),
        seat_class=data.get("seat_class", "economy"),
        min_stay=data.get("min_stay", None),
        max_stay=data.get("max_stay", None),
        concurrency=int(data.get("concurrency", 4)),
        delay_between_requests=float(data.get("delay_between_requests", 0.3)),
    )
