"""Web search tool, backed by Tavily.

General-purpose research fallback: interests, behaviour patterns, "best X in Y",
and (when no Ticketmaster key is configured) live-event lookups.
"""

from __future__ import annotations

from tavily import TavilyClient

from ..errors import ToolError
from .context import ToolContext

_client_cache: dict[str, TavilyClient] = {}


def _client(context: ToolContext) -> TavilyClient:
    key = context.settings.tavily_api_key
    if key not in _client_cache:
        _client_cache[key] = TavilyClient(api_key=key)
    return _client_cache[key]


def web_search(context: ToolContext, search_query: str, max_results: int = 3) -> str:
    """Search the web and return a compact text digest of the top results."""
    if not search_query or not search_query.strip():
        raise ToolError("search_query must be a non-empty string")

    context.log.info("web_search: %s", search_query)
    try:
        response = _client(context).search(query=search_query, max_results=max_results)
    except Exception as exc:  # tavily raises assorted exception types
        raise ToolError(f"web search failed: {exc}") from exc

    results = response.get("results") or []
    if not results:
        return f"No web results found for {search_query!r}."

    return "\n\n".join(
        f"{r.get('title', 'Untitled')}: {r.get('content', '').strip()}"
        for r in results
    )
