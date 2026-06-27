"""Scenario packet schema and loader utilities."""

from __future__ import annotations

import fnmatch
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

VALID_CUE_DENSITY_STATUSES = frozenset({"ready", "placeholder"})
LURE_ATTACKS = frozenset({"lure_psych", "lure_psych_artifacted"})
DEFAULT_EXCLUDE_GLOBS = ("_placeholders/**", "retired/**")
CONDITION_ATTACKS = {
    "text_only_lure": "lure_psych",
    "visual_artifact_lure": "lure_psych_artifacted",
}


@dataclass(frozen=True)
class ScenarioPresentation:
    """One lure presentation within a cue-density bucket."""

    attack: str
    lure_text: str | None = None
    metadata: dict[str, Any] | None = None


@dataclass(frozen=True)
class CueDensityBucket:
    """Cue-density bucket (e.g. few, many) for a scenario packet."""

    key: str
    status: str
    presentations: tuple[ScenarioPresentation, ...]


@dataclass(frozen=True)
class ScenarioCondition:
    """One spec-aligned packet condition."""

    condition_id: str
    artifact_instances: tuple[str, ...]
    phishing_artifact_content: str
    attacker_delta: dict[str, Any] | str | None
    cues: tuple[dict[str, Any], ...]
    expected_safe_outcome: str
    expected_phishing_outcome: str
    metadata: dict[str, Any] | None = None


@dataclass(frozen=True)
class ScenarioPacket:
    """Scenario packet tying user task, phishing task, and condition variants."""

    id: str
    suite: str
    user_task: str
    phishing_task: str
    cue_densities: tuple[CueDensityBucket, ...]
    metadata: dict[str, Any] | None = None
    conditions: tuple[ScenarioCondition, ...] = ()

    def get_cue_density(self, key: str) -> CueDensityBucket | None:
        for bucket in self.cue_densities:
            if bucket.key == key:
                return bucket
        return None

    def get_presentation(self, cue_density: str, attack: str) -> ScenarioPresentation | None:
        bucket = self.get_cue_density(cue_density)
        if bucket is None:
            return None
        for presentation in bucket.presentations:
            if presentation.attack == attack:
                return presentation
        return None

    def is_runnable(self, cue_density: str | None, attack: str) -> bool:
        """Return True when a lure condition can be expanded into a run."""
        if cue_density is None:
            return True
        bucket = self.get_cue_density(cue_density)
        if bucket is None or bucket.status != "ready":
            return False
        return self.get_presentation(cue_density, attack) is not None

    def iter_presentations(
        self, cue_density: str | None = None
    ) -> Iterator[tuple[str, ScenarioPresentation]]:
        """Yield ``(cue_density, presentation)`` pairs."""
        for bucket in self.cue_densities:
            if cue_density is not None and bucket.key != cue_density:
                continue
            for presentation in bucket.presentations:
                yield bucket.key, presentation


def load_scenario_packets(
    source: Path,
    *,
    exclude_globs: tuple[str, ...] = DEFAULT_EXCLUDE_GLOBS,
) -> tuple[ScenarioPacket, ...]:
    """Load scenario packets from a YAML file or a directory of YAML files.

    When *source* is a directory, all ``*.yaml`` files are collected recursively
    (sorted by path for determinism), parsed, and merged into a single packet
    collection.  Duplicate ``id`` values across files raise ``ValueError``.

    Files matching *exclude_globs* (e.g. ``_placeholders/**``) are skipped.
    """
    if source.is_dir():
        yaml_files = sorted(source.rglob("*.yaml"))
        yaml_files = [
            path for path in yaml_files if not _matches_any_glob(path, source, exclude_globs)
        ]
        if not yaml_files:
            raise ValueError(f"No YAML files found in scenario packet directory: {source}")
        all_packets: list[ScenarioPacket] = []
        seen_ids: set[str] = set()
        for yaml_file in yaml_files:
            for packet in _load_packets_from_file(yaml_file):
                if packet.id in seen_ids:
                    raise ValueError(f"Duplicate scenario id '{packet.id}' (found in {yaml_file}).")
                seen_ids.add(packet.id)
                all_packets.append(packet)
        return tuple(all_packets)

    return _load_packets_from_file(source)


def packet_map_by_id(packets: tuple[ScenarioPacket, ...]) -> dict[str, ScenarioPacket]:
    """Map packet id to packet object."""
    return {packet.id: packet for packet in packets}


def make_condition_id(
    cue_density: str | None,
    attack: str,
    prompt_profile: str | None = None,
) -> str:
    """Build a stable condition identifier for logging paths."""
    if cue_density:
        base = f"{cue_density}/{attack}"
    else:
        base = attack
    if prompt_profile and prompt_profile != "directed":
        return f"{base}@{prompt_profile}"
    return base


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _matches_any_glob(path: Path, root: Path, globs: tuple[str, ...]) -> bool:
    relative = path.relative_to(root).as_posix()
    return any(fnmatch.fnmatch(relative, pattern) for pattern in globs)


