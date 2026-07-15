"""Tool registry: the JSON schemas Claude sees, plus a dispatcher that runs the
matching Python function.

Adding a tool = write the function, add one entry to ``_TOOLS`` and one schema to
``TOOL_SCHEMAS``. Everything else (the agent loop, error handling) is generic.
"""

from __future__ import annotations

from ..errors import ToolError
from .context import ToolContext
from .events import find_local_events
from .geocode import find_meeting_point
from .venues import CATEGORIES, find_venues
from .weather import get_weather
from .web_search import web_search

__all__ = ["ToolContext", "TOOL_SCHEMAS", "dispatch"]

# name -> callable(context, **tool_input)
_TOOLS = {
    "web_search": web_search,
    "find_meeting_point": find_meeting_point,
    "find_venues": find_venues,
    "find_local_events": find_local_events,
    "get_weather": get_weather,
}

TOOL_SCHEMAS = [
    {
        "name": "web_search",
        "description": (
            "Search the web for information about a person's interests, hobbies, "
            "behaviour patterns, or local activities. Use for open-ended research."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "search_query": {
                    "type": "string",
                    "description": "The search query to run.",
                }
            },
            "required": ["search_query"],
        },
    },
    {
        "name": "find_meeting_point",
        "description": (
            "Geocode two people's locations and compute a real midpoint to meet at. "
            "Returns each person's coordinates, the distance between them, and the "
            "reverse-geocoded midpoint WITH coordinates. Call this first, then feed "
            "the midpoint coordinates into find_venues / find_local_events / get_weather."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "location_a": {"type": "string", "description": "First person's location."},
                "location_b": {"type": "string", "description": "Second person's location."},
            },
            "required": ["location_a", "location_b"],
        },
    },
    {
        "name": "find_venues",
        "description": (
            "Find real, named venues of a category near a coordinate using "
            "OpenStreetMap. Use the midpoint coordinates from find_meeting_point."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "latitude": {"type": "number"},
                "longitude": {"type": "number"},
                "category": {
                    "type": "string",
                    "enum": CATEGORIES,
                    "description": "Type of venue to search for.",
                },
                "radius_km": {
                    "type": "number",
                    "description": "Search radius in km (default 25).",
                },
            },
            "required": ["latitude", "longitude", "category"],
        },
    },
    {
        "name": "find_local_events",
        "description": (
            "Find upcoming real events (concerts, shows, exhibitions) near a "
            "coordinate. Use the midpoint coordinates from find_meeting_point."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "latitude": {"type": "number"},
                "longitude": {"type": "number"},
                "radius_km": {"type": "number", "description": "Search radius in km."},
                "keyword": {
                    "type": "string",
                    "description": "Optional keyword to narrow events (e.g. 'music').",
                },
            },
            "required": ["latitude", "longitude"],
        },
    },
    {
        "name": "get_weather",
        "description": (
            "Get a multi-day weather forecast for a coordinate, to judge whether "
            "outdoor date ideas make sense. Use the midpoint coordinates."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "latitude": {"type": "number"},
                "longitude": {"type": "number"},
                "days": {"type": "integer", "description": "Forecast days (1-7)."},
            },
            "required": ["latitude", "longitude"],
        },
    },
]


def dispatch(context: ToolContext, name: str, tool_input: dict) -> str:
    """Run tool ``name`` with the model-provided input and return its text result.

    Raises:
        ToolError: for an unknown tool, bad arguments, or a tool-internal failure.
    """
    func = _TOOLS.get(name)
    if func is None:
        raise ToolError(f"unknown tool: {name}")
    try:
        return func(context, **tool_input)
    except ToolError:
        raise
    except TypeError as exc:
        # bad / missing arguments from the model
        raise ToolError(f"invalid arguments for {name}: {exc}") from exc
    except Exception as exc:  # defensive: never let a tool crash the whole run
        raise ToolError(f"{name} failed unexpectedly: {exc}") from exc
