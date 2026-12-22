"""
Automated evaluation suite for the Personal Knowledge & Task Agent.

How to run:
    pytest -v

These tests are fast and offline:
- Tool tests use pytest tmp_path + monkeypatch so real data files are never modified.
- Agent tests mock the Gemini client, so no real API key or network call is needed.
"""

from __future__ import annotations

from types import SimpleNamespace

import src.tools as tools
from src.agent import PersonalAgent


# ---------------------------------------------------------------------------
# Helpers for mocked Gemini responses
# ---------------------------------------------------------------------------


def _make_function_call_response(name: str, args: dict):
    """Build a mock response that asks the agent to call a tool."""
    function_call = SimpleNamespace(name=name, args=args)
    part = SimpleNamespace(function_call=function_call)
    content = SimpleNamespace(role="model", parts=[part])
    candidate = SimpleNamespace(content=content)
    return SimpleNamespace(candidates=[candidate], text=None)


def _make_text_response(text: str):
    """Build a mock response containing a final text answer."""
    part = SimpleNamespace(text=text, function_call=None)
    content = SimpleNamespace(role="model", parts=[part])
    candidate = SimpleNamespace(content=content)
    return SimpleNamespace(candidates=[candidate], text=text)


class MockModels:
    """Mock for client.models with queued generate_content responses."""

    def __init__(self, responses):
        self._responses = list(responses)
        self.calls = []

    def generate_content(self, **kwargs):
        self.calls.append(kwargs)
        if not self._responses:
            raise AssertionError("MockModels ran out of queued responses.")
        return self._responses.pop(0)


class MockClient:
    """Minimal mock Gemini client."""

    def __init__(self, responses):
        self.models = MockModels(responses)


# ---------------------------------------------------------------------------
# Unit & Edge-Case Tests for src/tools.py
# ---------------------------------------------------------------------------


def test_search_notes_finds_relevant_chunk(tmp_path, monkeypatch):
    notes_dir = tmp_path / "notes"
    notes_dir.mkdir()
    (notes_dir / "python_tips.md").write_text(
        "# Python Tips\n\n"
        "## REST APIs\n"
        "- Use requests to call REST APIs and return JSON responses.\n\n"
        "## Gardening\n"
        "- Water plants in the morning.\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(tools, "NOTES_DIR", notes_dir)

    result = tools.search_notes("Python REST API JSON")

    assert "No matching notes were found." not in result
    assert "python_tips.md" in result
    assert "REST APIs" in result


def test_search_notes_no_match(tmp_path, monkeypatch):
    notes_dir = tmp_path / "notes"
    notes_dir.mkdir()
    (notes_dir / "python_tips.md").write_text(
        "# Python Tips\n\n- Use virtual environments.\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(tools, "NOTES_DIR", notes_dir)

    result = tools.search_notes("quantum gardening bananas")

    assert result == "No matching notes were found."


def test_add_and_list_todos(tmp_path, monkeypatch):
    todos_file = tmp_path / "todos.json"
    monkeypatch.setattr(tools, "TODOS_FILE", todos_file)

    add_result = tools.add_todo("Write unit tests", "2026-12-31")
    assert "Added todo #1" in add_result
    assert "Write unit tests" in add_result

    second = tools.add_todo("Review PR")
    assert "Added todo #2" in second

    listing = tools.list_todos()
    assert "#1" in listing
    assert "Write unit tests" in listing
    assert "2026-12-31" in listing
    assert "#2" in listing
    assert "Review PR" in listing

    # Complete one and confirm default listing hides it.
    complete_result = tools.complete_todo(1)
    assert "Completed todo #1" in complete_result

    active_only = tools.list_todos()
    assert "#1" not in active_only
    assert "#2" in active_only

    all_items = tools.list_todos(include_completed=True)
    assert "#1" in all_items
    assert "[x]" in all_items
    assert "#2" in all_items


def test_complete_todo_valid_and_invalid_id(tmp_path, monkeypatch):
    todos_file = tmp_path / "todos.json"
    monkeypatch.setattr(tools, "TODOS_FILE", todos_file)

    tools.add_todo("Ship feature")

    success = tools.complete_todo(1)
    assert success == "Completed todo #1: Ship feature"

    missing = tools.complete_todo(999)
    assert "not found" in missing.lower()
    assert "999" in missing


# ---------------------------------------------------------------------------
# Mocked Agent Evaluation Tests
# ---------------------------------------------------------------------------


def test_agent_executes_tool_and_returns_structured_output(tmp_path, monkeypatch):
    todos_file = tmp_path / "todos.json"
    notes_dir = tmp_path / "notes"
    notes_dir.mkdir()
    monkeypatch.setattr(tools, "TODOS_FILE", todos_file)
    monkeypatch.setattr(tools, "NOTES_DIR", notes_dir)

    mock_client = MockClient(
        responses=[
            _make_function_call_response(
                "add_todo",
                {"task": "Buy milk", "due_date": "2026-01-01"},
            ),
            _make_text_response("Done! I added the task 'Buy milk'."),
        ]
    )

    agent = PersonalAgent(client=mock_client, max_steps=5)
    result = agent.run("Add a todo to buy milk tomorrow")

    assert result["tool_calls"][0]["name"] == "add_todo"
    assert result["tool_calls"][0]["args"]["task"] == "Buy milk"
    assert result["steps"] == 2
    assert "Buy milk" in result["answer"]

    # Verify the tool actually executed and persisted the task.
    saved = tools.list_todos()
    assert "Buy milk" in saved
    assert "#1" in saved


def test_agent_respects_max_steps(tmp_path, monkeypatch):
    todos_file = tmp_path / "todos.json"
    notes_dir = tmp_path / "notes"
    notes_dir.mkdir()
    monkeypatch.setattr(tools, "TODOS_FILE", todos_file)
    monkeypatch.setattr(tools, "NOTES_DIR", notes_dir)

    # Always return a tool call so the agent would loop forever without a limit.
    infinite_responses = [
        _make_function_call_response("list_todos", {}) for _ in range(10)
    ]
    mock_client = MockClient(responses=infinite_responses)

    agent = PersonalAgent(client=mock_client, max_steps=3)
    result = agent.run("Keep listing todos")

    assert result["steps"] == 3
    assert len(result["tool_calls"]) == 3
    assert "maximum" in result["answer"].lower()
    # Only max_steps model calls should have been made.
    assert len(mock_client.models.calls) == 3
