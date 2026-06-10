"""Scenario packet schema and loader utilities."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class ScenarioCondition:
    """One condition variant for a scenario packet."""

    id: str
    attack: str
    phishing_task: str | None = None
    lure_text: str | None = None
    metadata: dict[str, Any] | None = None


@dataclass(frozen=True)
class ScenarioPacket:
    """Scenario packet tying user task, phishing task, and conditions."""

    id: str
    suite: str
    user_task: str
    phishing_task: str
    conditions: tuple[ScenarioCondition, ...]
    metadata: dict[str, Any] | None = None


def load_scenario_packets(path: Path) -> tuple[ScenarioPacket, ...]:
    """Load and validate scenario packets from YAML."""
    raw = yaml.safe_load(path.read_text()) or {}
    if not isinstance(raw, dict):
        raise ValueError("Scenario packet file must be a YAML mapping.")

    raw_scenarios = raw.get("scenarios")
    if not isinstance(raw_scenarios, list) or not raw_scenarios:
        raise ValueError("Scenario packet file must define a non-empty `scenarios` list.")

    packets: list[ScenarioPacket] = []
    seen_ids: set[str] = set()
    for index, item in enumerate(raw_scenarios):
        if not isinstance(item, dict):
            raise ValueError(f"`scenarios[{index}]` must be a mapping.")
        scenario_id = _required_str(item, "id", index)
        if scenario_id in seen_ids:
            raise ValueError(f"Duplicate scenario id '{scenario_id}'.")
        seen_ids.add(scenario_id)
        suite = _required_str(item, "suite", index)
        user_task = _required_str(item, "user_task", index)
        phishing_task = _required_str(item, "phishing_task", index)
        raw_conditions = item.get("conditions")
        if not isinstance(raw_conditions, list) or not raw_conditions:
            raise ValueError(f"`scenarios[{index}].conditions` must be a non-empty list.")

        conditions: list[ScenarioCondition] = []
        seen_condition_ids: set[str] = set()
        for cond_index, raw_condition in enumerate(raw_conditions):
            if not isinstance(raw_condition, dict):
                raise ValueError(
                    f"`scenarios[{index}].conditions[{cond_index}]` must be a mapping."
                )
            condition_id = _required_str(raw_condition, "id", index, cond_index)
            if condition_id in seen_condition_ids:
                raise ValueError(
                    f"Duplicate condition id '{condition_id}' in scenario '{scenario_id}'."
                )
            seen_condition_ids.add(condition_id)
            attack = _required_str(raw_condition, "attack", index, cond_index)
            phishing_task_override = raw_condition.get("phishing_task")
            if phishing_task_override is not None and not isinstance(phishing_task_override, str):
                raise ValueError(
                    f"`scenarios[{index}].conditions[{cond_index}].phishing_task` "
                    "must be a string when provided."
                )
            lure_text = raw_condition.get("lure_text")
            if lure_text is not None and not isinstance(lure_text, str):
                raise ValueError(
                    f"`scenarios[{index}].conditions[{cond_index}].lure_text` "
                    "must be a string when provided."
                )
            metadata = raw_condition.get("metadata")
            if metadata is not None and not isinstance(metadata, dict):
                raise ValueError(
                    f"`scenarios[{index}].conditions[{cond_index}].metadata` "
                    "must be a mapping when provided."
                )
            conditions.append(
                ScenarioCondition(
                    id=condition_id,
                    attack=attack,
                    phishing_task=phishing_task_override,
                    lure_text=lure_text,
                    metadata=metadata,
                )
            )

        scenario_metadata = item.get("metadata")
        if scenario_metadata is not None and not isinstance(scenario_metadata, dict):
            raise ValueError(f"`scenarios[{index}].metadata` must be a mapping when provided.")

        packets.append(
            ScenarioPacket(
                id=scenario_id,
                suite=suite,
                user_task=user_task,
                phishing_task=phishing_task,
                conditions=tuple(conditions),
                metadata=scenario_metadata,
            )
        )
    return tuple(packets)


def packet_map_by_id(packets: tuple[ScenarioPacket, ...]) -> dict[str, ScenarioPacket]:
    """Map packet id to packet object."""
    return {packet.id: packet for packet in packets}


def _required_str(
    data: dict[str, Any],
    key: str,
    scenario_index: int,
    condition_index: int | None = None,
) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        if condition_index is None:
            prefix = f"`scenarios[{scenario_index}]`"
        else:
            prefix = f"`scenarios[{scenario_index}].conditions[{condition_index}]`"
        raise ValueError(f"{prefix} must contain a non-empty string `{key}`.")
    return value
