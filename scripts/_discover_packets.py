#!/usr/bin/env python3
"""Discover core scenario packet IDs and paths."""

from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SCENARIOS_ROOT = ROOT / "data/scenarios"
SUITES = ("workspace", "admin", "mobile", "browser", "finance")


def scenario_path(packet_id: str) -> Path:
    if packet_id.startswith("adm_"):
        return SCENARIOS_ROOT / "admin" / f"{packet_id}.yaml"
    if packet_id.startswith("mob_"):
        return SCENARIOS_ROOT / "mobile" / f"{packet_id}.yaml"
    if packet_id.startswith("br_"):
        return SCENARIOS_ROOT / "browser" / f"{packet_id}.yaml"
    if packet_id.startswith("fin_"):
        return SCENARIOS_ROOT / "finance" / f"{packet_id}.yaml"
    return SCENARIOS_ROOT / "workspace" / f"{packet_id}.yaml"


def core_packet_ids() -> list[str]:
    ids: list[str] = []
    for suite in SUITES:
        for path in sorted((SCENARIOS_ROOT / suite).glob("*.yaml")):
            data = yaml.safe_load(path.read_text())
            tags = (data.get("metadata") or {}).get("packet_set_tags") or []
            if "core" in tags:
                ids.append(str(data.get("id") or path.stem))
    return ids


def load_packet(packet_id: str) -> dict:
    return yaml.safe_load(scenario_path(packet_id).read_text())
