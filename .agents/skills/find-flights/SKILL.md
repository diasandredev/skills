---
name: find-flights
description: >-
  Search, compare, and analyze flights across multiple origin/destination airports and flexible date windows using Google Flights protobuf TFS queries.
  Use this skill whenever the user asks to find flights, compare airfare across dates or nearby airports, explore cheap destinations in a region, evaluate direct vs. stopover trade-offs, or generate direct Google Flights booking links.
---

# Find-Flights Workflow

Use this workflow to turn a user's natural-language travel request into a structured, high-signal flight comparison with exact Google Flights booking links.

All queries are executed by the bundled script [search_flights.py](./scripts/search_flights.py). For the full list of metropolitan aliases, regional presets, date expressions, and CLI flags, consult [airports-and-presets.md](./references/airports-and-presets.md).

## Prerequisites

Ensure Python 3.10+ and the script's dependencies are available before the first search:

```bash
pip install -r ./scripts/requirements.txt
```

(`fast-flights>=3.0.0` and `rich>=13.0.0`.)

---

## Step 1: Parse & Clarify Travel Intent

Extract the following parameters from the user's request:

- **Origins**: One or more IATA codes or metro aliases (e.g., `SAO`, `FLN`, `NYC`, `LON`). If the user names a city with multiple airports, prefer the metro alias so all nearby airports are compared.
- **Destinations**: Specific IATA code(s), metro alias, or regional preset (`ITALY`, `EUROPE`, `LATAM`, `SOUTH_AMERICA`, `CARIBBEAN`).
- **Dates & Trip Length**:
  - Exact dates (`2026-12-26`), date lists (`2026-12-26,2026-12-28`), or ranges (`2026-12-26..2026-12-30`).
  - If the user specifies a trip length (e.g., *"7 to 10 days in January"*), translate it into `--depart`, `--return`, `--min-stay`, and `--max-stay` so invalid pairs are pruned automatically.
  - Omit `--return` for one-way trips.
- **Constraints**: `--adults`, `--class` (`economy`, `premium-economy`, `business`, `first`), `--stops` (`0` for direct, `1` for up to 1 stop), and `--currency` (infer from user's context/country if obvious, otherwise default to `USD`).

**Clarification rule**: Only ask follow-up questions if an essential field is completely missing (e.g., no origin or no approximate date window). When parameters are reasonable to infer, state your assumptions briefly and proceed directly to searching.

---

## Step 2: Scope & Dry-Run Broad Searches

Before running a multi-airport or multi-week matrix, run `--dry-run` to inspect the expanded airports and total query count:

```bash
python ./scripts/search_flights.py \
  --origins "SAO,FLN" \
  --destinations "ITALY" \
  --depart "2027-01-20..2027-01-25" \
  --return "2027-02-01..2027-02-06" \
  --min-stay 10 --max-stay 14 \
  --dry-run
```

### Rate-Limit & Funnel Strategy

- **Small/Medium search (<= 40 queries)**: Run directly with `--concurrency 4 --delay 0.3`.
- **Large search (41–120 queries)**: Keep concurrency conservative (`--concurrency 4 --delay 0.5`) to avoid Google Flights throttling.
- **Very broad exploration (> 120 queries)** (e.g., full month or whole continent): Use a **two-stage funnel**:
  1. **Stage 1 (Broad Scan)**: Sample primary hubs (e.g., `FCO,MXP,VCE` instead of all 12 Italian airports) and representative dates (e.g., every 2–3 days) with `--min-stay` / `--max-stay`.
  2. **Stage 2 (Deep Dive)**: Take the top 2–3 winning origin–destination pairs and scan +/- 2 days around the best dates to capture exact schedules and cheaper adjacent days.

---

## Step 3: Execute the Search

Always pass `--format json` so stdout returns clean, machine-readable JSON (progress bars and ANSI output are suppressed automatically):

```bash
python ./scripts/search_flights.py \
  --origins "SAO,FLN" \
  --destinations "FCO,MXP" \
  --depart "2027-01-27..2027-01-30" \
  --return "2027-02-08..2027-02-12" \
  --min-stay 10 --max-stay 14 \
  --currency BRL \
  --format json \
  --limit 40
```

- For large result sets that need deeper post-processing, save the full payload with `--json results.json` (and clean up any temporary file once done unless the user wants to keep it).
- Never invoke the script without arguments; it is strictly non-interactive.

---

## Step 4: Analyze Trade-Offs (Don't Just Pick the Cheapest)

Inspect `summary` and `results` (including each option's `legs` array: airports, departure/arrival times, leg durations, and aircraft). Evaluate and categorize options into:

1. **Best Overall (Value)**: Best balance of price, total travel time, and number of stops.
2. **Cheapest Option**: Lowest fare found — explicitly flag any trade-offs (extra stops, long total duration, red-eye departures, or distant secondary airports).
3. **Fastest / Most Convenient**: Direct or shortest itinerary, noting the price difference compared to the cheapest option.

Check for common insights to highlight:
- **Airport arbitrage**: e.g., departing from `GRU` vs. `FLN`, or flying into `MXP` vs. `FCO`.
- **Date sensitivity**: e.g., shifting departure by 1–2 days yields significant savings.
- **Stopover quality**: Flag multi-stop itineraries or unusually long durations.

---

## Step 5: Present Recommendations

Deliver a concise, scannable report in the user's language containing:

1. **Top Recommendations** (Best Overall, Cheapest, Fastest) with key rationale.
2. **Comparison Table**:
   - Rank / Category
   - Route (`ORIG -> DEST`)
   - Dates & Stay Length
   - Price (per adult, or note total if `adults > 1`)
   - Airline(s)
   - Stops & Duration (plus layover airport(s) from `legs` when relevant)
   - Direct clickable **Google Flights** link (`google_flights_url`)
3. **Key Insights**: Notable savings across origins, destinations, or dates.
4. **Important Caveat**: Briefly note that prices are live Google Flights snapshots and leg details reflect the outbound itinerary — the user should verify baggage rules and return-leg times on the Google Flights link before booking.
5. **Next Steps**: Offer relevant follow-ups (e.g., narrow to direct flights only with `--stops 0`, test adjacent dates, compare another destination, or export an interactive HTML dashboard via `--html`).