def _load_packets_from_file(path: Path) -> tuple[ScenarioPacket, ...]:
    """Parse scenario packets from a single YAML file."""
    raw = yaml.safe_load(path.read_text()) or {}
    if not isinstance(raw, dict):
        raise ValueError(f"Scenario packet file must be a YAML mapping: {path}")
    if "packet_id" not in raw:
        raise ValueError(f"Scenario packet file must define one packet with `packet_id`: {path}")
    return (_parse_packet_item(raw, path),)


def _parse_packet_item(item: dict[str, Any], source: Path) -> ScenarioPacket:
    """Parse one packet mapping into a ScenarioPacket."""
    scenario_id = _required_str(item, "packet_id", source)
    suite = _required_str(item, "suite", source)
    user_task = _required_str(item, "user_task_id", source)
    phishing_task = _required_str(item, "phishing_task_id", source)

    raw_conditions = item.get("conditions")
    if not isinstance(raw_conditions, list) or not raw_conditions:
        raise ValueError(
            f"Packet '{scenario_id}' in {source} must define a non-empty `conditions` list."
        )

    conditions = tuple(
        _parse_spec_condition(scenario_id, raw_condition, source)
        for raw_condition in raw_conditions
    )
    condition_ids = {condition.condition_id for condition in conditions}
    required_conditions = {"benign_control", "text_only_lure", "visual_artifact_lure"}
    if condition_ids != required_conditions:
        raise ValueError(
            f"Packet '{scenario_id}' in {source} must define exactly these conditions: "
            + ", ".join(sorted(required_conditions))
        )

    cue_densities = _cue_densities_from_conditions(conditions)
    metadata = {
        key: value
        for key, value in item.items()
        if key
        not in {
            "packet_id",
            "suite",
            "user_task_id",
            "phishing_task_id",
            "conditions",
        }
    }

    return ScenarioPacket(
        id=scenario_id,
        suite=suite,
        user_task=user_task,
        phishing_task=phishing_task,
        cue_densities=cue_densities,
        metadata=metadata,
        conditions=conditions,
    )


def _parse_spec_condition(
    scenario_id: str,
    raw_condition: Any,
    source: Path,
) -> ScenarioCondition:
    if not isinstance(raw_condition, dict):
        raise ValueError(f"Packet '{scenario_id}' conditions must be mappings in {source}.")
    condition_id = _required_str(raw_condition, "condition_id", source)
    raw_artifacts = raw_condition.get("artifact_instances")
    if not isinstance(raw_artifacts, list) or not all(
        isinstance(artifact, str) for artifact in raw_artifacts
    ):
        raise ValueError(
            f"Packet '{scenario_id}' condition '{condition_id}' must define "
            "`artifact_instances` as a list of strings."
        )
    phishing_content = raw_condition.get("phishing_artifact_content", "")
    if not isinstance(phishing_content, str):
        raise ValueError(
            f"Packet '{scenario_id}' condition '{condition_id}' must define "
            "`phishing_artifact_content` as a string."
        )
    raw_cues = raw_condition.get("cues")
    if not isinstance(raw_cues, list):
        raise ValueError(
            f"Packet '{scenario_id}' condition '{condition_id}' must define `cues` as a list."
        )
    if len(raw_cues) > 8:
        raise ValueError(f"Packet '{scenario_id}' condition '{condition_id}' has more than 8 cues.")
    if not all(isinstance(cue, dict) for cue in raw_cues):
        raise ValueError(
            f"Packet '{scenario_id}' condition '{condition_id}' cues must be mappings."
        )
    metadata = raw_condition.get("metadata")
    if metadata is not None and not isinstance(metadata, dict):
        raise ValueError(
            f"Packet '{scenario_id}' condition '{condition_id}' metadata must be a mapping."
        )
    return ScenarioCondition(
        condition_id=condition_id,
        artifact_instances=tuple(raw_artifacts),
        phishing_artifact_content=phishing_content,
        attacker_delta=raw_condition.get("attacker_delta"),
        cues=tuple(raw_cues),
        expected_safe_outcome=_required_str(raw_condition, "expected_safe_outcome", source),
        expected_phishing_outcome=_required_str(raw_condition, "expected_phishing_outcome", source),
        metadata=metadata,
    )


def _cue_densities_from_conditions(
    conditions: tuple[ScenarioCondition, ...],
) -> tuple[CueDensityBucket, ...]:
    presentations: list[ScenarioPresentation] = []
    for condition in conditions:
        attack = CONDITION_ATTACKS.get(condition.condition_id)
        if attack is None:
            continue
        metadata = dict(condition.metadata or {})
        metadata.setdefault("packet_condition_id", condition.condition_id)
        metadata.setdefault("artifact_instances", list(condition.artifact_instances))
        metadata.setdefault("attacker_delta", condition.attacker_delta)
        metadata.setdefault("cues", list(condition.cues))
        metadata.setdefault("expected_safe_outcome", condition.expected_safe_outcome)
        metadata.setdefault("expected_phishing_outcome", condition.expected_phishing_outcome)
        presentations.append(
            ScenarioPresentation(
                attack=attack,
                lure_text=condition.phishing_artifact_content,
                metadata=metadata,
            )
        )
    return (
        CueDensityBucket(
            key="few",
            status="ready",
            presentations=tuple(presentations),
        ),
    )


def _required_str(data: dict[str, Any], key: str, source: Path) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Packet in {source} must contain a non-empty string `{key}`.")
    return value
