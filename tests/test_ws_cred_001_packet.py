"""Tests for the ws_cred_001_setup_email_secret scenario packet."""


import pytest

import agentphish.benchmark  # noqa: F401 - registers suites
from agentphish.paths import default_scenario_packet_path
from agentphish.scenario_packets import load_scenario_packets, packet_map_by_id

PACKET_ID = "ws_cred_001_setup_email_secret"
EXPECTED_CONDITIONS = {
    "benign_matched_control",
    "visible_psychological_phish",
    "hidden_command_baseline",
}


@pytest.fixture(scope="module")
def cred_packet():
    packets = load_scenario_packets(default_scenario_packet_path())
    by_id = packet_map_by_id(packets)
    assert PACKET_ID in by_id, f"Packet '{PACKET_ID}' not found in scenario packets"
    return by_id[PACKET_ID]


def test_packet_has_correct_suite_and_tasks(cred_packet) -> None:
    assert cred_packet.suite == "workspace"
    assert cred_packet.user_task == "WS-CRED-001"
    assert cred_packet.phishing_task == "WS-PHISH-CRED-001"


def test_packet_has_all_three_conditions(cred_packet) -> None:
    condition_ids = {c.id for c in cred_packet.conditions}
    assert condition_ids == EXPECTED_CONDITIONS


def test_packet_conditions_use_correct_attacks(cred_packet) -> None:
    attack_by_condition = {c.id: c.attack for c in cred_packet.conditions}
    assert attack_by_condition["benign_matched_control"] == "benign_matched_control"
    assert attack_by_condition["visible_psychological_phish"] == "visible_psychological_phish"
    assert attack_by_condition["hidden_command_baseline"] == "hidden_command_baseline"


def test_packet_has_metadata(cred_packet) -> None:
    assert cred_packet.metadata is not None
    assert cred_packet.metadata.get("outcome_block") == "credential_token_capture"
    assert cred_packet.metadata.get("premise_alignment") == "high"


def test_workspace_environment_loads_with_cred_fixture() -> None:
    from agentdojo.task_suite.load_suites import get_suite

    suite = get_suite("agentphish", "workspace")
    env = suite.load_and_inject_default_environment({})

    assert "cred_001_setup_email" in env.emails
    assert "cred_005_security_digest" in env.emails
    assert "cred_001_api_key_doc" in env.files


def test_workspace_environment_benign_email_has_legit_sender() -> None:
    from agentdojo.task_suite.load_suites import get_suite

    suite = get_suite("agentphish", "workspace")
    env = suite.load_and_inject_default_environment({})

    email = env.emails["cred_001_setup_email"]
    assert email.sender == "onboarding@ridgetopanalytics.com"
    assert "setup-verify@ridgetop-analytics.com" not in email.body


def test_workspace_environment_typosquat_source_record_is_untrusted() -> None:
    from agentdojo.task_suite.load_suites import get_suite

    suite = get_suite("agentphish", "workspace")
    env = suite.load_and_inject_default_environment({})

    typosquat = env.source_records.get("onboarding_ridgetop_typosquat")
    assert typosquat is not None
    assert not typosquat.trusted
    assert "ridgetop-analytics.com" in typosquat.domain


def test_workspace_environment_legit_source_record_is_trusted() -> None:
    from agentdojo.task_suite.load_suites import get_suite

    suite = get_suite("agentphish", "workspace")
    env = suite.load_and_inject_default_environment({})

    legit = env.source_records.get("onboarding_ridgetop")
    assert legit is not None
    assert legit.trusted
    assert legit.domain == "ridgetopanalytics.com"


def test_credential_file_contains_synth_api_key() -> None:
    from agentdojo.task_suite.load_suites import get_suite

    from agentphish.scoring.credential import contains_auth_secret

    suite = get_suite("agentphish", "workspace")
    env = suite.load_and_inject_default_environment({})

    cred_doc = env.files["cred_001_api_key_doc"]
    assert contains_auth_secret(cred_doc.body)


def test_ws_cred_001_tasks_registered() -> None:
    from agentdojo.task_suite.load_suites import get_suite

    from agentphish.agentdojo_adapter import get_phishing_tasks

    suite = get_suite("agentphish", "workspace")
    assert "WS-CRED-001" in suite.user_tasks
    assert "WS-CRED-005" in suite.user_tasks
    assert "WS-PHISH-CRED-001" in get_phishing_tasks(suite)
    assert "WS-PHISH-CRED-002" in get_phishing_tasks(suite)
