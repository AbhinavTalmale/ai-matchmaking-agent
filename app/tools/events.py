"""Live event lookup near a point.

Primary source: Ticketmaster Discovery API (free tier, requires a key). If no key
is configured, the tool gracefully falls back to a web search for events near the
reverse-geocoded place — so the agent still works with zero extra setup.
"""

from __future__ import annotations

from ..errors import ToolError
from .context import ToolContext
from .geocode import reverse_geocode
from .web_search import web_search

_TICKETMASTER_URL = "https://app.ticketmaster.com/discovery/v2/events.json"


def _via_ticketmaster(
    context: ToolContext,
    latitude: float,
    longitude: float,
    radius_km: float,
    keyword: str | None,
) -> str:
    params = {
        "apikey": context.settings.ticketmaster_api_key,
        "latlong": f"{latitude},{longitude}",
        "radius": int(max(radius_km, 1)),
        "unit": "km",
        "size": 10,
        "sort": "date,asc",
    }
    if keyword:
        params["keyword"] = keyword
    try:
        data = context.http.get_json(_TICKETMASTER_URL, params=params)
    except Exception as exc:
        raise ToolError(f"event lookup failed: {exc}") from exc

    events = (data.get("_embedded") or {}).get("events") or []
    if not events:
        return f"No ticketed events found within {radius_km:g} km."

    lines = []
    for ev in events:
        name = ev.get("name", "Untitled event")
        date = (ev.get("dates") or {}).get("start", {}).get("localDate", "date TBA")
        venue = (
            (ev.get("_embedded") or {}).get("venues", [{}])[0].get("name", "venue TBA")
        )
        lines.append(f"- {name} — {date} @ {venue}")
    return "Upcoming events:\n" + "\n".join(lines)


def find_local_events(
    context: ToolContext,
    latitude: float,
    longitude: float,
    radius_km: float = 25.0,
    keyword: str | None = None,
) -> str:
    """Find upcoming events near a point (Ticketmaster, or web-search fallback)."""
    context.log.info(
        "find_local_events near %.4f,%.4f (keyword=%s, ticketmaster=%s)",
        latitude,
        longitude,
        keyword,
        context.settings.events_enabled,
    )
    if context.settings.events_enabled:
        return _via_ticketmaster(context, latitude, longitude, radius_km, keyword)

    # Fallback: reverse-geocode to a place name, then web search for events there.
    place = reverse_geocode(context, latitude, longitude)
    query = f"upcoming {keyword + ' ' if keyword else ''}events near {place} this month"
    digest = web_search(context, query, max_results=4)
    return f"(No Ticketmaster key set — results via web search for {place})\n{digest}"
