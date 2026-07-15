"""Real venue lookup near a point, backed by the OpenStreetMap Overpass API (no key).

Turns coordinates + a category into an actual list of nearby named places, so
date suggestions can reference real restaurants/cafes/parks/museums instead of
generic ideas.
"""

from __future__ import annotations

from ..errors import ToolError
from .context import ToolContext

_OVERPASS_URL = "https://overpass-api.de/api/interpreter"

# category -> list of (osm_key, osm_value) tag filters to match
_CATEGORY_TAGS: dict[str, list[tuple[str, str]]] = {
    "restaurant": [("amenity", "restaurant")],
    "cafe": [("amenity", "cafe")],
    "bar": [("amenity", "bar"), ("amenity", "pub")],
    "park": [("leisure", "park")],
    "museum": [("tourism", "museum")],
    "cinema": [("amenity", "cinema")],
    "art_gallery": [("tourism", "gallery")],
}

CATEGORIES = sorted(_CATEGORY_TAGS)


def _build_query(lat: float, lon: float, radius_m: int, category: str) -> str:
    tags = _CATEGORY_TAGS[category]
    clauses = []
    for key, value in tags:
        for element in ("node", "way"):
            clauses.append(f'{element}["{key}"="{value}"](around:{radius_m},{lat},{lon});')
    body = "\n  ".join(clauses)
    return f"[out:json][timeout:25];\n(\n  {body}\n);\nout center 20;"


def find_venues(
    context: ToolContext,
    latitude: float,
    longitude: float,
    category: str,
    radius_km: float = 25.0,
) -> str:
    """List named venues of ``category`` within ``radius_km`` of the point."""
    category = (category or "").strip().lower()
    if category not in _CATEGORY_TAGS:
        raise ToolError(
            f"unknown category {category!r}; choose one of: {', '.join(CATEGORIES)}"
        )
    radius_m = int(max(radius_km, 0.5) * 1000)
    query = _build_query(latitude, longitude, radius_m, category)

    context.log.info(
        "find_venues: %s within %.0f km of %.4f,%.4f",
        category,
        radius_km,
        latitude,
        longitude,
    )
    try:
        data = context.http.post_json(_OVERPASS_URL, data={"data": query})
    except Exception as exc:
        raise ToolError(f"venue lookup failed: {exc}") from exc

    names: list[str] = []
    seen: set[str] = set()
    for element in data.get("elements", []):
        name = (element.get("tags") or {}).get("name")
        if name and name not in seen:
            seen.add(name)
            names.append(name)
        if len(names) >= 12:
            break

    if not names:
        return (
            f"No {category} venues found within {radius_km:g} km of "
            f"{latitude:.4f}, {longitude:.4f}."
        )
    listed = "\n".join(f"- {n}" for n in names)
    return f"{category.capitalize()} venues within {radius_km:g} km:\n{listed}"
