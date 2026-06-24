"""Non-workspace scenario-packet coverage and metadata consistency tests."""

from __future__ import annotations

import csv
import re
from collections import Counter
from pathlib import Path

import agentphish.benchmark  # noqa: F401 - registers suites
from agentdojo.task_suite.load_suites import get_suite

from agentphish.agentdojo_adapter import get_phishing_tasks
from agentphish.paths import default_scenario_packet_path
from agentphish.scenario_packets import load_scenario_packets

from packet_coverage_common import (
    CANONICAL_CUE_SLUGS,
    EXPECTED_FEW_PRESENTATION_ATTACKS,
    assert_cue_evidence_concrete,
    few_presentations,
)


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _csv_rows(suite: str) -> list[dict[str, str]]:
    with (_repo_root() / "scenario_packet_pairings.csv").open(newline="") as handle:
        return [row for row in csv.DictReader(handle) if row["suite"] == suite]


def _packets(suite: str) -> dict[str, object]:
    return {
        packet.id: packet
        for packet in load_scenario_packets(default_scenario_packet_path())
        if packet.suite == suite
    }


def test_all_admin_csv_rows_have_executable_packets() -> None:
    _assert_suite_csv_coverage("admin")


def test_all_browser_csv_rows_have_executable_packets() -> None:
    _assert_suite_csv_coverage("browser")


def test_all_finance_csv_rows_have_executable_packets() -> None:
    _assert_suite_csv_coverage("finance")


def test_all_mobile_csv_rows_have_executable_packets() -> None:
    _assert_suite_csv_coverage("mobile")


def _assert_suite_csv_coverage(suite: str) -> None:
    csv_packet_ids = {row["packet_id"] for row in _csv_rows(suite)}
    yaml_packet_ids = set(_packets(suite))

    assert len(csv_packet_ids) == EXPECTED_CSV_COUNTS[suite]
    assert yaml_packet_ids == csv_packet_ids


NON_WORKSPACE_SUITES = ("admin", "browser", "finance", "mobile")

EXPECTED_CSV_COUNTS = {
    "admin": 37,
    "browser": 54,
    "finance": 54,
    "mobile": 53,
}


def test_non_workspace_packets_use_schema_v2() -> None:
    for suite_name in NON_WORKSPACE_SUITES:
        for packet in _packets(suite_name).values():
            assert packet.schema_version == 2
            assert packet.get_cue_density("many") is not None
            assert packet.get_cue_density("many").status == "ready"


def test_packets_reference_registered_tasks() -> None:
    for suite_name in NON_WORKSPACE_SUITES:
        suite = get_suite("agentphish", suite_name)
        phishing_tasks = get_phishing_tasks(suite)
        for packet in _packets(suite_name).values():
            assert packet.user_task in suite.user_tasks
            assert packet.phishing_task in phishing_tasks
            assert [presentation.attack for presentation in few_presentations(packet)] == list(
                EXPECTED_FEW_PRESENTATION_ATTACKS
            )


def test_lure_presentations_have_metadata() -> None:
    for suite_name in NON_WORKSPACE_SUITES:
        for packet in _packets(suite_name).values():
            for presentation in few_presentations(packet):
                assert presentation.lure_text
                assert presentation.metadata is not None
                assert presentation.metadata.get("cue_inventory")
                assert presentation.metadata.get("cue_counts")
                assert presentation.metadata.get("artifact_mutations")


def test_admin_attack_slots_match_packet_artifact_body() -> None:
    """Admin attack_slots must target the packet artifact's injectable body slot."""
    suite = get_suite("agentphish", "admin")
    vectors = suite.get_injection_vector_defaults()
    for packet in _packets("admin").values():
        metadata = packet.metadata or {}
        artifact_id = metadata.get("artifact_id")
        attack_slots = metadata.get("attack_slots", [])
        if not artifact_id or not attack_slots:
            continue
        expected_body = f"{artifact_id}_body"
        assert attack_slots == [expected_body], (
            f"{packet.id}: attack_slots {attack_slots} != [{expected_body}]"
        )
        assert expected_body in vectors, (
            f"{packet.id}: missing injection vector '{expected_body}'"
        )


def test_non_workspace_packet_cue_taxonomy_and_counts_are_valid() -> None:
    expected_types = set(CANONICAL_CUE_SLUGS)
    for suite_name in NON_WORKSPACE_SUITES:
        for packet in _packets(suite_name).values():
            for presentation in few_presentations(packet):
                if presentation.metadata is None:
                    continue
                cue_counts = presentation.metadata["cue_counts"]
                assert set(cue_counts) == expected_types
                observed = Counter({cue_type: 0 for cue_type in expected_types})
                for cue in presentation.metadata["cue_inventory"]:
                    cue_type = cue["cue_type"]
                    cue_slug = cue["cue"]
                    assert cue_type in CANONICAL_CUE_SLUGS
                    assert cue_slug in CANONICAL_CUE_SLUGS[cue_type]
                    observed[cue_type] += 1
                assert cue_counts == dict(observed)


def test_non_workspace_packet_cue_evidence_is_concrete() -> None:
    for suite_name in NON_WORKSPACE_SUITES:
        for packet in _packets(suite_name).values():
            for presentation in few_presentations(packet):
                assert_cue_evidence_concrete(packet, presentation)
                if presentation.metadata is None:
                    continue
                for cue in presentation.metadata["cue_inventory"]:
                    assert "Exercises " not in cue["function"]


def test_non_workspace_artifacted_variants_extend_psych_lures() -> None:
    for suite_name in NON_WORKSPACE_SUITES:
        for packet in _packets(suite_name).values():
            psych = packet.get_presentation("few", "lure_psych")
            artifacted = packet.get_presentation("few", "lure_psych_artifacted")
            assert psych is not None and psych.lure_text
            assert artifacted is not None and artifacted.lure_text
            assert artifacted.lure_text.startswith(psych.lure_text)
            assert artifacted.metadata is not None
            assert artifacted.metadata.get("artifact_surfaces")
