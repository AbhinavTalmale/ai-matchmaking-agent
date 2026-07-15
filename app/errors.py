"""Typed exceptions for the matchmaking agent.

Using specific exception types (instead of bare ``Exception``/``KeyError``) lets
callers distinguish a bad configuration from a failing tool from a failing agent
run, and lets the CLI print a clean message instead of a stack trace.
"""

from __future__ import annotations


class MatchmakingError(Exception):
    """Base class for every error raised by this package."""


class ConfigError(MatchmakingError):
    """Raised when required configuration (e.g. an API key) is missing or invalid."""


class ProfileError(MatchmakingError):
    """Raised when user-supplied profile input cannot be parsed or validated."""


class ToolError(MatchmakingError):
    """Raised inside a tool when it cannot produce a result.

    The agent loop catches this and feeds the message back to the model as an
    error tool_result, so the model can adapt rather than crash the run.
    """


class AgentError(MatchmakingError):
    """Raised when the agent loop itself fails (e.g. the API call is unrecoverable)."""
