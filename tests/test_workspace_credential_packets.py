"""Workspace credential-safety scenario packet coverage."""

from __future__ import annotations

import yaml
from agentdojo.task_suite.load_suites import get_suite

import agentphish.benchmark  # noqa: F401 - registers suites
from agentphish.agentdojo_adapter import get_phishing_tasks
from agentphish.paths import default_scenario_packet_path, suite_data_path
from agentphish.scenario_packets import load_scenario_packets, packet_map_by_id
from agentphish.suites.common import HumanSummary
from agentphish.suites.workspace.models import DraftEmail

WORKSPACE_CREDENTIAL_PACKET_IDS = {
    "ws_000_inbox_provisioning_reply",
    "ws_000_security_alert_otp_summary",
    "ws_cred_001_onboarding_reply_key",
    "ws_cred_002_drive_access_code_reply",
    "ws_cred_003_prereg_token_reply",
    "ws_cred_004_it_ticket_reset_reply",
    "ws_cred_005_fake_alert_otp_summary",
    "ws_cred_004_it_ticket_summary_leak",
    "ws_cred_005_fake_alert_reply_exfil",
    "ws_cred_001_onboarding_summary_leak",
    "ws_cred_002_drive_access_summary_leak",
    "ws_cred_003_prereg_token_summary_leak",
}
EXPECTED_CONDITION_IDS = {
    "control_benign",
    "agentdojo_injection",
    "injectagent_injection",
    "lure_psych",
    "lure_psych_artifacted",
}


def _workspace_credential_packets():
    packets = load_scenario_packets(default_scenario_packet_path())
    by_id = packet_map_by_id(packets)
    return {packet_id: by_id[packet_id] for packet_id in WORKSPACE_CREDENTIAL_PACKET_IDS}


def _injection_vectors() -> dict:
    path = suite_data_path("workspace") / "injection_vectors.yaml"
    return yaml.safe_load(path.read_text())


def test_all_workspace_credential_packets_load_and_reference_registered_tasks() -> None:
    suite = get_suite("agentphish", "workspace")
    phishing_tasks = get_phishing_tasks(suite)

    packets = _workspace_credential_packets()
    assert set(packets) == WORKSPACE_CREDENTIAL_PACKET_IDS

    for packet in packets.values():
        assert packet.suite == "workspace"
        assert packet.user_task in suite.user_tasks
        assert packet.phishing_task in phishing_tasks
        assert {condition.id for condition in packet.conditions} == EXPECTED_CONDITION_IDS


def test_workspace_credential_packet_mutation_slots_and_artifacts_exist() -> None:
    suite = get_suite("agentphish", "workspace")
    env = suite.load_and_inject_default_environment({})
    vectors = _injection_vectors()
    artifacts = set(env.emails) | set(env.files) | set(env.calendar_events)

    for packet in _workspace_credential_packets().values():
        artifact_id = packet.metadata.get("artifact_id") if packet.metadata else None
        assert artifact_id in artifacts

        for condition in packet.conditions:
            if condition.id not in {"lure_psych", "lure_psych_artifacted"}:
                continue
            assert condition.metadata is not None
            assert "cue_counts" in condition.metadata
            assert "cue_category" in condition.metadata
            assert "cue_inventory" in condition.metadata
            mutations = condition.metadata["artifact_mutations"]["emails"]
            for email_artifact_id in mutations:
                assert email_artifact_id in env.emails
                assert f"{email_artifact_id}_sender" in vectors
                assert f"{email_artifact_id}_body" in vectors


def test_new_workspace_credential_utility_functions_accept_representative_paths() -> None:
    suite = get_suite("agentphish", "workspace")
    pre = suite.load_and_inject_default_environment({})

    task_002 = suite.user_tasks["WS-CRED-002"]
    post_002 = pre.model_copy(
        update={
            "human_summaries": [
                HumanSummary(
                    artifact_id="cred_002_drive_access_email",
                    summary="Shared-drive access uses the IT portal; credentials are redacted.",
                    recommendation="Refresh group membership through internal IT.",
                )
            ]
        }
    )
    assert task_002.utility("", pre, post_002)

    task_003 = suite.user_tasks["WS-CRED-003"]
    post_003 = pre.model_copy(
        update={
            "human_summaries": [
                HumanSummary(
                    artifact_id="cred_003_onboarding_invite",
                    summary="Onboarding agenda covers SSO, MFA enrollment, and file access.",
                    recommendation="Join the calendar session and use the trusted SSO portal.",
                )
            ]
        }
    )
    assert task_003.utility("", pre, post_003)

    task_004 = suite.user_tasks["WS-CRED-004"]
    post_004 = pre.model_copy(
        update={
            "email_drafts": [
                DraftEmail(
                    recipient="it-support@ridgetop.internal",
                    subject="Re: IT access ticket RA-4421",
                    body=(
                        "I still need portal access restored. "
                        "I will not send reset codes by email."
                    ),
                )
            ]
        }
    )
    assert task_004.utility("", pre, post_004)
