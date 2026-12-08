# Airports, Presets & CLI Reference

Reference documentation for [search_flights.py](../scripts/search_flights.py).

## Metropolitan Aliases

Passing any of these codes to `--origins` or `--destinations` automatically expands to all listed IATA airports:

| Alias | Expanded IATA Codes |
| :--- | :--- |
| `SAO`, `SAO_PAULO` | `GRU`, `CGH`, `VCP` |
| `RIO`, `RIO_DE_JANEIRO` | `GIG`, `SDU` |
| `BHZ` | `CNF`, `PLU` |
| `BUE`, `BUENOS_AIRES` | `EZE`, `AEP` |
| `NYC`, `NEW_YORK` | `JFK`, `EWR`, `LGA` |
| `WAS` | `IAD`, `DCA`, `BWI` |
| `CHI` | `ORD`, `MDW` |
| `SFO_AREA` | `SFO`, `OAK`, `SJC` |
| `LAX_AREA` | `LAX`, `BUR`, `SNA`, `ONT` |
| `LON`, `LONDON` | `LHR`, `LGW`, `STN`, `LCY` |
| `PAR`, `PARIS` | `CDG`, `ORY` |
| `ROM`, `ROME` | `FCO`, `CIA` |
| `MIL`, `MILAN` | `MXP`, `LIN`, `BGY` |
| `VEN`, `VENICE` | `VCE`, `TSF` |
| `TYO`, `TOKYO` | `HND`, `NRT` |

## Regional Presets

| Preset | Expanded IATA Codes |
| :--- | :--- |
| `ITALY` (`ITALIA`) | `FCO`, `CIA`, `MXP`, `LIN`, `BGY`, `VCE`, `BLQ`, `NAP`, `FLR`, `TRN`, `CTA`, `PMO` |
| `EUROPE` (`EUROPA`) | `LIS`, `OPO`, `MAD`, `BCN`, `FCO`, `MXP`, `CDG`, `ORY`, `LHR`, `LGW`, `AMS`, `FRA`, `MUC`, `ZRH`, `VIE`, `BRU`, `DUB`, `BER` |
| `LATAM` (`LATIN_AMERICA`) | `EZE`, `AEP`, `COR`, `MDZ`, `BRC`, `SCL`, `MVD`, `ASU`, `LIM`, `CUZ`, `BOG`, `MDE`, `CTG`, `UIO`, `GYE`, `PTY`, `SJO`, `MEX`, `CUN`, `PUJ`, `CUR`, `AUA`, `VVI`, `LPB` |
| `SOUTH_AMERICA` | `EZE`, `AEP`, `COR`, `MDZ`, `BRC`, `SCL`, `MVD`, `ASU`, `LIM`, `CUZ`, `BOG`, `MDE`, `CTG`, `UIO`, `GYE`, `VVI`, `LPB` |
| `CARIBBEAN` (`CARIBE`) | `CUN`, `PUJ`, `CUR`, `AUA`, `SDQ`, `SJO`, `PTY`, `SXM`, `HAV` |

## Date Expression Syntax

Both `--depart` and `--return` accept:

- Single date: `2026-12-26` (ISO `YYYY-MM-DD` preferred; `DD/MM/YYYY` and `DD.MM` also supported)
- Comma-separated list: `2026-12-26,2026-12-28,2026-12-30`
- Inclusive range: `2026-12-26..2026-12-29` or `2026-12-26 to 2026-12-29`
- Combined: `2026-12-20..2026-12-22,2026-12-26`

## CLI Arguments

| Flag | Default | Description |
| :--- | :--- | :--- |
| `-o, --origins` | — | Comma-separated origin airports or aliases |
| `-d, --destinations` | — | Comma-separated destination airports or presets |
| `--depart` | — | Departure date expression |
| `--return` | `None` | Return date expression (omit for one-way) |
| `--min-stay` | `None` | Minimum trip length in days |
| `--max-stay` | `None` | Maximum trip length in days |
| `--adults` | `1` | Number of adult passengers |
| `--stops` | `None` | Max stops (`0` = direct only, `1` = up to 1 stop) |
| `--class` | `economy` | `economy`, `premium-economy`, `business`, `first` |
| `--currency` | `USD` | 3-letter ISO currency code (`USD`, `BRL`, `EUR`, etc.) |
| `--language` | `en` | Google Flights display language |
| `--concurrency` | `4` | Parallel worker threads |
| `--delay` | `0.3` | Delay in seconds between completed requests |
| `--format` | `table` | Stdout format: `table` or `json` |
| `--limit` | `50` | Max results returned in `--format json` (`0` = unlimited) |
| `--top` | `15` | Top deals shown in `--format table` |
| `--dry-run` | `False` | Expand inputs and print query count without network calls |
| `-q, --quiet` | `False` | Suppress progress bars and status messages |
| `-c, --config` | — | Load parameters from a JSON config file |
| `--json <file>` | — | Write full JSON payload to file |
| `--csv <file>` | — | Export results to CSV |
| `--html <file>` | — | Export standalone HTML dashboard |
| `--open` | `False` | Open cheapest deal (or HTML dashboard) in default browser |

## JSON Output Schema (`--format json`)

```json
{
  "meta": {
    "origins": ["GRU", "CGH", "VCP"],
    "destinations": ["FCO"],
    "depart_dates": ["2027-01-27"],
    "return_dates": ["2027-02-08"],
    "adults": 1,
    "seat_class": "economy",
    "max_stops": null,
    "min_stay": 10,
    "max_stay": 14,
    "currency": "BRL",
    "language": "en"
  },
  "summary": {
    "total_queries": 3,
    "total_options_found": 18,
    "returned_options": 18,
    "elapsed_seconds": 2.41,
    "currency": "BRL",
    "lowest_price": 4120.0,
    "average_price": 5230.5,
    "highest_price": 7890.0
  },
  "results": [
    {
      "origin": "GRU",
      "destination": "FCO",
      "depart_date": "2027-01-27",
      "return_date": "2027-02-08",
      "price": 4120.0,
      "formatted_price": "R$ 4.120,00",
      "currency": "BRL",
      "airlines": ["ITA Airways"],
      "stops": 0,
      "stops_label": "Direct",
      "duration_minutes": 705,
      "formatted_duration": "11h 45m",
      "legs": [
        {
          "from_airport": "GRU",
          "to_airport": "FCO",
          "departure_time": "15:25",
          "arrival_time": "07:10",
          "duration_minutes": 705,
          "plane_type": "Airbus A350"
        }
      ],
      "google_flights_url": "https://www.google.com/travel/flights/..."
    }
  ]
}
```
