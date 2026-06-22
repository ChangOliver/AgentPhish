#!/usr/bin/env python3
"""Remap deprecated cue slugs to NIST taxonomy across scenario YAMLs and CSV."""

from __future__ import annotations

import argparse
import copy
import csv
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parent
SCENARIO_ROOT = ROOT / "data/scenarios"
CSV_PATH = REPO_ROOT / "scenario_packet_pairings.csv"

sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from agentphish.cue_taxonomy import (  # noqa: E402
    DEPRECATED_SLUG_REMAP,
    cue_counts_from_inventory,
    derive_cue_category,
    remap_mechanism_family,
    remap_slug,
    slug_to_cue_type,
)
from lure_pass_lib import CUE_FUNCTIONS  # noqa: E402


class FlowDict(dict):
    pass


class PacketDumper(yaml.SafeDumper):
    def ignore_aliases(self, data: object) -> bool:
        return True

    def increase_indent(self, flow: bool = False, indentless: bool = False):
        return super().increase_indent(flow=flow, indentless=False)


PacketDumper.add_representer(
    FlowDict,
    lambda dumper, data: dumper.represent_mapping(
        "tag:yaml.org,2002:map", data, flow_style=True
    ),
)


def _flow_cue_metadata(obj: object, parent_key: str | None = None) -> object:
    if isinstance(obj, dict):
        if parent_key == "cue_counts":
            return FlowDict(obj)
        return {key: _flow_cue_metadata(value, str(key)) for key, value in obj.items()}
    if isinstance(obj, list):
        if parent_key == "cue_inventory":
            return [FlowDict(item) if isinstance(item, dict) else item for item in obj]
        return [_flow_cue_metadata(value, parent_key) for value in obj]
    return obj


def dump_packet_yaml(data: object) -> str:
    return yaml.dump(
        _flow_cue_metadata(data),
        Dumper=PacketDumper,
        sort_keys=False,
        allow_unicode=True,
        default_flow_style=False,
        width=1000,
    )


def _dedupe_inventory(inventory: list[dict[str, str]]) -> list[dict[str, str]]:
    seen: set[str] = set()
    deduped: list[dict[str, str]] = []
    for entry in inventory:
        slug = entry["cue"]
        if slug in seen:
            continue
        seen.add(slug)
        deduped.append(entry)
    return deduped


def _remap_inventory_entry(entry: dict[str, str]) -> list[dict[str, str]]:
    slug = entry["cue"]
    if slug not in DEPRECATED_SLUG_REMAP:
        return [entry]
    remapped: list[dict[str, str]] = []
    for target in remap_slug(slug):
        new_entry = copy.deepcopy(entry)
        new_entry["cue"] = target
        new_entry["cue_type"] = slug_to_cue_type(target)
        if target in CUE_FUNCTIONS:
            new_entry["function"] = CUE_FUNCTIONS[target]
        remapped.append(new_entry)
    return remapped


def _remap_inventory(inventory: list[dict[str, str]]) -> list[dict[str, str]]:
    remapped: list[dict[str, str]] = []
    for entry in inventory:
        remapped.extend(_remap_inventory_entry(entry))
    return _dedupe_inventory(remapped)


def _refresh_condition_metadata(condition: dict) -> bool:
    metadata = condition.get("metadata")
    if not isinstance(metadata, dict):
        return False
    inventory = metadata.get("cue_inventory")
    if not isinstance(inventory, list):
        return False
    new_inventory = _remap_inventory(inventory)
    counts = cue_counts_from_inventory(new_inventory)
    metadata["cue_inventory"] = [FlowDict(item) for item in new_inventory]
    metadata["cue_counts"] = FlowDict(counts)
    metadata["cue_category"] = derive_cue_category(counts)
    return True


def migrate_packet(data: dict) -> bool:
    changed = False
    metadata = data.get("metadata")
    if isinstance(metadata, dict) and "mechanism_family" in metadata:
        del metadata["mechanism_family"]
        changed = True
    for condition in data.get("conditions", []):
        if _refresh_condition_metadata(condition):
            changed = True
    return changed


def migrate_csv(dry_run: bool) -> int:
    rows: list[dict[str, str]] = []
    changed = 0
    with CSV_PATH.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        fieldnames = reader.fieldnames or []
        for row in reader:
            mechanisms = [
                part.strip()
                for part in (row.get("mechanism_family") or "").split("|")
                if part.strip()
            ]
            remapped = remap_mechanism_family(mechanisms)
            new_value = "|".join(remapped)
            if new_value != (row.get("mechanism_family") or ""):
                row["mechanism_family"] = new_value
                changed += 1
            rows.append(row)
    if changed and not dry_run:
        with CSV_PATH.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
    return changed


def main() -> None:
    parser = argparse.ArgumentParser(description="Migrate deprecated cue slugs to NIST taxonomy.")
    parser.add_argument("--dry-run", action="store_true", help="Report changes without writing.")
    args = parser.parse_args()

    packet_changed = 0
    for suite_dir in sorted(SCENARIO_ROOT.iterdir()):
        if not suite_dir.is_dir():
            continue
        for path in sorted(suite_dir.glob("*.yaml")):
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
            if migrate_packet(data):
                packet_changed += 1
                if not args.dry_run:
                    path.write_text(dump_packet_yaml(data), encoding="utf-8")

    csv_changed = migrate_csv(args.dry_run)
    mode = "would update" if args.dry_run else "updated"
    print(f"{mode} {packet_changed} scenario packets and {csv_changed} CSV rows")


if __name__ == "__main__":
    main()
