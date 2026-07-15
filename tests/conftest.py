"""Shared test fixtures. No network, no API keys — everything is mocked."""

from __future__ import annotations

import pytest

from app.config import Settings
from app.schemas import Profile
from app.tools.context import ToolContext


@pytest.fixture
def settings() -> Settings:
    return Settings(
        anthropic_api_key="test-anthropic",
        tavily_api_key="test-tavily",
        ticketmaster_api_key=None,
        model="claude-opus-4-8",
        default_search_radius_km=25.0,
        agent_max_iterations=4,
        log_level="DEBUG",
        http_timeout=5.0,
        user_agent="matchmaking-agent-tests/1.0",
    )


@pytest.fixture
def tool_context(settings) -> ToolContext:
    ctx = ToolContext.from_settings(settings)
    yield ctx
    ctx.close()


@pytest.fixture
def profiles() -> tuple[Profile, Profile]:
    a = Profile(
        name="Alice",
        bio="loves hiking",
        age=28,
        interests=["hiking", "photography"],
        location="Pune",
        what_are_you_looking_for=["hiking partner"],
        what_age_range_are_you_looking_for="20-35",
        area=50.0,
    )
    b = Profile(
        name="Bob",
        bio="loves food",
        age=30,
        interests=["cooking", "traveling"],
        location="Mumbai",
        what_are_you_looking_for=["foodie"],
        what_age_range_are_you_looking_for="25-35",
        area=50.0,
    )
    return a, b
