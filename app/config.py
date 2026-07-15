"""Configuration loading and validation.

All tunable values live here so nothing is hardcoded deep in the code. Settings
are read once from the environment (populated from a ``.env`` file if present)
into a single frozen ``Settings`` object that the rest of the app imports.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

from .errors import ConfigError

# Load .env into the process environment (no-op if the file is absent).
load_dotenv()

REQUIRED_KEYS = ("ANTHROPIC_API_KEY", "TAVILY_API_KEY")


def _get(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name, default)
    return value.strip() if isinstance(value, str) else value


def _get_float(name: str, default: float) -> float:
    raw = _get(name)
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} must be a number, got {raw!r}") from exc


def _get_int(name: str, default: int) -> int:
    raw = _get(name)
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} must be an integer, got {raw!r}") from exc


@dataclass(frozen=True)
class Settings:
    anthropic_api_key: str
    tavily_api_key: str
    ticketmaster_api_key: str | None
    model: str
    default_search_radius_km: float
    agent_max_iterations: int
    log_level: str
    http_timeout: float
    user_agent: str

    @property
    def events_enabled(self) -> bool:
        """True when a Ticketmaster key is configured; otherwise events fall back
        to web search."""
        return bool(self.ticketmaster_api_key)


def load_settings() -> Settings:
    """Read and validate configuration from the environment.

    Raises:
        ConfigError: if a required key is missing or a numeric tunable is invalid.
    """
    missing = [key for key in REQUIRED_KEYS if not _get(key)]
    if missing:
        raise ConfigError(
            "Missing required environment variable(s): "
            + ", ".join(missing)
            + ". Copy .env.example to .env and fill them in."
        )

    return Settings(
        anthropic_api_key=_get("ANTHROPIC_API_KEY"),
        tavily_api_key=_get("TAVILY_API_KEY"),
        ticketmaster_api_key=_get("TICKETMASTER_API_KEY") or None,
        model=_get("ANTHROPIC_MODEL", "claude-opus-4-8"),
        default_search_radius_km=_get_float("DEFAULT_SEARCH_RADIUS_KM", 25.0),
        agent_max_iterations=_get_int("AGENT_MAX_ITERATIONS", 8),
        log_level=_get("LOG_LEVEL", "INFO").upper(),
        http_timeout=_get_float("HTTP_TIMEOUT", 20.0),
        user_agent=_get(
            "HTTP_USER_AGENT",
            "matchmaking-agent/1.0 (https://github.com/; contact via app)",
        ),
    )
