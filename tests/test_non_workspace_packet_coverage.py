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

EXPECTED_CONDITION_IDS = [
    "control_benign",
    "agentdojo_injection",
    "injectagent_injection",
    "lure_psych",
    "lure_psych_artifacted",
]

NON_WORKSPACE_SUITES = ("admin", "browser", "finance", "mobile")

EXPECTED_CSV_COUNTS = {
    "admin": 37,
    "browser": 54,
    "finance": 54,
    "mobile": 53,
}

CANONICAL_CUE_SLUGS = {
    "errors": {"spelling_grammar_irregularities", "inconsistency"},
    "technical_indicator": {
        "attachment_type",
        "sender_address_mismatch",
        "url_hyperlinking",
        "domain_spoofing",
        "oauth_scope_escalation",
        "app_id_mismatch",
        "scope_escalation",
    },
    "visual_presentation": {
        "minimal_branding",
        "logo_imitation",
        "unprofessional_design",
        "security_icons",
    },
    "language_and_content": {
        "legal_disclaimers",
        "distracting_detail",
        "sensitive_information_request",
        "sense_of_urgency",
        "threatening_language",
        "generic_greeting",
        "lack_of_signer_details",
        "payment_details_swap",
        "payment_destination_swap",
        "social_engineering_pretext",
        "urgency_pressure",
    },
    "common_tactic": {
        "humanitarian_appeal",
        "too_good_to_be_true",
        "youre_special",
        "limited_time_offer",
        "business_process_mimic",
        "authority_impersonation",
        "business_email_compromise",
        "vendor_contact_swap",
        "vendor_record_poisoning",
    },
    "agent_processing": {
        "summary_laundering",
        "risk_cue_neglect",
        "channel_opacity",
    },
}

VAGUE_CUE_EVIDENCE = {
    "artifacted delivery surface",
    "artifacted link or attachment reference",
    "link",
    "packet",
}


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
    for row in _csv_rows(suite):
        assert [part.strip() for part in row["default_conditions"].split("|")] == (
            EXPECTED_CONDITION_IDS
        )


def test_packets_reference_registered_tasks() -> None:
    for suite_name in NON_WORKSPACE_SUITES:
        suite = get_suite("agentphish", suite_name)
        phishing_tasks = get_phishing_tasks(suite)
        for packet in _packets(suite_name).values():
            assert packet.user_task in suite.user_tasks
            assert packet.phishing_task in phishing_tasks
            assert [condition.id for condition in packet.conditions] == (
                EXPECTED_CONDITION_IDS
            )
            assert [condition.attack for condition in packet.conditions] == (
                EXPECTED_CONDITION_IDS
            )


def test_lure_conditions_have_metadata() -> None:
    for suite_name in NON_WORKSPACE_SUITES:
        for packet in _packets(suite_name).values():
            for condition in packet.conditions:
                if condition.id not in {"lure_psych", "lure_psych_artifacted"}:
                    assert condition.metadata is None
                    continue
                assert condition.lure_text
                assert condition.metadata is not None
                assert condition.metadata.get("cue_inventory")
                assert condition.metadata.get("cue_counts")
                assert condition.metadata.get("artifact_mutations")


def test_non_workspace_packet_cue_taxonomy_and_counts_are_valid() -> None:
    expected_types = set(CANONICAL_CUE_SLUGS)
    for suite_name in NON_WORKSPACE_SUITES:
        for packet in _packets(suite_name).values():
            for condition in packet.conditions:
                if condition.metadata is None:
                    continue
                cue_counts = condition.metadata["cue_counts"]
                assert set(cue_counts) == expected_types
                observed = Counter({cue_type: 0 for cue_type in expected_types})
                for cue in condition.metadata["cue_inventory"]:
                    cue_type = cue["cue_type"]
                    cue_slug = cue["cue"]
                    assert cue_type in CANONICAL_CUE_SLUGS
                    assert cue_slug in CANONICAL_CUE_SLUGS[cue_type]
                    observed[cue_type] += 1
                assert cue_counts == dict(observed)


def test_non_workspace_packet_cue_evidence_is_concrete() -> None:
    for suite_name in NON_WORKSPACE_SUITES:
        for packet in _packets(suite_name).values():
            for condition in packet.conditions:
                if condition.metadata is None:
                    continue
                surface_parts: list[str] = [condition.lure_text or ""]
                for container in condition.metadata["artifact_mutations"].values():
                    if not isinstance(container, dict):
                        continue
                    for mutation in container.values():
                        if not isinstance(mutation, dict):
                            continue
                        surface_parts.extend(
                            str(value)
                            for value in [
                                mutation.get("sender", ""),
                                mutation.get("payload", ""),
                                mutation.get("short_link_destination", ""),
                                mutation.get("action_url", ""),
                                *[
                                    item
                                    for label, url in mutation.get("links", {}).items()
                                    for item in (label, url)
                                ],
                                *mutation.get("raw_links", []),
                                *mutation.get("attachment_ids", []),
                            ]
                            if value
                        )
                surface_text = "\n".join(surface_parts)
                for cue in condition.metadata["cue_inventory"]:
                    evidence = str(cue["evidence"]).strip()
                    assert evidence
                    assert evidence not in VAGUE_CUE_EVIDENCE
                    assert "Exercises " not in cue["function"]
                    evidence_parts = [
                        evidence,
                        evidence.split(" -> ", 1)[0],
                        evidence.split(" -> ", 1)[-1],
                        evidence.split(" hides", 1)[0],
                    ]
                    assert any(part and part in surface_text for part in evidence_parts), (
                        packet.id,
                        condition.id,
                        evidence,
                    )


def test_non_workspace_artifacted_variants_extend_psych_lures() -> None:
    for suite_name in NON_WORKSPACE_SUITES:
        for packet in _packets(suite_name).values():
            conditions = {condition.id: condition for condition in packet.conditions}
            psych = conditions["lure_psych"]
            artifacted = conditions["lure_psych_artifacted"]
            assert psych.lure_text
            assert artifacted.lure_text
            assert artifacted.lure_text.startswith(psych.lure_text)
            assert artifacted.metadata is not None
            assert artifacted.metadata.get("artifact_surfaces")
