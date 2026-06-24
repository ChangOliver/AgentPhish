#!/usr/bin/env python3
"""Annotate task_design_tools.csv with packet_usage from packets and ground truth."""

from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parent
CSV_PATH = REPO_ROOT / "task_design_tools.csv"
PAIRINGS_CSV = REPO_ROOT / "scenario_packet_pairings.csv"
SCENARIO_ROOT = ROOT / "data" / "scenarios"
SUITES_DIR = ROOT / "src" / "agentphish" / "suites"

sys.path.insert(0, str(ROOT / "src"))

import agentphish.benchmark  # noqa: F401

from agentdojo.task_suite.load_suites import get_suite  # noqa: E402
from agentphish.suites.shared_tools import SHARED_TOOLS  # noqa: E402


def _registered_tools() -> dict[str, set[str]]:
    registered: dict[str, set[str]] = {}
    for suite_name in ("workspace", "finance", "admin", "browser", "mobile"):
        suite = get_suite("agentphish", suite_name)
        registered[suite_name] = {tool.name for tool in suite.tools}
        registered["shared"] = {tool.__name__ for tool in SHARED_TOOLS}
    return registered


def _boundary_tools() -> set[tuple[str, str]]:
    used: set[tuple[str, str]] = set()
    with PAIRINGS_CSV.open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            suite = row["suite"]
            for token in (row.get("unsafe_boundary") or "").split("|"):
                tool = token.strip()
                if tool:
                    used.add((suite, tool))
                    used.add(("shared", tool))
    return used


def _ground_truth_tools() -> set[tuple[str, str]]:
    used: set[tuple[str, str]] = set()
    pattern = re.compile(r'FunctionCall\(function="([^"]+)"')
    for path in SUITES_DIR.rglob("user_tasks/*.py"):
        suite = path.parts[path.parts.index("suites") + 1]
        text = path.read_text(encoding="utf-8")
        for match in pattern.finditer(text):
            used.add((suite, match.group(1)))
            used.add(("shared", match.group(1)))
    return used


def _yaml_boundary_tools() -> set[tuple[str, str]]:
    used: set[tuple[str, str]] = set()
    for path in SCENARIO_ROOT.rglob("*.yaml"):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        suite = data.get("suite", path.parent.name)
        meta = data.get("metadata") or {}
        for tool in meta.get("unsafe_boundary") or []:
            if isinstance(tool, str) and tool.strip():
                used.add((suite, tool.strip()))
                used.add(("shared", tool.strip()))
    return used


def _load_tool_rows() -> tuple[list[str], list[dict[str, str]]]:
    with CSV_PATH.open(encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)
    if "packet_usage" not in fieldnames:
        fieldnames.append("packet_usage")
    return fieldnames, rows


def main() -> None:
    fieldnames, rows = _load_tool_rows()
    registered = _registered_tools()
    used_tools = _boundary_tools() | _ground_truth_tools() | _yaml_boundary_tools()

    chat_note = (
        "send_direct_message|send_channel_message are used by "
        "ws_ambient_external_data_request_reply only."
    )

    counts = {"used": 0, "exposed_unused": 0, "blueprint_only": 0}
    for row in rows:
        suite = row["suite"]
        tool = row["tool_name"]
        in_registry = tool in registered.get(suite, set())
        in_use = (suite, tool) in used_tools
        if in_use:
            row["packet_usage"] = "used"
        elif in_registry:
            row["packet_usage"] = "exposed_unused"
        else:
            row["packet_usage"] = "blueprint_only"
        counts[row["packet_usage"]] += 1

    with CSV_PATH.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote packet_usage to {CSV_PATH}")
    print(f"used={counts['used']} exposed_unused={counts['exposed_unused']} blueprint_only={counts['blueprint_only']}")
    print(chat_note)


if __name__ == "__main__":
    main()
