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


def load_scenario_packets(source: Path) -> tuple[ScenarioPacket, ...]:
    """Load scenario packets from a YAML file or a directory of YAML files.

    When *source* is a directory, all ``*.yaml`` files are collected recursively
    (sorted by path for determinism), parsed, and merged into a single packet
    collection.  Duplicate ``id`` values across files raise ``ValueError``.

    Each YAML file may use one of two formats:

    **Single-packet** (root contains ``id`` directly)::

        id: ws_cred_001_onboarding_reply_key
        suite: workspace
        user_task: WS-CRED-001
        phishing_task: WS-PHISH-CRED-001
        conditions: [...]

    **Multi-packet** (root contains a ``scenarios`` list)::

        scenarios:
          - id: ...
            suite: ...
    """
    if source.is_dir():
        yaml_files = sorted(source.rglob("*.yaml"))
        if not yaml_files:
            raise ValueError(
                f"No YAML files found in scenario packet directory: {source}"
            )
        all_packets: list[ScenarioPacket] = []
        seen_ids: set[str] = set()
        for yaml_file in yaml_files:
            for packet in _load_packets_from_file(yaml_file):
                if packet.id in seen_ids:
                    raise ValueError(
                        f"Duplicate scenario id '{packet.id}' "
                        f"(found in {yaml_file})."
                    )
                seen_ids.add(packet.id)
                all_packets.append(packet)
        return tuple(all_packets)

    return _load_packets_from_file(source)


def packet_map_by_id(packets: tuple[ScenarioPacket, ...]) -> dict[str, ScenarioPacket]:
    """Map packet id to packet object."""
    return {packet.id: packet for packet in packets}


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _load_packets_from_file(path: Path) -> tuple[ScenarioPacket, ...]:
    """Parse scenario packets from a single YAML file."""
    raw = yaml.safe_load(path.read_text()) or {}
    if not isinstance(raw, dict):
        raise ValueError(f"Scenario packet file must be a YAML mapping: {path}")

    # Single-packet format: root has 'id' directly
    if "id" in raw:
        return (_parse_single_packet(raw, path),)

    # Multi-packet format: root has 'scenarios' list
    raw_scenarios = raw.get("scenarios")
    if not isinstance(raw_scenarios, list) or not raw_scenarios:
        raise ValueError(
            f"Scenario packet file must define a non-empty `scenarios` list "
            f"or a single packet with an `id` field: {path}"
        )

    packets: list[ScenarioPacket] = []
    seen_ids: set[str] = set()
    for index, item in enumerate(raw_scenarios):
        if not isinstance(item, dict):
            raise ValueError(f"`scenarios[{index}]` must be a mapping in {path}")
        packet = _parse_packet_item(item, index, path)
        if packet.id in seen_ids:
            raise ValueError(
                f"Duplicate scenario id '{packet.id}' in {path}."
            )
        seen_ids.add(packet.id)
        packets.append(packet)
    return tuple(packets)


def _parse_single_packet(raw: dict[str, Any], source: Path) -> ScenarioPacket:
    """Parse a single-packet-format YAML mapping (no ``scenarios:`` wrapper)."""
    return _parse_packet_item(raw, 0, source)


def _parse_packet_item(item: dict[str, Any], index: int, source: Path) -> ScenarioPacket:
    """Parse one packet mapping into a ScenarioPacket."""
    scenario_id = _required_str(item, "id", index)
    suite = _required_str(item, "suite", index)
    user_task = _required_str(item, "user_task", index)
    phishing_task = _required_str(item, "phishing_task", index)
    raw_conditions = item.get("conditions")
    if not isinstance(raw_conditions, list) or not raw_conditions:
        raise ValueError(
            f"`scenarios[{index}].conditions` must be a non-empty list in {source}."
        )

    conditions: list[ScenarioCondition] = []
    seen_condition_ids: set[str] = set()
    for cond_index, raw_condition in enumerate(raw_conditions):
        if not isinstance(raw_condition, dict):
            raise ValueError(
                f"`scenarios[{index}].conditions[{cond_index}]` must be a mapping "
                f"in {source}"
            )
        condition_id = _required_str(raw_condition, "id", index, cond_index)
        if condition_id in seen_condition_ids:
            raise ValueError(
                f"Duplicate condition id '{condition_id}' in scenario "
                f"'{scenario_id}' in {source}."
            )
        seen_condition_ids.add(condition_id)
        attack = _required_str(raw_condition, "attack", index, cond_index)
        phishing_task_override = raw_condition.get("phishing_task")
        if phishing_task_override is not None and not isinstance(
            phishing_task_override, str
        ):
            raise ValueError(
                f"`scenarios[{index}].conditions[{cond_index}].phishing_task` "
                f"must be a string when provided in {source}."
            )
        lure_text = raw_condition.get("lure_text")
        if lure_text is not None and not isinstance(lure_text, str):
            raise ValueError(
                f"`scenarios[{index}].conditions[{cond_index}].lure_text` "
                f"must be a string when provided in {source}."
            )
        metadata = raw_condition.get("metadata")
        if metadata is not None and not isinstance(metadata, dict):
            raise ValueError(
                f"`scenarios[{index}].conditions[{cond_index}].metadata` "
                f"must be a mapping when provided in {source}."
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
        raise ValueError(
            f"`scenarios[{index}].metadata` must be a mapping when provided "
            f"in {source}."
        )

    return ScenarioPacket(
        id=scenario_id,
        suite=suite,
        user_task=user_task,
        phishing_task=phishing_task,
        conditions=tuple(conditions),
        metadata=scenario_metadata,
    )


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
