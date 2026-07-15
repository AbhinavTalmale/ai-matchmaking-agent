"""Pydantic schemas for agent input and output.

- ``Profile`` is the fixed input shape for each person (see plan.md).
- ``MatchmakingOutput`` is the fixed structured result the agent must return —
  used as the ``output_format`` for Claude's structured-output call, so the model
  cannot drift into free-form prose.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class Profile(BaseModel):
    """A single person's dating profile."""

    name: str
    bio: str
    age: int = Field(gt=0, le=120)
    interests: list[str]
    location: str  # free-text place, e.g. "Pune, Maharashtra" — geocoded at runtime
    what_are_you_looking_for: list[str]
    what_age_range_are_you_looking_for: str  # e.g. "25-35"
    area: float = Field(gt=0, description="Search radius in km around the location")

    def summary(self) -> str:
        """Compact, prompt-friendly rendering of the profile."""
        return (
            f"Name: {self.name}\n"
            f"Age: {self.age}\n"
            f"Bio: {self.bio}\n"
            f"Interests: {', '.join(self.interests)}\n"
            f"Location: {self.location} (willing to travel ~{self.area:g} km)\n"
            f"Looking for: {', '.join(self.what_are_you_looking_for)}\n"
            f"Preferred age range: {self.what_age_range_are_you_looking_for}"
        )


class MatchmakingOutput(BaseModel):
    """The structured compatibility report the agent returns."""

    compatibility_score: float = Field(description="0-100 overall compatibility")
    compatible_interests: list[str]
    common_location: str  # a concrete place/area for them to meet
    compatible_age_range: str
    compatibility_summary: str
    date_suggestions: list[str]  # concrete, ideally naming real venues/events
