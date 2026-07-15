"""Weather forecast near a point, backed by Open-Meteo (completely free, no key).

Lets the agent make outdoor-vs-indoor date suggestions that are seasonally
sensible rather than generic.
"""

from __future__ import annotations

from ..errors import ToolError
from .context import ToolContext

_OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"

# Open-Meteo WMO weather codes -> short description
_WEATHER_CODES: dict[int, str] = {
    0: "clear sky",
    1: "mainly clear",
    2: "partly cloudy",
    3: "overcast",
    45: "fog",
    48: "depositing rime fog",
    51: "light drizzle",
    53: "drizzle",
    55: "dense drizzle",
    61: "light rain",
    63: "rain",
    65: "heavy rain",
    71: "light snow",
    73: "snow",
    75: "heavy snow",
    80: "rain showers",
    81: "rain showers",
    82: "violent rain showers",
    95: "thunderstorm",
    96: "thunderstorm with hail",
    99: "thunderstorm with heavy hail",
}


def get_weather(
    context: ToolContext, latitude: float, longitude: float, days: int = 5
) -> str:
    """Return a short multi-day forecast for the given point."""
    days = max(1, min(days, 7))
    context.log.info("get_weather near %.4f,%.4f (%d days)", latitude, longitude, days)
    try:
        data = context.http.get_json(
            _OPEN_METEO_URL,
            params={
                "latitude": latitude,
                "longitude": longitude,
                "daily": "weathercode,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
                "forecast_days": days,
                "timezone": "auto",
            },
        )
    except Exception as exc:
        raise ToolError(f"weather lookup failed: {exc}") from exc

    daily = data.get("daily") or {}
    dates = daily.get("time") or []
    if not dates:
        return "No forecast data available for this location."

    codes = daily.get("weathercode", [])
    tmax = daily.get("temperature_2m_max", [])
    tmin = daily.get("temperature_2m_min", [])
    pop = daily.get("precipitation_probability_max", [])

    lines = []
    for i, date in enumerate(dates):
        desc = _WEATHER_CODES.get(codes[i] if i < len(codes) else -1, "unknown")
        hi = tmax[i] if i < len(tmax) else "?"
        lo = tmin[i] if i < len(tmin) else "?"
        rain = pop[i] if i < len(pop) else "?"
        lines.append(f"- {date}: {desc}, {lo}-{hi}°C, {rain}% chance of precipitation")
    return "Forecast:\n" + "\n".join(lines)
