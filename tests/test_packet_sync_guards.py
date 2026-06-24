"""CSV↔YAML sync and generator drift guards for scenario packets."""

from __future__ import annotations

import csv
import re
from pathlib import Path

import yaml

from agentphish.paths import default_scenario_packet_path
from agentphish.scenario_packets import load_scenario_packets

from packet_coverage_common import (
    DOMAIN_SPOOFING_EVIDENCE_RE,
    VALID_PREMISE_ALIGNMENTS,
    assert_premise_alignment,
    few_presentations,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
CSV_PATH = REPO_ROOT / "scenario_packet_pairings.csv"

sys_path_scripts = Path(__file__).resolve().parents[1] / "scripts"
import sys

if str(sys_path_scripts) not in sys.path:
    sys.path.insert(0, str(sys_path_scripts))

from lure_pass_lib import ENRICHMENT_PHRASES  # noqa: E402


def _csv_rows() -> list[dict[str, str]]:
    with CSV_PATH.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _packets_by_id():
    return {packet.id: packet for packet in load_scenario_packets(default_scenario_packet_path())}


def test_csv_has_no_pairing_tier_column() -> None:
    with CSV_PATH.open(newline="", encoding="utf-8") as handle:
        fieldnames = csv.DictReader(handle).fieldnames or []
    assert "pairing_tier" not in fieldnames


def test_csv_premise_alignment_matches_yaml() -> None:
    packets = _packets_by_id()
    for row in _csv_rows():
        packet = packets[row["packet_id"]]
        assert packet.metadata is not None
        assert packet.metadata["premise_alignment"] == row["premise_alignment"]


def test_premise_alignment_is_valid_nist_category() -> None:
    for packet in _packets_by_id().values():
        assert_premise_alignment(packet)


def test_no_invalid_premise_alignment_literals_in_yaml() -> None:
    scenario_root = REPO_ROOT / "agentphish" / "data" / "scenarios"
    for path in scenario_root.rglob("*.yaml"):
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"premise_alignment: (primary|alternate)", text), path.name


def test_enrichment_phrases_have_inventory_cues() -> None:
    for packet in _packets_by_id().values():
        for presentation in few_presentations(packet):
            if presentation.metadata is None or not presentation.lure_text:
                continue
            lure = presentation.lure_text
            inventory_slugs = {cue["cue"] for cue in presentation.metadata["cue_inventory"]}
            for slug, phrase in ENRICHMENT_PHRASES.items():
                if phrase.lower() in lure.lower():
                    assert slug in inventory_slugs, (packet.id, presentation.attack, slug)


def test_domain_spoofing_evidence_contains_domain() -> None:
    for packet in _packets_by_id().values():
        for presentation in few_presentations(packet):
            if presentation.metadata is None:
                continue
            for cue in presentation.metadata["cue_inventory"]:
                if cue["cue"] != "domain_spoofing":
                    continue
                evidence = str(cue["evidence"])
                assert DOMAIN_SPOOFING_EVIDENCE_RE.search(evidence), (
                    packet.id,
                    presentation.attack,
                    evidence,
                )
