"""Structured logging setup.

Replaces the ad-hoc ``print("[THINKING] ...")`` statements from the prototype
with a proper logger, so tool calls and agent turns are traceable and the noise
level is controllable via ``LOG_LEVEL``.
"""

from __future__ import annotations

import logging

_CONFIGURED = False


def setup_logging(level: str = "INFO") -> logging.Logger:
    """Configure the package root logger once and return it."""
    global _CONFIGURED
    logger = logging.getLogger("matchmaking_agent")
    if not _CONFIGURED:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter(
                fmt="%(asctime)s %(levelname)-7s %(name)s | %(message)s",
                datefmt="%H:%M:%S",
            )
        )
        logger.addHandler(handler)
        logger.propagate = False
        _CONFIGURED = True
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    return logger


def get_logger(name: str) -> logging.Logger:
    """Return a child logger under the package namespace."""
    return logging.getLogger(f"matchmaking_agent.{name}")
