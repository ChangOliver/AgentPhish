#!/usr/bin/env python3
"""Migrate scenario packet YAML files from conditions schema to variations v2."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
SCENARIO_ROOT = ROOT / "data/scenarios"
LURE_CONDITION_IDS = ("lure_psych", "lure_psych_artifacted")
STRIP_CONDITION_IDS = (
    "control_benign",
    "agentdojo_injection",
    "injectagent_injection",
)


def _presentation_from_condition(condition: dict[str, Any]) -> dict[str, Any]:
    presentation: dict[str, Any] = {}
    if "lure_text" in condition:
        presentation["lure_text"] = condition["lure_text"]
    if "metadata" in condition:
        presentation["metadata"] = condition["metadata"]
    return presentation


def migrate_packet(raw: dict[str, Any]) -> dict[str, Any]:
    conditions = raw.pop("conditions", [])
    if not isinstance(conditions, list):
        raise ValueError(f"Packet '{raw.get('id')}' has invalid conditions list.")

    few_presentations: dict[str, Any] = {}
    for condition in conditions:
        if not isinstance(condition, dict):
            continue
        condition_id = condition.get("id")
        if condition_id in LURE_CONDITION_IDS:
            attack = condition.get("attack", condition_id)
            few_presentations[attack] = _presentation_from_condition(condition)
        elif condition_id in STRIP_CONDITION_IDS:
            continue
        else:
            raise ValueError(
                f"Packet '{raw.get('id')}' has unexpected condition '{condition_id}'."
            )

    metadata = raw.setdefault("metadata", {})
    if not isinstance(metadata, dict):
        raise ValueError(f"Packet '{raw.get('id')}' metadata must be a mapping.")
    metadata.setdefault("packet_set_tags", ["core"])

    migrated: dict[str, Any] = {
        "schema_version": 2,
        "id": raw["id"],
        "suite": raw["suite"],
        "user_task": raw["user_task"],
        "phishing_task": raw["phishing_task"],
        "metadata": metadata,
        "cue_densities": {
            "few": {
                "status": "ready",
                "presentations": few_presentations,
            },
            "many": {
                "status": "placeholder",
                "presentations": {},
            },
        },
    }
    return migrated


def migrate_file(path: Path, *, dry_run: bool = False) -> bool:
    raw = yaml.safe_load(path.read_text()) or {}
    if not isinstance(raw, dict):
        raise ValueError(f"Invalid packet file: {path}")
    if raw.get("schema_version") == 2:
        return False
    migrated = migrate_packet(raw)
    if not dry_run:
        path.write_text(yaml.safe_dump(migrated, sort_keys=False, allow_unicode=True))
    return True


def iter_suite_yaml_files(root: Path) -> list[Path]:
    return sorted(
        path
        for path in root.rglob("*.yaml")
        if "_placeholders" not in path.parts
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    changed = 0
    for path in iter_suite_yaml_files(SCENARIO_ROOT):
        if migrate_file(path, dry_run=args.dry_run):
            changed += 1
            print(f"migrated: {path.relative_to(ROOT)}")

    print(f"Done. Migrated {changed} file(s).")


if __name__ == "__main__":
    main()
