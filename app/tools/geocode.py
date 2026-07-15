"""Geocoding and meeting-point maths, backed by OpenStreetMap Nominatim (no key).

``find_meeting_point`` turns two free-text locations into coordinates, computes
the geographic midpoint (so the ``area``/radius fields finally get used), and
reverse-geocodes that midpoint into a real place name — the concrete answer to
"where should these two people actually meet".
"""

from __future__ import annotations

import math

from ..errors import ToolError
from .context import ToolContext

_NOMINATIM_SEARCH = "https://nominatim.openstreetmap.org/search"
_NOMINATIM_REVERSE = "https://nominatim.openstreetmap.org/reverse"


def geocode(context: ToolContext, location: str) -> dict:
    """Resolve a free-text place to ``{lat, lon, display_name}``."""
    if not location or not location.strip():
        raise ToolError("location must be a non-empty string")
    try:
        data = context.http.get_json(
            _NOMINATIM_SEARCH,
            params={"q": location, "format": "json", "limit": 1},
        )
    except Exception as exc:
        raise ToolError(f"geocoding failed for {location!r}: {exc}") from exc

    if not data:
        raise ToolError(f"could not find coordinates for {location!r}")
    top = data[0]
    return {
        "lat": float(top["lat"]),
        "lon": float(top["lon"]),
        "display_name": top.get("display_name", location),
    }


def reverse_geocode(context: ToolContext, lat: float, lon: float) -> str:
    """Resolve coordinates back to a human-readable place name."""
    try:
        data = context.http.get_json(
            _NOMINATIM_REVERSE,
            params={"lat": lat, "lon": lon, "format": "json", "zoom": 14},
        )
    except Exception as exc:
        raise ToolError(f"reverse geocoding failed: {exc}") from exc
    return data.get("display_name", f"{lat:.4f}, {lon:.4f}")


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance between two points in kilometres."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def geographic_midpoint(
    lat1: float, lon1: float, lat2: float, lon2: float
) -> tuple[float, float]:
    """Spherical midpoint of two coordinates (not a naive average of lat/lon)."""
    p1, l1 = math.radians(lat1), math.radians(lon1)
    p2, l2 = math.radians(lat2), math.radians(lon2)
    bx = math.cos(p2) * math.cos(l2 - l1)
    by = math.cos(p2) * math.sin(l2 - l1)
    pm = math.atan2(
        math.sin(p1) + math.sin(p2),
        math.sqrt((math.cos(p1) + bx) ** 2 + by**2),
    )
    lm = l1 + math.atan2(by, math.cos(p1) + bx)
    return math.degrees(pm), math.degrees(lm)


def find_meeting_point(
    context: ToolContext, location_a: str, location_b: str
) -> str:
    """Geocode both people, compute the midpoint, and name it.

    Returns a text block with each person's coordinates, the straight-line
    distance between them, and the reverse-geocoded midpoint (with coordinates
    so it can be fed into the venue/event/weather tools).
    """
    a = geocode(context, location_a)
    b = geocode(context, location_b)
    mlat, mlon = geographic_midpoint(a["lat"], a["lon"], b["lat"], b["lon"])
    distance = haversine_km(a["lat"], a["lon"], b["lat"], b["lon"])
    midpoint_name = reverse_geocode(context, mlat, mlon)
    context.log.info(
        "meeting point: %s <-> %s => midpoint %.4f,%.4f (%.0f km apart)",
        location_a,
        location_b,
        mlat,
        mlon,
        distance,
    )
    return (
        f"Person A location: {a['display_name']} (lat {a['lat']:.4f}, lon {a['lon']:.4f})\n"
        f"Person B location: {b['display_name']} (lat {b['lat']:.4f}, lon {b['lon']:.4f})\n"
        f"Straight-line distance between them: {distance:.0f} km\n"
        f"Suggested midpoint: {midpoint_name}\n"
        f"Midpoint coordinates: lat {mlat:.5f}, lon {mlon:.5f} "
        f"(use these with find_venues / find_local_events / get_weather)"
    )
