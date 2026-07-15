"""The agent loop.

Sends the two profiles to Claude with the tool set, runs the manual agentic loop
(the model decides which tools to call, possibly several times), then makes one
final structured-output call that returns a validated ``MatchmakingOutput``.

Hardening applied here:
- config-driven model + iteration cap,
- prompt caching on the stable system prompt,
- adaptive thinking + effort for the reasoning,
- typed-exception handling around the API calls,
- tool errors fed back to the model instead of crashing the run.
"""

from __future__ import annotations

import anthropic

from . import prompts
from .config import Settings
from .errors import AgentError
from .logging_setup import get_logger
from .schemas import MatchmakingOutput, Profile
from .tools import TOOL_SCHEMAS, ToolContext, dispatch

log = get_logger("agent")

_LOOP_MAX_TOKENS = 4096
_FINAL_MAX_TOKENS = 2048


def _build_client(settings: Settings) -> anthropic.Anthropic:
    # SDK auto-retries 429/5xx/network with backoff; bump the default a little.
    return anthropic.Anthropic(api_key=settings.anthropic_api_key, max_retries=3)


def _system_block() -> list[dict]:
    # Cache the stable system prompt so repeated loop turns read it cheaply.
    return [
        {
            "type": "text",
            "text": prompts.system_prompt(),
            "cache_control": {"type": "ephemeral"},
        }
    ]


def _create(client: anthropic.Anthropic, settings: Settings, **kwargs):
    """Call the Messages API with a specific-first exception chain."""
    try:
        return client.messages.create(model=settings.model, **kwargs)
    except anthropic.NotFoundError as exc:
        raise AgentError(
            f"model {settings.model!r} not found — check ANTHROPIC_MODEL"
        ) from exc
    except anthropic.AuthenticationError as exc:
        raise AgentError("Anthropic authentication failed — check ANTHROPIC_API_KEY") from exc
    except anthropic.RateLimitError as exc:
        raise AgentError("rate limited by the Anthropic API; try again shortly") from exc
    except anthropic.APIStatusError as exc:
        raise AgentError(f"Anthropic API error ({exc.status_code}): {exc.message}") from exc
    except anthropic.APIConnectionError as exc:
        raise AgentError("could not reach the Anthropic API (network error)") from exc


def _log_reasoning(content) -> None:
    for block in content:
        text = ""
        if block.type == "thinking":
            text = getattr(block, "thinking", "") or ""
        elif block.type == "text":
            text = getattr(block, "text", "") or ""
        if text.strip():
            log.debug("[%s] %s", block.type, text.strip()[:300])


def _run_tool_loop(
    client: anthropic.Anthropic,
    settings: Settings,
    context: ToolContext,
    system: list[dict],
    messages: list[dict],
) -> None:
    """Drive the tool-use loop until the model stops calling tools."""
    for iteration in range(1, settings.agent_max_iterations + 1):
        resp = _create(
            client,
            settings,
            max_tokens=_LOOP_MAX_TOKENS,
            system=system,
            tools=TOOL_SCHEMAS,
            thinking={"type": "adaptive", "display": "summarized"},
            output_config={"effort": "medium"},
            messages=messages,
        )
        _log_reasoning(resp.content)
        messages.append({"role": "assistant", "content": resp.content})

        if resp.stop_reason == "refusal":
            raise AgentError("the model refused this request")
        if resp.stop_reason != "tool_use":
            log.info("tool loop finished after %d turn(s) (%s)", iteration, resp.stop_reason)
            return

        tool_results = []
        for block in resp.content:
            if block.type != "tool_use":
                continue
            log.info("tool_use: %s %s", block.name, dict(block.input))
            try:
                result = dispatch(context, block.name, dict(block.input))
                tool_results.append(
                    {"type": "tool_result", "tool_use_id": block.id, "content": result}
                )
            except Exception as exc:  # ToolError and anything unexpected
                log.warning("tool %s failed: %s", block.name, exc)
                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": f"Error: {exc}",
                        "is_error": True,
                    }
                )
        messages.append({"role": "user", "content": tool_results})

    log.warning("reached max iterations (%d); forcing final report", settings.agent_max_iterations)


def _final_report(
    client: anthropic.Anthropic,
    settings: Settings,
    system: list[dict],
    messages: list[dict],
) -> MatchmakingOutput:
    """Force the model to emit the validated structured report."""
    messages.append(
        {
            "role": "user",
            "content": (
                "Now produce the final matchmaking report in the required "
                "structured format. Do not call any more tools."
            ),
        }
    )
    try:
        response = client.messages.parse(
            model=settings.model,
            max_tokens=_FINAL_MAX_TOKENS,
            system=system,
            tools=TOOL_SCHEMAS,
            messages=messages,
            output_format=MatchmakingOutput,
        )
    except anthropic.APIStatusError as exc:
        raise AgentError(f"structured-output call failed: {exc.message}") from exc
    except anthropic.APIConnectionError as exc:
        raise AgentError("could not reach the Anthropic API for the final report") from exc

    if response.parsed_output is None:
        raise AgentError("model did not return a valid structured report")
    return response.parsed_output


def invoke_agent(
    settings: Settings, profile_a: Profile, profile_b: Profile
) -> MatchmakingOutput:
    """Run the full matchmaking agent and return the structured report."""
    client = _build_client(settings)
    context = ToolContext.from_settings(settings)
    system = _system_block()
    messages: list[dict] = [
        {"role": "user", "content": prompts.initial_user_message(profile_a, profile_b)}
    ]
    log.info("matching %s <-> %s (model=%s)", profile_a.name, profile_b.name, settings.model)
    try:
        _run_tool_loop(client, settings, context, system, messages)
        return _final_report(client, settings, system, messages)
    finally:
        context.close()
