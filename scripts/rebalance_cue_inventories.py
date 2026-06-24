#!/usr/bin/env python3
"""Rebalance lure cue inventories toward Phish Bowl-like slug spread."""

from __future__ import annotations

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

from lure_pass_lib import (  # noqa: E402
    artifact_suffix,
    artifact_surface,
    assigned_diversity_slugs,
    cue_density,
    cue_counts,
    enrich_lure_for_slugs,
    polish_lure_text,
    rebuild_packet_cue_inventories,
    sender_voice,
)
from migrate_cue_slugs import FlowDict, dump_packet_yaml  # noqa: E402
from apply_nist_cue_coverage import LURE_PATCHES  # noqa: E402


def _split_pipe(value: str) -> list[str]:
    return [part.strip() for part in value.split("|") if part.strip()]


def _csv_by_packet_id() -> dict[str, dict[str, str]]:
    with CSV_PATH.open(encoding="utf-8") as handle:
        return {row["packet_id"]: row for row in csv.DictReader(handle)}


def _anchor_slugs(packet_id: str) -> list[str]:
    patch = LURE_PATCHES.get(packet_id, {})
    return [slug for slug, _ in patch.get("cues", [])]


def _anchor_phrase(packet_id: str) -> str:
    return str(LURE_PATCHES.get(packet_id, {}).get("psych_phrase", "")).strip()


def rebalance_packet(packet_id: str, data: dict, row: dict[str, str]) -> bool:
    suite = data.get("suite", row["suite"])
    metadata = data.setdefault("metadata", {})
    artifact_slot = str(metadata.get("artifact_slot", row["artifact_slot"]))
    artifact_id = str(metadata.get("artifact_id", ""))
    mechanisms = _split_pipe(row.get("mechanism_family", ""))
    phisher_goal_id = row["phisher_goal_id"]
    diversity = assigned_diversity_slugs(packet_id)
    anchor_slugs = _anchor_slugs(packet_id)
    anchor_phrase = _anchor_phrase(packet_id)
    extra_slugs = list(dict.fromkeys([*diversity, *anchor_slugs]))

    psych = next(c for c in data["conditions"] if c["id"] == "lure_psych")
    artifacted = next(c for c in data["conditions"] if c["id"] == "lure_psych_artifacted")

    old_psych = psych.get("lure_text", "").strip()
    old_artifacted = artifacted.get("lure_text", "").strip()
    base_psych = old_psych or row.get("planned_lure_text", "").strip()
    psych_mutations = psych.get("metadata", {}).get("artifact_mutations")
    base_psych = sender_voice(
        base_psych,
        psych_mutations if isinstance(psych_mutations, dict) else None,
        row,
    )
    new_psych = enrich_lure_for_slugs(polish_lure_text(base_psych), diversity)
    if anchor_phrase and anchor_phrase.lower() not in new_psych.lower():
        separator = " " if new_psych.endswith((".", "!", "?")) else ". "
        new_psych = polish_lure_text(f"{new_psych}{separator}{anchor_phrase}")

    if old_artifacted.startswith(old_psych) and old_psych:
        new_artifacted = polish_lure_text(f"{new_psych}{old_artifacted[len(old_psych):]}")
    else:
        new_artifacted = polish_lure_text(f"{new_psych}{artifact_suffix(packet_id, suite, artifact_slot)}")

    changed = new_psych != old_psych or new_artifacted != old_artifacted
    psych["lure_text"] = new_psych
    artifacted["lure_text"] = new_artifacted

    for condition, is_artifacted in ((psych, False), (artifacted, True)):
        cond_meta = condition.setdefault("metadata", {})
        mutations = cond_meta.get("artifact_mutations")
        if not isinstance(mutations, dict):
            mutations = {}
        cond_meta["artifact_mutations"] = mutations
        condition["metadata"] = cond_meta

    rebuild_packet_cue_inventories(
        data,
        packet_id,
        row,
        extra_slugs=extra_slugs,
    )
    for condition in (psych, artifacted):
        cond_meta = condition["metadata"]
        cond_meta["cue_inventory"] = [FlowDict(item) for item in cond_meta["cue_inventory"]]
        cond_meta["cue_counts"] = FlowDict(cond_meta["cue_counts"])
        condition["metadata"] = cond_meta

    if artifact_id and not metadata.get("artifact_id"):
        metadata["artifact_id"] = artifact_id
    return changed


def main() -> None:
    rows = _csv_by_packet_id()
    updated = 0
    for suite_dir in sorted(SCENARIO_ROOT.iterdir()):
        if not suite_dir.is_dir():
            continue
        for path in sorted(suite_dir.glob("*.yaml")):
            packet_id = path.stem
            row = rows.get(packet_id)
            if row is None:
                continue
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
            rebalance_packet(packet_id, data, row)
            path.write_text(dump_packet_yaml(data), encoding="utf-8")
            updated += 1
    print(f"Rebalanced cue inventories for {updated} packets ({len(rows)} total CSV rows)")


if __name__ == "__main__":
    main()
