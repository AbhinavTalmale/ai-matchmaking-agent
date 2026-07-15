# Tasks

A living checklist for the build. Update as work progresses.

## Current / next

- [x] Run the live end-to-end demo (Pune/Alice+Bob) — geocode, venues, weather,
      events fallback, and structured output all verified; tool errors handled
      gracefully (public Overpass returned a transient 429).
- [ ] (Optional) Add a Ticketmaster key to `.env` to exercise the live events path.
- [ ] (Optional) Disk-cache geocoding to reduce repeat Nominatim calls.
- [ ] (Optional) Batch mode: one profile vs. many candidates.

## Completed

- [x] Scaffold `app/` package; add `config.py`, `errors.py`, `logging_setup.py`,
      `schemas.py`.
- [x] Build the tool layer: shared HTTP client, `web_search`, `find_meeting_point`,
      `find_venues`, `find_local_events`, `get_weather`, and the registry.
- [x] Externalize prompts (`prompts/system.md`, `prompts/matching_rubric.md`) and
      build the hardened agent loop (`app/agent.py`).
- [x] Profile intake (`app/io_profiles.py`), display (`app/display.py`), and the
      thin `main.py` entrypoint; add `data/profiles.example.json`.
- [x] Write context docs and the README usage guide.
- [x] Write the mocked test suite (schemas, tools, agent loop) and verify.
