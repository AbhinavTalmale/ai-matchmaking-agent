# Roadmap

## Goal

Turn the original single-file prototype into a clean, portfolio-grade AI agent:
real tools, project context docs, and full production hardening — no frontend, the
agent is the point.

## Done (v1)

- Refactored the single `main.py` into an `app/` package.
- Added real tools on free / near-zero-cost APIs: geocoding + midpoint
  (Nominatim), venues (Overpass), events (Ticketmaster + web-search fallback),
  weather (Open-Meteo), plus the hardened Tavily web search.
- Profile intake in its own module: JSON file / interactive / demo.
- Hardening: config + validation, structured logging, typed exceptions, HTTP
  retries/backoff, SDK auto-retry, graceful tool-error handling.
- Modernized API usage: `messages.parse` structured output, adaptive thinking +
  effort, prompt caching, config-driven model.
- Context docs (`docs/AGENT.md`, this file, `docs/TASKS.md`), tunable prompts,
  README usage guide, and a mocked test suite.

## Possible next steps

- Batch mode: score one profile against many candidates.
- Cache geocoding results to disk to cut repeat Nominatim calls.
- Optional thin FastAPI wrapper around `invoke_agent` if an HTTP surface is ever
  wanted (kept out of scope for now — the agent is the focus).
- Richer venue ranking (distance, rating) and dedupe across categories.
