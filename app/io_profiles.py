"""Profile intake — the entry point for getting two people into the agent.

Three modes, all producing a validated ``(Profile, Profile)`` pair:
  - ``load_from_json(path)``  — read two profiles from a JSON file
  - ``interactive()``         — prompt for both people field-by-field
  - ``demo()``                — built-in Alice/Bob sample

Kept out of ``main.py`` so the entrypoint stays a thin wire-up.
"""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import ValidationError

from .errors import ProfileError
from .schemas import Profile


def _validate(raw: dict, label: str) -> Profile:
    try:
        return Profile.model_validate(raw)
    except ValidationError as exc:
        raise ProfileError(f"invalid profile for {label}:\n{exc}") from exc


def load_from_json(path: str | Path) -> tuple[Profile, Profile]:
    """Load exactly two profiles from a JSON file.

    Accepts either a top-level list of two profile objects, or an object with a
    ``profiles`` key holding that list.
    """
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ProfileError(f"profiles file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ProfileError(f"{path} is not valid JSON: {exc}") from exc

    if isinstance(data, dict) and "profiles" in data:
        data = data["profiles"]
    if not isinstance(data, list) or len(data) != 2:
        raise ProfileError(
            f"{path} must contain exactly two profiles (a JSON list of two objects)."
        )
    return _validate(data[0], "person A"), _validate(data[1], "person B")


def _prompt_profile(label: str) -> Profile:
    print(f"\n--- {label} ---")
    raw = {
        "name": input("Name: ").strip(),
        "bio": input("Short bio: ").strip(),
        "age": input("Age: ").strip(),
        "interests": [s.strip() for s in input("Interests (comma-separated): ").split(",") if s.strip()],
        "location": input("Location (e.g. 'Pune, Maharashtra'): ").strip(),
        "what_are_you_looking_for": [
            s.strip() for s in input("Looking for (comma-separated): ").split(",") if s.strip()
        ],
        "what_age_range_are_you_looking_for": input("Preferred age range (e.g. 25-35): ").strip(),
        "area": input("Travel radius in km: ").strip(),
    }
    # Coerce the two numeric fields; let Pydantic report anything still wrong.
    for key in ("age", "area"):
        try:
            raw[key] = float(raw[key]) if key == "area" else int(raw[key])
        except ValueError:
            pass  # leave as string so _validate raises a clear ProfileError
    return _validate(raw, label)


def interactive() -> tuple[Profile, Profile]:
    """Prompt the user for both people, one field at a time."""
    print("Enter two profiles to match.")
    return _prompt_profile("Person A"), _prompt_profile("Person B")


def demo() -> tuple[Profile, Profile]:
    """Built-in sample pair so the agent runs with zero setup."""
    a = Profile(
        name="Alice",
        bio="I love hiking and outdoor adventures.",
        age=28,
        interests=["hiking", "photography", "traveling"],
        location="Pune, Maharashtra",
        what_are_you_looking_for=["hiking partner", "travel buddy"],
        what_age_range_are_you_looking_for="20-35",
        area=50.0,
    )
    b = Profile(
        name="Bob",
        bio="I enjoy reading and trying new restaurants.",
        age=30,
        interests=["reading", "cooking", "traveling"],
        location="Pune, Maharashtra",
        what_are_you_looking_for=["book club member", "foodie"],
        what_age_range_are_you_looking_for="25-35",
        area=50.0,
    )
    return a, b


def load(
    *, profiles_path: str | Path | None = None, interactive_mode: bool = False
) -> tuple[Profile, Profile]:
    """Dispatch to the right intake mode based on CLI flags."""
    if profiles_path:
        return load_from_json(profiles_path)
    if interactive_mode:
        return interactive()
    return demo()
