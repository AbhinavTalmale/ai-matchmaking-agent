"""Schema validation tests."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.schemas import MatchmakingOutput, Profile


def test_profile_summary_includes_key_fields(profiles):
    a, _ = profiles
    text = a.summary()
    assert "Alice" in text
    assert "hiking" in text
    assert "Pune" in text
    assert "50" in text  # travel radius


def test_profile_rejects_bad_age():
    with pytest.raises(ValidationError):
        Profile(
            name="X",
            bio="",
            age=0,  # gt=0 violated
            interests=[],
            location="Y",
            what_are_you_looking_for=[],
            what_age_range_are_you_looking_for="20-30",
            area=10.0,
        )


def test_profile_rejects_nonpositive_area():
    with pytest.raises(ValidationError):
        Profile(
            name="X",
            bio="",
            age=25,
            interests=[],
            location="Y",
            what_are_you_looking_for=[],
            what_age_range_are_you_looking_for="20-30",
            area=0.0,  # gt=0 violated
        )


def test_matchmaking_output_roundtrip():
    out = MatchmakingOutput(
        compatibility_score=72.5,
        compatible_interests=["traveling"],
        common_location="Lonavala",
        compatible_age_range="28-35",
        compatibility_summary="Promising.",
        date_suggestions=["Coffee at X", "Hike at Y"],
    )
    assert out.compatibility_score == 72.5
    assert out.model_dump()["date_suggestions"][0] == "Coffee at X"
