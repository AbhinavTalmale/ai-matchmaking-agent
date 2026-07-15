# The Matchmaking Agent

## What it is

An AI agent that takes **two people's profiles** and returns a **structured
compatibility report** — a score, shared interests, a concrete place to meet, an
age-range fit, an honest summary, and specific date ideas. Instead of guessing,
the agent uses real-world tools (maps, venues, events, weather, web search) to
ground its recommendations.

Claude is the reasoning engine: it decides *which* tools to call and *how often*,
then produces the final answer in a fixed schema.

## Flow

```
two Profiles
     │
     ▼
initial user message  ──►  Claude (system prompt + rubric, tools available)
     ▲                          │
     │                          ▼  stop_reason == tool_use?
tool_result blocks  ◄──  run tool(s):  find_meeting_point / find_venues /
     │                                 find_local_events / get_weather / web_search
     └──────────────────────────┘  (loop until the model stops calling tools,
                                     capped at AGENT_MAX_ITERATIONS)
     │
     ▼
final structured-output call  ──►  MatchmakingOutput (validated by Pydantic)
     │
     ▼
pretty terminal report
```

## Tools

| Tool | Source | Key? | Purpose |
|------|--------|------|---------|
| `find_meeting_point` | OpenStreetMap Nominatim | no | Geocode both people, compute the real midpoint, name it. Call first. |
| `find_venues` | OpenStreetMap Overpass | no | Real named venues (restaurant/cafe/bar/park/museum/cinema/gallery) near a point. |
| `find_local_events` | Ticketmaster Discovery (→ web search fallback) | optional | Upcoming real events near a point. |
| `get_weather` | Open-Meteo | no | Multi-day forecast, so outdoor ideas make sense. |
| `web_search` | Tavily | yes | Open-ended research + the events fallback. |

Only `ANTHROPIC_API_KEY` and `TAVILY_API_KEY` are required; everything else is
free/no-key or degrades gracefully.

## Schemas

**Input — `Profile`** (`app/schemas.py`): `name`, `bio`, `age`, `interests[]`,
`location`, `what_are_you_looking_for[]`, `what_age_range_are_you_looking_for`,
`area` (travel radius in km).

**Output — `MatchmakingOutput`**: `compatibility_score` (0-100),
`compatible_interests[]`, `common_location`, `compatible_age_range`,
`compatibility_summary`, `date_suggestions[]`.

## Code map

| Path | Responsibility |
|------|----------------|
| `main.py` | CLI entrypoint (argparse → intake → agent → display) |
| `app/config.py` | Env loading + validation (`Settings`) |
| `app/schemas.py` | `Profile`, `MatchmakingOutput` |
| `app/io_profiles.py` | Profile intake: JSON / interactive / demo |
| `app/prompts.py` | Loads `prompts/*.md` |
| `app/agent.py` | The agentic loop + structured-output call |
| `app/tools/` | One module per tool + registry + shared HTTP |
| `app/display.py` | `rich` terminal rendering |
| `prompts/` | System prompt + matching rubric (tunable, no code changes) |

## Reasoning / cost notes

- The **system prompt is prompt-cached** so repeated loop turns read it cheaply.
- The reasoning uses **adaptive thinking** with **medium effort**.
- The final answer is produced with **structured outputs** (`messages.parse` +
  `output_format=MatchmakingOutput`), so it always matches the schema.
- Model is config-driven (`ANTHROPIC_MODEL`, default `claude-opus-4-8`; use
  `claude-sonnet-5` for lower cost).

## Extending

Add a tool in three steps: write `app/tools/<name>.py` with a
`func(context, **args) -> str`, register it in `app/tools/__init__.py`
(`_TOOLS` + `TOOL_SCHEMAS`), and mention it in `prompts/system.md`. The loop,
error handling, and retries are generic.
