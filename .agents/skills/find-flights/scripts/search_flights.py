#!/usr/bin/env python3
"""
Find-Flight CLI — Multi-origin, flexible-date flight search via Google Flights protobuf TFS.
Designed for both AI agent workflows (--format json) and human CLI usage (--format table).
"""

import argparse
import csv
import json
import os
import sys
import time
import webbrowser
from typing import Any, Dict, List, Optional

# Ensure sibling `find_flights` package is importable regardless of working directory
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

from rich.progress import (
    BarColumn,
    MofNCompleteColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
    TimeElapsedColumn,
)

from find_flights.config_loader import (
    load_config_from_file,
    parse_airports_list,
    parse_date_expression,
)
from find_flights.display import (
    console,
    print_best_deals_table,
    print_price_matrix,
    print_quick_links,
    print_search_header,
    print_summary_insights,
)
from find_flights.engine import SearchEngine
from find_flights.models import FlightOption, SearchConfig


def build_json_payload(
    options: List[FlightOption],
    config: SearchConfig,
    total_queries: int,
    elapsed_seconds: float,
    limit: Optional[int] = None,
) -> Dict[str, Any]:
    """Build a structured JSON payload for agent consumption or file export."""
    prices = [o.price for o in options]
    sliced = options[:limit] if limit and limit > 0 else options
    summary: Dict[str, Any] = {
        "total_queries": total_queries,
        "total_options_found": len(options),
        "returned_options": len(sliced),
        "elapsed_seconds": round(elapsed_seconds, 2),
        "currency": config.currency,
        "lowest_price": min(prices) if prices else None,
        "average_price": round(sum(prices) / len(prices), 2) if prices else None,
        "highest_price": max(prices) if prices else None,
    }
    return {
        "meta": {
            "origins": config.origins,
            "destinations": config.destinations,
            "depart_dates": config.depart_dates,
            "return_dates": [r for r in config.return_dates if r is not None],
            "adults": config.adults,
            "seat_class": config.seat_class,
            "max_stops": config.max_stops,
            "min_stay": config.min_stay,
            "max_stay": config.max_stay,
            "currency": config.currency,
            "language": config.language,
        },
        "summary": summary,
        "results": [opt.to_dict() for opt in sliced],
    }


def export_to_json(payload: Dict[str, Any], filename: str, quiet: bool = False) -> None:
    """Export flight search payload to a structured JSON file."""
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    if not quiet:
        console.print(f"[bold green]Exported JSON:[/bold green] {filename}")


def export_to_csv(options: List[FlightOption], filename: str, quiet: bool = False) -> None:
    """Export flight options to CSV."""
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "Origin",
                "Destination",
                "Depart_Date",
                "Return_Date",
                "Price",
                "Currency",
                "Airlines",
                "Stops",
                "Duration_Minutes",
                "Google_Flights_URL",
            ]
        )
        for opt in options:
            writer.writerow(
                [
                    opt.origin,
                    opt.destination,
                    opt.depart_date,
                    opt.return_date or "",
                    opt.price,
                    opt.currency,
                    ", ".join(opt.airlines),
                    opt.stops,
                    opt.total_duration_minutes,
                    opt.google_flights_url,
                ]
            )
    if not quiet:
        console.print(f"[bold green]Exported CSV:[/bold green] {filename}")


