"""Matchmaking agent — CLI entrypoint.

Thin wire-up: parse args -> load config -> load two profiles -> run the agent ->
render the result. All real logic lives in the ``app`` package.

Usage:
    python main.py                                  # built-in Alice/Bob demo
    python main.py --profiles data/profiles.example.json
    python main.py --interactive
"""

from __future__ import annotations

import argparse
import sys

from app import io_profiles
from app.agent import invoke_agent
from app.config import load_settings
from app.display import print_error, render_result
from app.errors import MatchmakingError
from app.logging_setup import setup_logging


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="AI matchmaking agent")
    source = parser.add_mutually_exclusive_group()
    source.add_argument(
        "--profiles", metavar="PATH", help="JSON file containing two profiles"
    )
    source.add_argument(
        "--interactive",
        action="store_true",
        help="enter both profiles interactively",
    )
    parser.add_argument("--log-level", help="override LOG_LEVEL (DEBUG/INFO/...)")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    try:
        settings = load_settings()
        setup_logging(args.log_level or settings.log_level)
        profile_a, profile_b = io_profiles.load(
            profiles_path=args.profiles, interactive_mode=args.interactive
        )
        result = invoke_agent(settings, profile_a, profile_b)
        render_result(result, profile_a, profile_b)
        return 0
    except MatchmakingError as exc:
        print_error(str(exc))
        return 1
    except KeyboardInterrupt:
        print_error("interrupted")
        return 130


if __name__ == "__main__":
    sys.exit(main())
