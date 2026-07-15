"""Tool tests. All HTTP is mocked with respx; Tavily is monkeypatched."""

from __future__ import annotations

import httpx
import pytest
import respx

from app.errors import ToolError
from app.tools import dispatch
from app.tools.events import _TICKETMASTER_URL, find_local_events
from app.tools.geocode import (
    _NOMINATIM_REVERSE,
    _NOMINATIM_SEARCH,
    find_meeting_point,
    geographic_midpoint,
    haversine_km,
)
from app.tools.venues import _OVERPASS_URL, find_venues
from app.tools.weather import _OPEN_METEO_URL, get_weather


# --- pure functions (no HTTP) ---


def test_haversine_zero_distance():
    assert haversine_km(18.5, 73.8, 18.5, 73.8) == pytest.approx(0.0, abs=1e-6)


def test_midpoint_between_two_points_is_between_them():
    mlat, mlon = geographic_midpoint(18.52, 73.85, 19.07, 72.87)
    assert 18.5 < mlat < 19.1
    assert 72.8 < mlon < 73.9


# --- geocoding / meeting point ---


@respx.mock
def test_find_meeting_point(tool_context):
    def search(request):
        q = request.url.params.get("q")
        if q == "Pune":
            return httpx.Response(
                200, json=[{"lat": "18.52", "lon": "73.85", "display_name": "Pune, India"}]
            )
        return httpx.Response(
            200, json=[{"lat": "19.07", "lon": "72.87", "display_name": "Mumbai, India"}]
        )

    respx.get(_NOMINATIM_SEARCH).mock(side_effect=search)
    respx.get(_NOMINATIM_REVERSE).mock(
        return_value=httpx.Response(200, json={"display_name": "Midpoint Town"})
    )

    text = find_meeting_point(tool_context, "Pune", "Mumbai")
    assert "Pune, India" in text
    assert "Mumbai, India" in text
    assert "Midpoint Town" in text
    assert "Straight-line distance" in text


@respx.mock
def test_geocode_not_found_raises(tool_context):
    respx.get(_NOMINATIM_SEARCH).mock(return_value=httpx.Response(200, json=[]))
    with pytest.raises(ToolError):
        find_meeting_point(tool_context, "Nowhere", "Elsewhere")


# --- venues ---


@respx.mock
def test_find_venues_dedupes_and_lists(tool_context):
    respx.post(_OVERPASS_URL).mock(
        return_value=httpx.Response(
            200,
            json={
                "elements": [
                    {"tags": {"name": "Cafe A"}},
                    {"tags": {"name": "Cafe A"}},  # duplicate
                    {"tags": {"name": "Cafe B"}},
                    {"tags": {}},  # unnamed, skipped
                ]
            },
        )
    )
    text = find_venues(tool_context, 18.7, 73.4, "cafe", radius_km=10)
    assert "Cafe A" in text and "Cafe B" in text
    assert text.count("Cafe A") == 1


def test_find_venues_unknown_category(tool_context):
    with pytest.raises(ToolError):
        find_venues(tool_context, 18.7, 73.4, "nightclub")


# --- weather ---


@respx.mock
def test_get_weather(tool_context):
    respx.get(_OPEN_METEO_URL).mock(
        return_value=httpx.Response(
            200,
            json={
                "daily": {
                    "time": ["2026-07-15", "2026-07-16"],
                    "weathercode": [61, 3],
                    "temperature_2m_max": [30, 28],
                    "temperature_2m_min": [24, 23],
                    "precipitation_probability_max": [80, 40],
                }
            },
        )
    )
    text = get_weather(tool_context, 18.7, 73.4)
    assert "2026-07-15" in text
    assert "light rain" in text
    assert "overcast" in text


# --- events (fallback path: no Ticketmaster key in the test settings) ---


@respx.mock
def test_find_local_events_fallback_to_web_search(tool_context, monkeypatch):
    respx.get(_NOMINATIM_REVERSE).mock(
        return_value=httpx.Response(200, json={"display_name": "Lonavala"})
    )

    class FakeTavily:
        def search(self, query, max_results=3):
            return {"results": [{"title": "Fair", "content": "A local fair in Lonavala"}]}

    # NB: the re-exported `web_search` function shadows its own submodule in the
    # package namespace, so fetch the real module object from sys.modules.
    import sys

    web_search_mod = sys.modules["app.tools.web_search"]
    monkeypatch.setattr(web_search_mod, "_client", lambda ctx: FakeTavily())

    text = find_local_events(tool_context, 18.75, 73.4)
    assert "web search" in text.lower()
    assert "Lonavala" in text
    assert "Fair" in text


@respx.mock
def test_find_local_events_ticketmaster(settings):
    # Enable the Ticketmaster path with a fresh context (Settings is frozen).
    from dataclasses import replace

    from app.tools.context import ToolContext

    ctx = ToolContext.from_settings(replace(settings, ticketmaster_api_key="tm-key"))
    respx.get(_TICKETMASTER_URL).mock(
        return_value=httpx.Response(
            200,
            json={
                "_embedded": {
                    "events": [
                        {
                            "name": "Jazz Night",
                            "dates": {"start": {"localDate": "2026-07-20"}},
                            "_embedded": {"venues": [{"name": "Blue Hall"}]},
                        }
                    ]
                }
            },
        )
    )
    try:
        text = find_local_events(ctx, 18.75, 73.4)
    finally:
        ctx.close()
    assert "Jazz Night" in text
    assert "Blue Hall" in text
    assert "2026-07-20" in text


# --- dispatch ---


def test_dispatch_unknown_tool(tool_context):
    with pytest.raises(ToolError):
        dispatch(tool_context, "does_not_exist", {})


@respx.mock
def test_dispatch_routes_to_tool(tool_context):
    respx.get(_OPEN_METEO_URL).mock(
        return_value=httpx.Response(
            200,
            json={
                "daily": {
                    "time": ["2026-07-15"],
                    "weathercode": [0],
                    "temperature_2m_max": [31],
                    "temperature_2m_min": [22],
                    "precipitation_probability_max": [5],
                }
            },
        )
    )
    text = dispatch(tool_context, "get_weather", {"latitude": 18.7, "longitude": 73.4})
    assert "clear sky" in text
