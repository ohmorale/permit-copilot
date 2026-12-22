"""Audit log: one JSON line per tool call, in audit/audit.jsonl.

Answers "what did the copilot read or change, when, and did it work?"
It never records session IDs, and string arguments pass through redact() first.
"""

import functools
import json
import threading
import time
import uuid
from datetime import UTC, datetime

from mcp.server.mcpserver.exceptions import ToolError

from permit_copilot.core.masking import redact
from permit_copilot.core.salesforce import REPO_ROOT

AUDIT_FILE = REPO_ROOT / "audit" / "audit.jsonl"
SESSION = uuid.uuid4().hex[:8]  # one per server process: groups the calls of one chat
_lock = threading.Lock()  # sync tools run in worker threads: one writer at a time


def write_event(event: dict) -> None:
    """Append one event as a JSON line."""
    line = json.dumps(event, default=str, ensure_ascii=False)
    with _lock:
        AUDIT_FILE.parent.mkdir(parents=True, exist_ok=True)
        with AUDIT_FILE.open("a", encoding="utf-8") as f:
            f.write(line + "\n")


def result_count(result) -> int:
    """How many records the tool returned: a list counts its items, anything else is 1."""
    return len(result) if isinstance(result, list) else 1


def audited(tool):
    """Decorator: record every call to a tool, whether it succeeds, refuses or crashes."""

    @functools.wraps(tool)
    def wrapper(*args, **kwargs):
        event = {
            "ts": datetime.now(UTC).isoformat(timespec="seconds"),
            "session": SESSION,
            "tool": tool.__name__,
            "args": {
                k: redact(v) if isinstance(v, str) else v for k, v in kwargs.items()
            },
        }
        start = time.perf_counter()
        try:
            result = tool(*args, **kwargs)
        except ToolError as exc:
            event |= {"outcome": "refused", "error": str(exc)}
            raise
        except Exception as exc:
            # Type only: a Salesforce error message can quote the query or record data.
            event |= {"outcome": "crash", "error": type(exc).__name__}
            raise
        else:
            event |= {"outcome": "ok", "records": result_count(result)}
            return result
        finally:
            event["ms"] = round((time.perf_counter() - start) * 1000)
            write_event(event)

    return wrapper
