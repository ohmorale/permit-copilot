"""Unit tests for core/audit.py. Run: uv run pytest -q"""

import json

import pytest
from mcp.server.mcpserver.exceptions import ToolError

from permit_copilot.core import audit


@pytest.fixture
def audit_file(tmp_path, monkeypatch):
    """Point the audit log at a temporary file for one test."""
    path = tmp_path / "audit.jsonl"
    monkeypatch.setattr(audit, "AUDIT_FILE", path)
    return path


def read_events(path) -> list[dict]:
    return [json.loads(line) for line in path.read_text("utf-8").splitlines()]


@audit.audited
def lookup(number: str, fail: str = "") -> list[str]:
    """A stand-in tool: returns two rows, refuses, or crashes."""
    if fail == "refuse":
        raise ToolError("No such application")
    if fail == "crash":
        raise RuntimeError("SELECT Name FROM Contact WHERE Email = 'maria@example.com'")
    return ["row1", "row2"]


def test_success_is_logged(audit_file):
    assert lookup(number="BLA-88") == ["row1", "row2"]
    [event] = read_events(audit_file)
    assert event["tool"] == "lookup"
    assert event["args"] == {"number": "BLA-88"}
    assert event["outcome"] == "ok"
    assert event["records"] == 2


def test_refusal_is_logged_and_still_raised(audit_file):
    with pytest.raises(ToolError):
        lookup(number="BLA-1", fail="refuse")
    assert read_events(audit_file)[0]["outcome"] == "refused"


def test_crash_logs_the_type_not_the_message(audit_file):
    with pytest.raises(RuntimeError):
        lookup(number="BLA-1", fail="crash")
    event = read_events(audit_file)[0]
    assert event["outcome"] == "crash"
    assert event["error"] == "RuntimeError"
    assert "maria" not in audit_file.read_text("utf-8")


def test_string_args_are_redacted(audit_file):
    lookup(number="call me at 617-555-0142")
    assert read_events(audit_file)[0]["args"]["number"] == "call me at [PHONE]"


def test_wraps_keeps_name_and_docstring():
    assert lookup.__name__ == "lookup"
    assert "stand-in tool" in lookup.__doc__
