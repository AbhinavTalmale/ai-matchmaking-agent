"""Pretty terminal rendering of the matchmaking result (using ``rich``).

Kept separate from logging: logs are the operational trace, this is the polished
user-facing output (and what you'd screenshot for a writeup).
"""

from __future__ import annotations

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from .schemas import MatchmakingOutput, Profile

_console = Console()


def _score_color(score: float) -> str:
    if score >= 80:
        return "bright_green"
    if score >= 60:
        return "green"
    if score >= 40:
        return "yellow"
    return "red"


def render_result(
    result: MatchmakingOutput, profile_a: Profile, profile_b: Profile
) -> None:
    color = _score_color(result.compatibility_score)
    _console.print()
    _console.rule(f"[bold]{profile_a.name} [dim]&[/dim] {profile_b.name}[/bold]")

    table = Table(show_header=False, box=None, padding=(0, 2))
    table.add_column(style="bold cyan")
    table.add_column()
    table.add_row(
        "Compatibility",
        f"[{color}]{result.compatibility_score:g}/100[/{color}]",
    )
    table.add_row("Shared interests", ", ".join(result.compatible_interests) or "—")
    table.add_row("Where to meet", result.common_location)
    table.add_row("Age range", result.compatible_age_range)
    _console.print(table)

    _console.print(
        Panel(result.compatibility_summary, title="Summary", border_style=color)
    )

    dates = "\n".join(f"{i}. {s}" for i, s in enumerate(result.date_suggestions, 1))
    _console.print(Panel(dates or "—", title="Date ideas", border_style="magenta"))
    _console.print()


def print_error(message: str) -> None:
    _console.print(f"[bold red]Error:[/bold red] {message}")
