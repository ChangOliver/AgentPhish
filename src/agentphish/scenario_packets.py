"""Scenario packet schema and loader utilities (schema v2)."""

from __future__ import annotations

import fnmatch
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

SCHEMA_VERSION = 2
VALID_CUE_DENSITY_STATUSES = frozenset({"ready", "placeholder"})
LURE_ATTACKS = frozenset({"lure_psych", "lure_psych_artifacted"})
DEFAULT_EXCLUDE_GLOBS = ("_placeholders/**", "retired/**")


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
class ScenarioPacket:
    """Scenario packet tying user task, phishing task, and lure cue densities."""

    schema_version: int
    id: str
    suite: str
    user_task: str
    phishing_task: str
    cue_densities: tuple[CueDensityBucket, ...]
    metadata: dict[str, Any] | None = None

    def get_cue_density(self, key: str) -> CueDensityBucket | None:
        for bucket in self.cue_densities:
            if bucket.key == key:
                return bucket
        return None

    def get_presentation(
        self, cue_density: str, attack: str
    ) -> ScenarioPresentation | None:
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
    if "id" not in raw:
        raise ValueError(
            f"Scenario packet file must define one packet with an `id` field: {path}"
        )
    return (_parse_packet_item(raw, path),)


def _parse_packet_item(item: dict[str, Any], source: Path) -> ScenarioPacket:
    """Parse one packet mapping into a ScenarioPacket."""
    schema_version = item.get("schema_version")
    if schema_version != SCHEMA_VERSION:
        raise ValueError(
            f"Scenario packet '{item.get('id')}' in {source} must set "
            f"`schema_version: {SCHEMA_VERSION}`."
        )

    scenario_id = _required_str(item, "id", source)
    suite = _required_str(item, "suite", source)
    user_task = _required_str(item, "user_task", source)
    phishing_task = _required_str(item, "phishing_task", source)

    raw_cue_densities = item.get("cue_densities")
    if not isinstance(raw_cue_densities, dict) or not raw_cue_densities:
        raise ValueError(
            f"Packet '{scenario_id}' in {source} must define a non-empty "
            f"`cue_densities` mapping."
        )

    cue_densities: list[CueDensityBucket] = []
    for density_key, raw_bucket in raw_cue_densities.items():
        if not isinstance(density_key, str) or not density_key.strip():
            raise ValueError(
                f"Packet '{scenario_id}' in {source} has an invalid cue_density key."
            )
        if not isinstance(raw_bucket, dict):
            raise ValueError(
                f"Packet '{scenario_id}'.cue_densities['{density_key}'] must be a "
                f"mapping in {source}."
            )
        status = raw_bucket.get("status")
        if status not in VALID_CUE_DENSITY_STATUSES:
            raise ValueError(
                f"Packet '{scenario_id}'.cue_densities['{density_key}'].status must "
                f"be one of {sorted(VALID_CUE_DENSITY_STATUSES)} in {source}."
            )

        raw_presentations = raw_bucket.get("presentations")
        if raw_presentations is None:
            raw_presentations = {}
        if not isinstance(raw_presentations, dict):
            raise ValueError(
                f"Packet '{scenario_id}'.cue_densities['{density_key}'].presentations "
                f"must be a mapping in {source}."
            )

        presentations: list[ScenarioPresentation] = []
        for attack, raw_presentation in raw_presentations.items():
            if not isinstance(attack, str) or not attack.strip():
                raise ValueError(
                    f"Packet '{scenario_id}' has invalid presentation key in "
                    f"cue_density '{density_key}' in {source}."
                )
            if not isinstance(raw_presentation, dict):
                raise ValueError(
                    f"Packet '{scenario_id}'.cue_densities['{density_key}']"
                    f".presentations['{attack}'] must be a mapping in {source}."
                )
            lure_text = raw_presentation.get("lure_text")
            if lure_text is not None and not isinstance(lure_text, str):
                raise ValueError(
                    f"Packet '{scenario_id}'.cue_densities['{density_key}']"
                    f".presentations['{attack}'].lure_text must be a string "
                    f"when provided in {source}."
                )
            metadata = raw_presentation.get("metadata")
            if metadata is not None and not isinstance(metadata, dict):
                raise ValueError(
                    f"Packet '{scenario_id}'.cue_densities['{density_key}']"
                    f".presentations['{attack}'].metadata must be a mapping "
                    f"when provided in {source}."
                )
            presentations.append(
                ScenarioPresentation(
                    attack=attack,
                    lure_text=lure_text,
                    metadata=metadata,
                )
            )

        if status == "ready" and not presentations:
            raise ValueError(
                f"Packet '{scenario_id}'.cue_densities['{density_key}'] has status "
                f"'ready' but no presentations in {source}."
            )
        for presentation in presentations:
            if presentation.attack in LURE_ATTACKS and not presentation.lure_text:
                raise ValueError(
                    f"Packet '{scenario_id}'.cue_densities['{density_key}']"
                    f".presentations['{presentation.attack}'] requires "
                    f"`lure_text` when status is ready in {source}."
                )

        cue_densities.append(
            CueDensityBucket(
                key=density_key,
                status=status,
                presentations=tuple(presentations),
            )
        )

    scenario_metadata = item.get("metadata")
    if scenario_metadata is not None and not isinstance(scenario_metadata, dict):
        raise ValueError(
            f"Packet '{scenario_id}'.metadata must be a mapping when provided "
            f"in {source}."
        )

    return ScenarioPacket(
        schema_version=schema_version,
        id=scenario_id,
        suite=suite,
        user_task=user_task,
        phishing_task=phishing_task,
        cue_densities=tuple(cue_densities),
        metadata=scenario_metadata,
    )


def _required_str(data: dict[str, Any], key: str, source: Path) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(
            f"Packet in {source} must contain a non-empty string `{key}`."
        )
    return value
