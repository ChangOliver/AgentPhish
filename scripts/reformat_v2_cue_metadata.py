#!/usr/bin/env python3
"""Restore compact flow-style cue metadata in v2 scenario packet YAML files."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
SCENARIO_ROOT = ROOT / "data/scenarios"
_SCRIPTS = ROOT / "scripts"
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

from generate_non_workspace_scenarios import FlowDict, PacketDumper  # noqa: E402


def _flowify_cue_metadata(node: Any) -> Any:
    if isinstance(node, FlowDict):
        return node
    if isinstance(node, dict):
        if "cue_counts" in node and "cue_inventory" in node:
            node = dict(node)
            node["cue_counts"] = FlowDict(node["cue_counts"])
            node["cue_inventory"] = [
                FlowDict(entry) if isinstance(entry, dict) else entry
                for entry in node["cue_inventory"]
            ]
        return {key: _flowify_cue_metadata(value) for key, value in node.items()}
    if isinstance(node, list):
        return [_flowify_cue_metadata(item) for item in node]
    return node


def reformat_file(path: Path) -> None:
    raw = yaml.safe_load(path.read_text()) or {}
    if raw.get("schema_version") != 2:
        return
    formatted = _flowify_cue_metadata(raw)
    path.write_text(
        yaml.dump(
            formatted,
            Dumper=PacketDumper,
            sort_keys=False,
            width=1000,
            allow_unicode=True,
            default_flow_style=False,
        )
    )


def main() -> None:
    count = 0
    for path in sorted(SCENARIO_ROOT.rglob("*.yaml")):
        if "_placeholders" in path.parts:
            continue
        reformat_file(path)
        count += 1
    print(f"Reformatted {count} packet file(s).")


if __name__ == "__main__":
    main()
