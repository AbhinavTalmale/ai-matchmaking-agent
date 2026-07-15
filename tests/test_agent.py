"""Agent-loop tests with a fake Anthropic client and a stubbed tool dispatcher.

No network and no real API calls: we script the model's responses and assert the
loop mechanics (tool call -> tool result -> final structured output).
"""

from __future__ import annotations

import types

import pytest

import app.agent as agent_module
from app.errors import AgentError
from app.schemas import MatchmakingOutput


class Block:
    def __init__(self, type, **kw):
        self.type = type
        for k, v in kw.items():
            setattr(self, k, v)


class Resp:
    def __init__(self, stop_reason, content):
        self.stop_reason = stop_reason
        self.content = content


class FakeMessages:
    def __init__(self, script, parsed):
        self._script = list(script)
        self._parsed = parsed
        self.create_calls = 0
        self.parse_calls = 0

    def create(self, **kwargs):
        self.create_calls += 1
        # If the script runs out (e.g. max-iterations test), keep returning the last.
        return self._script.pop(0) if self._script else Resp("tool_use", [
            Block("tool_use", name="web_search", input={"search_query": "x"}, id="loop")
        ])

    def parse(self, **kwargs):
        self.parse_calls += 1
        return types.SimpleNamespace(parsed_output=self._parsed)


class FakeClient:
    def __init__(self, script, parsed):
        self.messages = FakeMessages(script, parsed)


@pytest.fixture
def sample_output():
    return MatchmakingOutput(
        compatibility_score=68.0,
        compatible_interests=["traveling"],
        common_location="Lonavala",
        compatible_age_range="28-35",
        compatibility_summary="Promising with some distance friction.",
        date_suggestions=["Coffee", "Short hike"],
    )


def _patch(monkeypatch, script, parsed, dispatch_calls):
    client = FakeClient(script, parsed)
    monkeypatch.setattr(agent_module, "_build_client", lambda settings: client)

    def fake_dispatch(context, name, tool_input):
        dispatch_calls.append((name, tool_input))
        return f"result for {name}"

    monkeypatch.setattr(agent_module, "dispatch", fake_dispatch)
    return client


def test_loop_calls_tool_then_returns_structured(monkeypatch, settings, profiles, sample_output):
    dispatch_calls = []
    script = [
        Resp("tool_use", [
            Block("thinking", thinking="let me find a midpoint"),
            Block(
                "tool_use",
                name="find_meeting_point",
                input={"location_a": "Pune", "location_b": "Mumbai"},
                id="t1",
            ),
        ]),
        Resp("end_turn", [Block("text", text="I have enough to decide.")]),
    ]
    client = _patch(monkeypatch, script, sample_output, dispatch_calls)

    a, b = profiles
    result = agent_module.invoke_agent(settings, a, b)

    assert result == sample_output
    assert dispatch_calls == [("find_meeting_point", {"location_a": "Pune", "location_b": "Mumbai"})]
    assert client.messages.create_calls == 2  # tool turn + end_turn
    assert client.messages.parse_calls == 1


def test_refusal_raises(monkeypatch, settings, profiles, sample_output):
    script = [Resp("refusal", [Block("text", text="")])]
    _patch(monkeypatch, script, sample_output, [])
    a, b = profiles
    with pytest.raises(AgentError):
        agent_module.invoke_agent(settings, a, b)


def test_max_iterations_still_produces_report(monkeypatch, settings, profiles, sample_output):
    # Empty script -> FakeMessages keeps returning tool_use, forcing the cap.
    dispatch_calls = []
    client = _patch(monkeypatch, [], sample_output, dispatch_calls)
    a, b = profiles
    result = agent_module.invoke_agent(settings, a, b)

    assert result == sample_output
    assert client.messages.create_calls == settings.agent_max_iterations
    assert client.messages.parse_calls == 1