def export_to_html(options: List[FlightOption], filename: str, quiet: bool = False) -> None:
    """Export top flight options to a standalone HTML dashboard."""
    cards_html = ""
    for idx, opt in enumerate(options[:30], 1):
        ret = opt.return_date if opt.return_date else "One-Way"
        cards_html += f"""
        <div class="card">
            <div class="header">
                <span class="badge">#{idx}</span>
                <span class="price">{opt.formatted_price}</span>
            </div>
            <div class="route">{opt.origin} &rarr; {opt.destination}</div>
            <div class="details">
                <div><strong>Depart:</strong> {opt.depart_date} | <strong>Return:</strong> {ret}</div>
                <div><strong>Airlines:</strong> {opt.airlines_label}</div>
                <div><strong>Duration:</strong> {opt.formatted_duration} | <strong>Stops:</strong> {opt.stops_label}</div>
            </div>
            <a href="{opt.google_flights_url}" target="_blank" class="btn">Open in Google Flights &rarr;</a>
        </div>
        """

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Find-Flight — Best Deals</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; }}
        body {{ background: #0f172a; color: #f8fafc; padding: 2rem 1rem; }}
        .container {{ max-width: 1100px; margin: 0 auto; }}
        h1 {{ text-align: center; margin-bottom: 2rem; color: #38bdf8; font-size: 2rem; }}
        .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 1.5rem; }}
        .card {{ background: #1e293b; border: 1px solid #334155; border-radius: 12px; padding: 1.5rem; display: flex; flex-direction: column; justify-content: space-between; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.3); transition: transform 0.2s, border-color 0.2s; }}
        .card:hover {{ transform: translateY(-4px); border-color: #38bdf8; }}
        .header {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.75rem; }}
        .badge {{ background: #0284c7; color: white; padding: 0.2rem 0.6rem; border-radius: 6px; font-weight: bold; font-size: 0.85rem; }}
        .price {{ font-size: 1.4rem; font-weight: 800; color: #4ade80; }}
        .route {{ font-size: 1.25rem; font-weight: 700; color: #e2e8f0; margin-bottom: 0.75rem; }}
        .details {{ font-size: 0.9rem; color: #94a3b8; line-height: 1.6; margin-bottom: 1.25rem; }}
        .btn {{ display: block; text-align: center; background: #2563eb; color: white; text-decoration: none; padding: 0.75rem; border-radius: 8px; font-weight: 600; transition: background 0.2s; }}
        .btn:hover {{ background: #1d4ed8; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>Google Flights — Best Deals</h1>
        <div class="grid">{cards_html}</div>
    </div>
</body>
</html>"""

    with open(filename, "w", encoding="utf-8") as f:
        f.write(html_content)
    if not quiet:
        console.print(f"[bold green]Exported HTML dashboard:[/bold green] {filename}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Find-Flight — Concurrent multi-origin and flexible-date flight search via Google Flights."
    )
    parser.add_argument(
        "-c", "--config", type=str, help="Path to JSON configuration file."
    )
    parser.add_argument(
        "-o", "--origins", type=str,
        help="Origin airports or metro aliases, comma-separated (e.g. 'SAO,FLN' or 'NYC').",
    )
    parser.add_argument(
        "-d", "--destinations", type=str,
        help="Destination airports or regional presets, comma-separated (e.g. 'MIA', 'ITALY', 'LATAM').",
    )
    parser.add_argument(
        "--depart", type=str,
        help="Departure dates or range (e.g. '2026-12-26..2026-12-28' or '2026-12-26,2026-12-28').",
    )
    parser.add_argument(
        "--return", dest="return_dates", type=str,
        help="Return dates or range (omit for one-way).",
    )
    parser.add_argument(
        "--min-stay", type=int, default=None,
        help="Minimum trip length in days (prunes shorter return-date pairs).",
    )
    parser.add_argument(
        "--max-stay", type=int, default=None,
        help="Maximum trip length in days (prunes longer return-date pairs).",
    )
    parser.add_argument(
        "--adults", type=int, default=1, help="Number of adult passengers (default: 1)."
    )
    parser.add_argument(
        "--stops", type=int, default=None,
        help="Maximum stops filter: 0 (direct only) or 1 (up to 1 stop).",
    )
    parser.add_argument(
        "--class", dest="seat_class", type=str, default="economy",
        choices=["economy", "premium-economy", "business", "first"],
        help="Cabin class (default: economy).",
    )
    parser.add_argument(
        "--currency", type=str, default="USD",
        help="Currency code, e.g. USD, BRL, EUR (default: USD).",
    )
    parser.add_argument(
        "--language", type=str, default="en",
        help="Language code for Google Flights (default: en).",
    )
    parser.add_argument(
        "--concurrency", type=int, default=4,
        help="Number of concurrent worker threads (default: 4).",
    )
    parser.add_argument(
        "--delay", type=float, default=0.3,
        help="Delay in seconds between completed requests (default: 0.3).",
    )
    parser.add_argument(
        "--format", choices=["table", "json"], default="table",
        help="Stdout output format: 'table' (Rich CLI) or 'json' (machine-readable, default: table).",
    )
    parser.add_argument(
        "--top", type=int, default=15,
        help="Number of top deals to show in table mode (default: 15).",
    )
    parser.add_argument(
        "--limit", type=int, default=50,
        help="Maximum number of results returned in --format json mode (0 for unlimited, default: 50).",
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Expand airports/dates and print query count without making network requests.",
    )
    parser.add_argument(
        "-q", "--quiet", action="store_true",
        help="Suppress progress output and status messages.",
    )
    parser.add_argument(
        "--open", action="store_true",
        help="Open the cheapest deal in the default web browser.",
    )
    parser.add_argument(
        "--json", type=str,
        help="Write full structured JSON payload to a file.",
    )
    parser.add_argument(
        "--csv", type=str,
        help="Export flight results to a CSV file.",
    )
    parser.add_argument(
        "--html", type=str,
        help="Export flight results to a standalone HTML dashboard.",
    )
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.config:
        config = load_config_from_file(args.config)
    elif args.origins and args.destinations and args.depart:
        origins = parse_airports_list(args.origins)
        destinations = parse_airports_list(args.destinations)
        depart_dates = parse_date_expression(args.depart)
        return_dates = (
            parse_date_expression(args.return_dates) if args.return_dates else [None]
        )

        config = SearchConfig(
            origins=origins,
            destinations=destinations,
            depart_dates=depart_dates,
            return_dates=return_dates,
            currency=args.currency.upper(),
            language=args.language,
            adults=args.adults,
            max_stops=args.stops,
            seat_class=args.seat_class,
            min_stay=args.min_stay,
            max_stay=args.max_stay,
            concurrency=args.concurrency,
            delay_between_requests=args.delay,
        )
    else:
        parser.print_help()
        sys.exit(1)

    engine = SearchEngine(config)
    query_pairs = engine.generate_query_pairs()

    if args.dry_run:
        dry_payload = {
            "dry_run": True,
            "origins": config.origins,
            "destinations": config.destinations,
            "depart_dates": config.depart_dates,
            "return_dates": [r for r in config.return_dates if r is not None],
            "total_queries": len(query_pairs),
            "sample_queries": [p.id for p in query_pairs[:10]],
        }
        print(json.dumps(dry_payload, indent=2, ensure_ascii=False))
        return

    if not query_pairs:
        err_msg = "No valid query combinations generated. Check origins, destinations, dates, and stay constraints."
        if args.format == "json":
            print(json.dumps({"error": err_msg, "results": []}, indent=2))
        else:
            console.print(f"[bold red]{err_msg}[/bold red]")
        sys.exit(1)

    is_json_stdout = args.format == "json"
    quiet = args.quiet or is_json_stdout

    if not quiet:
        print_search_header(config, len(query_pairs))

    start_time = time.time()
    options: List[FlightOption] = []

    if quiet:
        try:
            options = engine.run()
        except KeyboardInterrupt:
            pass
    else:
        with Progress(
            SpinnerColumn(spinner_name="dots"),
            TextColumn("[bold cyan]{task.description}[/bold cyan]"),
            BarColumn(bar_width=40),
            MofNCompleteColumn(),
            TextColumn("•"),
            TimeElapsedColumn(),
            console=console,
        ) as progress:
            task_id = progress.add_task(
                f"Searching flights ({config.concurrency} threads)...",
                total=len(query_pairs),
            )

            def on_progress(pair, completed, total, best_price):
                price_info = f" | Best: {config.currency} {best_price:,.0f}" if best_price else ""
                progress.update(
                    task_id,
                    completed=completed,
                    description=f"Querying {pair.origin}->{pair.destination} ({pair.depart_date}){price_info}",
                )

            try:
                options = engine.run(progress_callback=on_progress)
            except KeyboardInterrupt:
                console.print("\n[bold yellow]Search interrupted. Showing partial results...[/bold yellow]\n")

    elapsed = time.time() - start_time

    if args.json:
        full_payload = build_json_payload(options, config, len(query_pairs), elapsed, limit=None)
        export_to_json(full_payload, args.json, quiet=quiet)
    if args.csv:
        export_to_csv(options, args.csv, quiet=quiet)
    if args.html:
        export_to_html(options, args.html, quiet=quiet)
        if args.open:
            webbrowser.open(os.path.abspath(args.html))

    if is_json_stdout:
        stdout_limit = args.limit if args.limit and args.limit > 0 else None
        payload = build_json_payload(options, config, len(query_pairs), elapsed, limit=stdout_limit)
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return

    console.print(f"\n[bold green]Search completed in {elapsed:.2f}s.[/bold green]\n")
    top_flights = print_best_deals_table(options, top_n=args.top)
    console.print()
    print_price_matrix(options, config)
    console.print()
    print_summary_insights(options, elapsed)
    console.print()
    print_quick_links(top_flights)

    if args.open and top_flights and not args.html:
        best_url = top_flights[0].google_flights_url
        console.print(f"[bold green]Opening cheapest deal in browser:[/bold green] {best_url}")
        webbrowser.open(best_url)


if __name__ == "__main__":
    main()
