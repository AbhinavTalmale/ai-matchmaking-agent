"""Shared HTTP client with timeouts, a descriptive User-Agent, and retry/backoff.

Every external tool (Nominatim, Overpass, Ticketmaster, Open-Meteo) goes through
this so retries, timeouts, and the polite User-Agent header are configured in one
place. Nominatim in particular requires a real User-Agent and tolerates only
modest request rates.
"""

from __future__ import annotations

import httpx
from tenacity import (
    retry,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential,
)

_RETRYABLE_STATUS = {429, 500, 502, 503, 504}


def _should_retry(exc: BaseException) -> bool:
    if isinstance(exc, (httpx.TransportError, httpx.TimeoutException)):
        return True
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code in _RETRYABLE_STATUS
    return False


_retry = retry(
    reraise=True,
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=0.5, max=8),
    retry=retry_if_exception(_should_retry),
)


class HttpClient:
    """Thin wrapper over ``httpx.Client`` that adds retries and JSON helpers."""

    def __init__(self, timeout: float, user_agent: str) -> None:
        self._client = httpx.Client(
            timeout=timeout,
            headers={"User-Agent": user_agent, "Accept-Language": "en"},
            follow_redirects=True,
        )

    @_retry
    def get_json(self, url: str, *, params: dict | None = None) -> object:
        resp = self._client.get(url, params=params)
        resp.raise_for_status()
        return resp.json()

    @_retry
    def post_json(self, url: str, *, data: dict | None = None) -> object:
        resp = self._client.post(url, data=data)
        resp.raise_for_status()
        return resp.json()

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "HttpClient":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()
