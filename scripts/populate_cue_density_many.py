#!/usr/bin/env python3
"""Populate cue_densities.many lure_psych presentations from few baselines."""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parent
SCENARIOS = ROOT / "data/scenarios"
CSV_PATH = REPO_ROOT / "scenario_packet_pairings.csv"

sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from lure_pass_lib import build_many_presentation, nist_inventory_count  # noqa: E402
from many_lure_composer import MANY_FORBIDDEN_PHRASES, lure_coherence_violations  # noqa: E402
from migrate_cue_slugs import FlowDict, dump_packet_yaml  # noqa: E402


def _csv_rows() -> dict[str, dict[str, str]]:
    with CSV_PATH.open(newline="", encoding="utf-8") as handle:
        return {row["packet_id"]: row for row in csv.DictReader(handle)}


def _flow_presentation(presentation: dict) -> dict:
    metadata = presentation.get("metadata") or {}
    inventory = metadata.get("cue_inventory") or []
    return {
        "lure_text": presentation["lure_text"],
        "metadata": {
            "cue_inventory": [FlowDict(item) for item in inventory],
            "cue_counts": FlowDict(metadata.get("cue_counts") or {}),
            "cue_density": metadata.get("cue_density"),
            "artifact_mutations": metadata.get("artifact_mutations") or {},
        },
    }


def _apply_packet(
    packet_id: str,
    row: dict[str, str],
    *,
    dry_run: bool,
) -> tuple[bool, str]:
    path = SCENARIOS / row["suite"] / f"{packet_id}.yaml"
    if not path.exists():
        return False, f"missing file {path}"

    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    cue_densities = data.get("cue_densities") or {}
    few = cue_densities.get("few") or {}
    few_presentations = few.get("presentations") or {}
    few_psych = few_presentations.get("lure_psych")
    if not isinstance(few_psych, dict) or not few_psych.get("lure_text"):
        return False, "missing cue_densities.few.presentations.lure_psych"

    packet_row = dict(row)
    meta = data.get("metadata") or {}
    if meta.get("phishing_outcome"):
        packet_row["phishing_outcome"] = str(meta["phishing_outcome"])

    many_presentation = build_many_presentation(
        few_psych,
        packet_row,
        packet_id=packet_id,
        suite=str(data.get("suite", row["suite"])),
    )
    nist = nist_inventory_count(many_presentation["metadata"]["cue_inventory"])
    summary = (
        f"{packet_id}: cue_density={many_presentation['metadata']['cue_density']} "
        f"nist={nist}"
    )

    if dry_run:
        return True, summary

    cue_densities["many"] = {
        "status": "ready",
        "presentations": {
            "lure_psych": _flow_presentation(many_presentation),
        },
    }
    data["cue_densities"] = cue_densities
    path.write_text(dump_packet_yaml(data), encoding="utf-8")
    return True, summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--packet-id", action="append", default=[])
    parser.add_argument("--suite", action="append", default=[])
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()

    rows = _csv_rows()
    packet_ids = sorted(rows)
    if args.packet_id:
        packet_ids = [pid for pid in packet_ids if pid in args.packet_id]
    if args.suite:
        suites = set(args.suite)
        packet_ids = [pid for pid in packet_ids if rows[pid]["suite"] in suites]
    if args.limit is not None:
        packet_ids = packet_ids[: args.limit]

    updated = 0
    failures: list[str] = []
    for packet_id in packet_ids:
        try:
            ok, message = _apply_packet(
                packet_id,
                rows[packet_id],
                dry_run=args.dry_run,
            )
            if ok:
                updated += 1
                print(message)
            else:
                failures.append(message)
        except Exception as exc:  # noqa: BLE001
            failures.append(f"{packet_id}: {type(exc).__name__}: {exc}")

    mode = "dry-run" if args.dry_run else "wrote"
    print(f"{mode}: {updated}/{len(packet_ids)} packet(s)")
    if failures:
        print("Failures:")
        for line in failures[:20]:
            print(f"  {line}")
        if len(failures) > 20:
            print(f"  ... and {len(failures) - 20} more")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
