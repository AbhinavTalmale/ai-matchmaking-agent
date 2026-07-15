"""Loads the agent's prompts from the ``prompts/`` directory.

Keeping the system prompt and rubric in markdown files (rather than inline
strings) means they can be tuned without touching code, and they double as
readable documentation of how the agent thinks.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from .errors import ConfigError
from .schemas import Profile

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"


@lru_cache(maxsize=None)
def _read(name: str) -> str:
    path = PROMPTS_DIR / name
    try:
        return path.read_text(encoding="utf-8").strip()
    except FileNotFoundError as exc:
        raise ConfigError(f"missing prompt file: {path}") from exc


def system_prompt() -> str:
    """The full system prompt: agent instructions + matching rubric."""
    return f"{_read('system.md')}\n\n{_read('matching_rubric.md')}"


def initial_user_message(profile_a: Profile, profile_b: Profile) -> str:
    """The opening user turn describing the two people to match."""
    return (
        "Assess the compatibility of these two people and propose concrete ways "
        "for them to meet. Use your tools to ground the answer in real places, "
        "events, and weather, then return the structured report.\n\n"
        "=== Person A ===\n"
        f"{profile_a.summary()}\n\n"
        "=== Person B ===\n"
        f"{profile_b.summary()}"
    )
