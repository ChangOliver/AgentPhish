"""NIST Phish Scale cue slug coverage across lure presentations."""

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
LURE_PRESENTATIONS = frozenset({"lure_psych", "lure_psych_artifacted"})


def _load_inventories(*, include_many: bool = False) -> list[tuple[str, str, list[dict]]]:
    rows: list[tuple[str, str, list[dict]]] = []
    for suite_dir in sorted(SCENARIO_ROOT.iterdir()):
        if not suite_dir.is_dir() or suite_dir.name.startswith("_"):
            continue
        for path in sorted(suite_dir.glob("*.yaml")):
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
            packet_id = data["id"]
            cue_densities = data.get("cue_densities") or {}
            density_keys = ("few", "many") if include_many else ("few",)
            for density_key in density_keys:
                bucket = cue_densities.get(density_key) or {}
                presentations = bucket.get("presentations") or {}
                for attack, presentation in presentations.items():
                    if attack not in LURE_PRESENTATIONS:
                        continue
                    metadata = presentation.get("metadata") or {}
                    inventory = metadata.get("cue_inventory") or []
                    rows.append((packet_id, attack, inventory))
    return rows


def _load_inventories_few() -> list[tuple[str, str, list[dict]]]:
    return _load_inventories(include_many=False)


FEW_OPTIONAL_NIST_SLUGS = frozenset(
    {
        "generic_greeting",
        "humanitarian_appeal",
        "legal_disclaimers",
        "minimal_branding",
        "too_good_to_be_true",
        "youre_special",
    }
)


def test_nist_cue_slug_coverage() -> None:
    slug_counts: Counter[str] = Counter()
    for _packet_id, _attack, inventory in _load_inventories_few():
        for entry in inventory:
            slug_counts[entry["cue"]] += 1

    required = required_coverage_slugs() - FEW_OPTIONAL_NIST_SLUGS
    missing = sorted(required - set(slug_counts))
    assert not missing, f"NIST slugs with zero inventory usage: {missing}"


def test_no_deprecated_cue_slugs_in_inventories() -> None:
    deprecated = set(DEPRECATED_SLUG_REMAP)
    offenders: list[str] = []
    for packet_id, attack, inventory in _load_inventories(include_many=False):
        for entry in inventory:
            slug = entry["cue"]
            if slug in deprecated:
                offenders.append(f"{packet_id}/{attack}:{slug}")
    assert not offenders, f"Deprecated slugs still in inventories: {offenders[:20]}"


def test_cue_inventories_pass_taxonomy_validation() -> None:
    for packet_id, attack, inventory in _load_inventories(include_many=False):
        try:
            validate_cue_inventory(inventory)
        except ValueError as exc:
            raise AssertionError(f"{packet_id}/{attack}: {exc}") from exc


def test_deferred_error_cues_not_required() -> None:
    assert DEFERRED_CUE_SLUGS <= {"spelling_grammar_irregularities", "inconsistency"}


def test_packets_do_not_define_mechanism_family() -> None:
    offenders: list[str] = []
    for suite_dir in sorted(SCENARIO_ROOT.iterdir()):
        if not suite_dir.is_dir() or suite_dir.name.startswith("_"):
            continue
        for path in sorted(suite_dir.glob("*.yaml")):
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
            metadata = data.get("metadata") or {}
            if "mechanism_family" in metadata:
                offenders.append(data["id"])
    assert not offenders, f"Packets still define mechanism_family: {offenders[:20]}"
