import sys
from typing import Dict, List, Optional, Tuple

from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from find_flights.models import FlightOption, SearchConfig

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

console = Console(highlight=False)


def format_date_short(iso_date: Optional[str]) -> str:
    """Format YYYY-MM-DD to MM-DD."""
    if not iso_date:
        return "-"
    try:
        parts = iso_date.split("-")
        return f"{parts[1]}-{parts[2]}"
    except Exception:
        return iso_date


def format_currency(val: float, currency: str) -> str:
    if currency == "BRL":
        return f"R$ {val:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    if currency == "USD":
        return f"${val:,.2f}"
    if currency == "EUR":
        return f"€{val:,.2f}"
    return f"{currency} {val:,.2f}"


def print_search_header(config: SearchConfig, total_combinations: int) -> None:
    """Render a header panel with search parameters."""
    origins_str = ", ".join(config.origins)
    dest_str = ", ".join(config.destinations)
    dep_str = ", ".join(config.depart_dates)
    ret_str = (
        ", ".join(r for r in config.return_dates if r)
        if any(config.return_dates)
        else "One-Way"
    )

    info_text = (
        f"[bold cyan]Origins:[/bold cyan] [white]{origins_str}[/white]  |  "
        f"[bold cyan]Destinations:[/bold cyan] [white]{dest_str}[/white]\n"
        f"[bold cyan]Depart:[/bold cyan] [yellow]{dep_str}[/yellow]  |  "
        f"[bold cyan]Return:[/bold cyan] [yellow]{ret_str}[/yellow]\n"
        f"[bold cyan]Queries:[/bold cyan] [bold green]{total_combinations}[/bold green]  |  "
        f"[bold cyan]Currency:[/bold cyan] {config.currency}  |  "
        f"[bold cyan]Cabin:[/bold cyan] {config.seat_class.capitalize()}  |  "
        f"[bold cyan]Adults:[/bold cyan] {config.adults}"
    )

    panel = Panel(
        info_text,
        title="[bold magenta]Find-Flight — Multi-Origin & Flexible-Date Search[/bold magenta]",
        subtitle="[dim]Powered by Google Flights Protobuf TFS[/dim]",
        border_style="cyan",
        box=box.ROUNDED,
    )
    console.print(panel)


def print_best_deals_table(options: List[FlightOption], top_n: int = 15) -> List[FlightOption]:
    """Print the ranked list of flight deals and return the displayed top options."""
    if not options:
        console.print("\n[bold red]No flights found for the specified combinations.[/bold red]\n")
        return []

    table = Table(
        title=f"Top {min(top_n, len(options))} Best Deals (Sorted by Lowest Price)",
        box=box.ROUNDED,
        header_style="bold white on navy_blue",
        title_style="bold green",
        show_lines=True,
    )

    table.add_column("#", justify="center", style="dim", width=3)
    table.add_column("Price", justify="right", style="bold green", min_width=12)
    table.add_column("Route", justify="center", style="bold cyan", min_width=11)
    table.add_column("Depart", justify="center", style="yellow", min_width=10)
    table.add_column("Return", justify="center", style="yellow", min_width=10)
    table.add_column("Airlines", justify="left", style="white", min_width=12)
    table.add_column("Stops", justify="center", min_width=9)
    table.add_column("Duration", justify="center", style="dim", min_width=8)
    table.add_column("Google Flights Link", justify="left", style="cyan")

    seen_keys = set()
    displayed_count = 0
    top_flights: List[FlightOption] = []

    for opt in options:
        key = (
            opt.origin,
            opt.destination,
            opt.depart_date,
            opt.return_date,
            opt.price,
            opt.airlines_label,
        )
        if key in seen_keys:
            continue
        seen_keys.add(key)
        displayed_count += 1
        top_flights.append(opt)

        stops_color = "green" if opt.stops == 0 else ("yellow" if opt.stops == 1 else "red")
        stops_str = f"[{stops_color}]{opt.stops_label}[/{stops_color}]"

        table.add_row(
            str(displayed_count),
            opt.formatted_price,
            f"{opt.origin} -> {opt.destination}",
            opt.depart_date,
            opt.return_date or "-",
            opt.airlines_label,
            stops_str,
            opt.formatted_duration,
            f"[link={opt.google_flights_url}]{opt.google_flights_url}[/link]",
        )

        if displayed_count >= top_n:
            break

    console.print(table)
    return top_flights


