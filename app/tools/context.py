"""Shared context passed to every tool call.

Bundles configuration, the HTTP client, and a logger so tool functions stay
simple ``(context, **model_args) -> str`` callables.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..config import Settings
from ..logging_setup import get_logger
from .http import HttpClient


@dataclass
class ToolContext:
    settings: Settings
    http: HttpClient
    log = get_logger("tools")

    @classmethod
    def from_settings(cls, settings: Settings) -> "ToolContext":
        return cls(
            settings=settings,
            http=HttpClient(
                timeout=settings.http_timeout, user_agent=settings.user_agent
            ),
        )

    def close(self) -> None:
        self.http.close()
