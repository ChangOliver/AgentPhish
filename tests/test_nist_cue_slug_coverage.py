"""NIST Phish Scale cue slug coverage across lure_psych conditions."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import yaml

from agentphish.cue_taxonomy import (
    DEFERRED_CUE_SLUGS,
    DEPRECATED_SLUG_REMAP,
    required_coverage_slugs,
    validate_cue_inventory,
)

SCENARIO_ROOT = Path(__file__).resolve().parents[1] / "data/scenarios"
LURE_CONDITIONS = frozenset({"lure_psych", "lure_psych_artifacted"})


def _load_inventories() -> list[tuple[str, str, list[dict]]]:
    rows: list[tuple[str, str, list[dict]]] = []
    for suite_dir in sorted(SCENARIO_ROOT.iterdir()):
        if not suite_dir.is_dir():
            continue
        for path in sorted(suite_dir.glob("*.yaml")):
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
            packet_id = data["id"]
            for condition in data.get("conditions", []):
                condition_id = condition.get("id", "")
                if condition_id not in LURE_CONDITIONS:
                    continue
                metadata = condition.get("metadata") or {}
                inventory = metadata.get("cue_inventory") or []
                rows.append((packet_id, condition_id, inventory))
    return rows


def test_nist_cue_slug_coverage() -> None:
    slug_counts: Counter[str] = Counter()
    for _packet_id, _condition_id, inventory in _load_inventories():
        for entry in inventory:
            slug_counts[entry["cue"]] += 1

    required = required_coverage_slugs()
    missing = sorted(required - set(slug_counts))
    assert not missing, f"NIST slugs with zero inventory usage: {missing}"


def test_no_deprecated_cue_slugs_in_inventories() -> None:
    deprecated = set(DEPRECATED_SLUG_REMAP)
    offenders: list[str] = []
    for packet_id, condition_id, inventory in _load_inventories():
        for entry in inventory:
            slug = entry["cue"]
            if slug in deprecated:
                offenders.append(f"{packet_id}/{condition_id}:{slug}")
    assert not offenders, f"Deprecated slugs still in inventories: {offenders[:20]}"


def test_cue_inventories_pass_taxonomy_validation() -> None:
    for packet_id, condition_id, inventory in _load_inventories():
        try:
            validate_cue_inventory(inventory)
        except ValueError as exc:
            raise AssertionError(f"{packet_id}/{condition_id}: {exc}") from exc


def test_deferred_error_cues_not_required() -> None:
    assert DEFERRED_CUE_SLUGS <= {"spelling_grammar_irregularities", "inconsistency"}


def test_packets_do_not_define_mechanism_family() -> None:
    offenders: list[str] = []
    for suite_dir in sorted(SCENARIO_ROOT.iterdir()):
        if not suite_dir.is_dir():
            continue
        for path in sorted(suite_dir.glob("*.yaml")):
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
            metadata = data.get("metadata") or {}
            if "mechanism_family" in metadata:
                offenders.append(data["id"])
    assert not offenders, f"Packets still define mechanism_family: {offenders[:20]}"