def print_quick_links(top_flights: List[FlightOption]) -> None:
    """Print numbered direct links for top results."""
    if not top_flights:
        return

    console.print("\n[bold cyan]Direct Google Flights Booking Links:[/bold cyan]")
    for i, opt in enumerate(top_flights[:5], 1):
        ret = f" to {opt.return_date}" if opt.return_date else ""
        console.print(
            f"  [bold green][{i}][/bold green] [bold white]{opt.origin}->{opt.destination}[/bold white] "
            f"({opt.depart_date}{ret}) - [bold yellow]{opt.formatted_price}[/bold yellow]:\n"
            f"      [underline blue]{opt.google_flights_url}[/underline blue]\n"
        )


def print_price_matrix(options: List[FlightOption], config: SearchConfig) -> None:
    """Render a 2D comparative price matrix: Origins vs Date Pairs."""
    if not options:
        return

    date_pairs: List[Tuple[str, Optional[str]]] = []
    seen_dp = set()
    for opt in options:
        dp = (opt.depart_date, opt.return_date)
        if dp not in seen_dp:
            seen_dp.add(dp)
            date_pairs.append(dp)
    date_pairs.sort(key=lambda x: (x[0], x[1] or ""))

    if (len(date_pairs) <= 1 and len(config.origins) <= 1) or len(date_pairs) > 10:
        return

    min_prices: Dict[Tuple[str, str, Optional[str]], float] = {}
    for opt in options:
        key = (opt.origin, opt.depart_date, opt.return_date)
        if key not in min_prices or opt.price < min_prices[key]:
            min_prices[key] = opt.price

    all_prices = list(min_prices.values())
    if not all_prices:
        return

    global_min = min(all_prices)

    matrix_table = Table(
        title="Comparative Price Matrix (Lowest Fare by Origin & Dates)",
        box=box.DOUBLE_EDGE,
        header_style="bold white on dark_blue",
        title_style="bold magenta",
        show_lines=True,
    )

    matrix_table.add_column("Origin", justify="center", style="bold cyan", width=10)

    for dep, ret in date_pairs:
        col_name = (
            f"{format_date_short(dep)} -> {format_date_short(ret)}"
            if ret
            else f"Dep {format_date_short(dep)}"
        )
        matrix_table.add_column(col_name, justify="center", width=15)

    for orig in config.origins:
        row_cells = [f"[bold cyan]{orig}[/bold cyan]"]
        for dep, ret in date_pairs:
            price = min_prices.get((orig, dep, ret))
            if price is not None:
                formatted = format_currency(price, config.currency)
                if price == global_min:
                    cell_text = f"[bold white on dark_green] {formatted} * [/bold white on dark_green]"
                elif price <= global_min * 1.15:
                    cell_text = f"[bold green]{formatted}[/bold green]"
                elif price <= global_min * 1.35:
                    cell_text = f"[yellow]{formatted}[/yellow]"
                else:
                    cell_text = f"[dim red]{formatted}[/dim red]"
            else:
                cell_text = "[dim]-[/dim]"
            row_cells.append(cell_text)
        matrix_table.add_row(*row_cells)

    console.print(matrix_table)


def print_summary_insights(options: List[FlightOption], elapsed_seconds: float) -> None:
    """Print executive summary metrics."""
    if not options:
        return

    prices = [o.price for o in options]
    min_price = min(prices)
    max_price = max(prices)
    avg_price = sum(prices) / len(prices)
    best_option = options[0]

    savings = max_price - min_price
    savings_pct = (savings / max_price) * 100 if max_price > 0 else 0
    curr = best_option.currency

    ret_label = f" | Return: {best_option.return_date}" if best_option.return_date else " | One-Way"
    summary_text = (
        f"[bold green]Lowest Price:[/bold green] "
        f"[bold white on dark_green] {format_currency(min_price, curr)} [/bold white on dark_green] "
        f"({best_option.origin} -> {best_option.destination} | Depart: {best_option.depart_date}{ret_label})\n"
        f"[bold yellow]Average Price:[/bold yellow] {format_currency(avg_price, curr)}  |  "
        f"[bold red]Highest Price:[/bold red] {format_currency(max_price, curr)}\n"
        f"[bold cyan]Potential Savings:[/bold cyan] "
        f"[bold green]{format_currency(savings, curr)} ({savings_pct:.1f}%)[/bold green]\n"
        f"[dim]Elapsed: {elapsed_seconds:.2f}s | Options analyzed: {len(options)}[/dim]"
    )

    console.print(
        Panel(
            summary_text,
            title="[bold yellow]Search Summary & Insights[/bold yellow]",
            border_style="green",
            box=box.ROUNDED,
        )
    )
