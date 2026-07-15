# Matchmaking Agent

An AI agent that takes **two people's dating profiles** and returns a **structured
compatibility report** — a score, shared interests, a real place to meet, an
age-range fit, an honest summary, and specific date ideas.

It's a real agent, not a single prompt: Claude decides which tools to call and how
often, grounding its answer in real-world data before producing a fixed-schema
result.

```
two Profiles ─► Claude (+ tools) ─► [maps · venues · events · weather · web] ─► MatchmakingOutput
```

The model reasons; the tools keep it honest. See [docs/AGENT.md](docs/AGENT.md)
for the architecture.

## Tools

| Tool | Data source | Needs a key? |
|------|-------------|--------------|
| Meeting point (geocode + real midpoint) | OpenStreetMap Nominatim | No |
| Nearby venues (restaurants, cafes, parks, museums…) | OpenStreetMap Overpass | No |
| Upcoming events | Ticketmaster Discovery (falls back to web search) | Optional |
| Weather forecast | Open-Meteo | No |
| Web research | Tavily | Yes |

## Setup

```bash
# 1. Activate the virtualenv (already present in this repo)
#    Windows PowerShell:
venv\Scripts\Activate.ps1
#    macOS/Linux:
#    source venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure keys
cp .env.example .env      # then edit .env
```

### API keys

| Variable | Required | Notes |
|----------|----------|-------|
| `ANTHROPIC_API_KEY` | ✅ | https://console.anthropic.com/ |
| `TAVILY_API_KEY` | ✅ | https://tavily.com/ (free dev tier is enough) |
| `TICKETMASTER_API_KEY` | ⭕ optional | https://developer.ticketmaster.com/ — without it, events fall back to web search |

Nominatim, Overpass, and Open-Meteo need no key.

## Running it

Three ways to supply the two people:

```bash
# 1. Built-in demo (Alice & Bob) — zero setup
python main.py

# 2. From a JSON file
python main.py --profiles data/profiles.example.json

# 3. Interactive — enter both profiles field by field
python main.py --interactive
```

Add `--log-level DEBUG` to see the model's reasoning and every tool call.

## Input format

Each profile (see `data/profiles.example.json`):

```json
{
  "name": "Alice",
  "bio": "I love hiking and outdoor adventures.",
  "age": 28,
  "interests": ["hiking", "photography", "traveling"],
  "location": "Pune, Maharashtra",
  "what_are_you_looking_for": ["hiking partner", "travel buddy"],
  "what_age_range_are_you_looking_for": "20-35",
  "area": 50.0
}
```

A profiles file is a JSON list of **exactly two** such objects (or
`{"profiles": [ ... ]}`).

## Output

The agent returns a validated `MatchmakingOutput` and renders it in the terminal:

- `compatibility_score` — 0-100
- `compatible_interests` — genuinely overlapping interests
- `common_location` — a concrete area/venue near the midpoint
- `compatible_age_range` — the overlap of both preferred ranges
- `compatibility_summary` — an honest 2-4 sentence assessment
- `date_suggestions` — 3-5 specific ideas, tied to real venues/events/weather

## Configuration

All tunables live in `.env` (see `.env.example`):

| Variable | Default | Purpose |
|----------|---------|---------|
| `ANTHROPIC_MODEL` | `claude-opus-4-8` | Switch to `claude-sonnet-5` for lower cost |
| `DEFAULT_SEARCH_RADIUS_KM` | `25` | Fallback meet-up radius |
| `AGENT_MAX_ITERATIONS` | `8` | Tool-loop cap before forcing a final answer |
| `LOG_LEVEL` | `INFO` | `DEBUG` shows reasoning + tool calls |
| `HTTP_TIMEOUT` | `20` | Per-request timeout for the tool APIs |

## Testing

```bash
pytest
```

The suite runs fully offline — all HTTP is mocked (`respx`) and the Anthropic
client is stubbed, so no API keys or network are needed.

## Project layout

```
main.py            CLI entrypoint
app/               config, schemas, prompts loader, agent loop, display
app/tools/         one module per tool + registry + shared HTTP
prompts/           system prompt + matching rubric (tunable markdown)
docs/              AGENT.md, PLAN.md, TASKS.md
data/              example profiles
tests/             offline test suite
```

## How it works / extending

Read [docs/AGENT.md](docs/AGENT.md). Adding a tool is three small steps:
write `app/tools/<name>.py`, register it in `app/tools/__init__.py`, and mention
it in `prompts/system.md`.
