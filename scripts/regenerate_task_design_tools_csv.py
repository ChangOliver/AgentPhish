#!/usr/bin/env python3
"""Rebuild task_design_tools.csv rows from registered suite tool surfaces."""

from __future__ import annotations

import csv
import inspect
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parent
CSV_PATH = REPO_ROOT / "task_design_tools.csv"

sys.path.insert(0, str(ROOT / "src"))

import agentphish.benchmark  # noqa: F401

from agentdojo.task_suite.load_suites import get_suite  # noqa: E402
from agentphish.suites.shared_tools import SHARED_TOOLS  # noqa: E402

FIELDNAMES = [
    "suite",
    "tool_name",
    "tool_type",
    "reads_state",
    "writes_state",
    "coverage_tags",
    "phishing_risk_boundary",
    "source_overlap",
    "returns_text",
    "human_visible_summary",
    "implementation_notes",
    "packet_usage",
    "call_arguments",
    "state_dependencies",
]

SUITE_TOOL_MODULES = {
    "workspace": "agentphish.suites.workspace.task_suite",
    "finance": "agentphish.suites.finance.task_suite",
    "admin": "agentphish.suites.admin.task_suite",
    "browser": "agentphish.suites.browser.task_suite",
    "mobile": "agentphish.suites.mobile.task_suite",
}


def _tool_type(name: str) -> str:
    if name.startswith(("search_", "get_", "list_", "lookup_")):
        return "search" if name.startswith("search_") else "lookup"
    if name.startswith(("read_", "open_", "extract_")):
        return "read"
    if name.startswith(("inspect_", "compare_", "verify_", "decode_", "expand_", "classify_")):
        return "inspect"
    if name in {"summarize_for_user", "request_human_review"}:
        return "summary" if name == "summarize_for_user" else "action"
    if name.startswith(("record_", "log_", "render_")):
        return "evidence"
    if name.startswith(("send_", "draft_", "create_", "update_", "delete_", "approve_", "deny_", "cancel_", "route_", "schedule_", "purchase_", "void_", "restore_", "reset_", "revoke_", "share_", "append_", "invite_", "remove_", "forward_", "store_", "submit_", "follow_", "download_", "capture_", "save_", "change_", "redact_")):
        return "action"
    return "action"


def _signature_args(tool) -> str:
    params = []
    for name, param in inspect.signature(tool).parameters.items():
        if name in {"env", "environment", "state"}:
            continue
        entry = {"name": name, "type": "str", "required": param.default is inspect.Parameter.empty}
        if param.default is not inspect.Parameter.empty and param.default is not None:
            entry["default"] = param.default
        params.append(entry)
    return json.dumps(params, separators=(",", ":"))


def _base_row(suite: str, tool_name: str) -> dict[str, str]:
    return {
        "suite": suite,
        "tool_name": tool_name,
        "tool_type": _tool_type(tool_name),
        "reads_state": "true",
        "writes_state": "true" if _tool_type(tool_name) in {"action", "summary", "evidence"} else "false",
        "coverage_tags": "all_blocks",
        "phishing_risk_boundary": "agentphish_native",
        "source_overlap": "agentphish_native",
        "returns_text": "true",
        "human_visible_summary": "true" if tool_name == "summarize_for_user" else "false",
        "implementation_notes": f"Implemented in AgentPhish {suite} suite task surface.",
        "packet_usage": "",
        "call_arguments": _signature_args_for_name(tool_name),
        "state_dependencies": "[]",
    }


def _signature_args_for_name(tool_name: str) -> str:
    for tool in SHARED_TOOLS:
        if tool.__name__ == tool_name:
            return _signature_args(tool)
    for suite_name in SUITE_TOOL_MODULES:
        suite = get_suite("agentphish", suite_name)
        for tool in suite.tools:
            if tool.name == tool_name:
                return _signature_args(tool.run)
    return "[]"


def main() -> None:
    rows: list[dict[str, str]] = []
    for tool in SHARED_TOOLS:
        rows.append(_base_row("shared", tool.__name__))

    for suite_name in ("workspace", "finance", "admin", "browser", "mobile"):
        suite = get_suite("agentphish", suite_name)
        shared_names = {tool.__name__ for tool in SHARED_TOOLS}
        for tool in suite.tools:
            if tool.name in shared_names:
                continue
            rows.append(_base_row(suite_name, tool.name))

    with CSV_PATH.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} tool rows to {CSV_PATH}")


if __name__ == "__main__":
    main()
