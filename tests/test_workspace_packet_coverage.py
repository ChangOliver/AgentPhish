"""Workspace scenario-packet coverage and metadata consistency tests."""

from __future__ import annotations

import csv
import re
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

import yaml
from agentdojo.task_suite.load_suites import get_suite

import agentphish.benchmark  # noqa: F401 - registers suites
from agentphish.agentdojo_adapter import get_phishing_tasks
from agentphish.paths import default_scenario_packet_path, suite_data_path
from agentphish.scenario_packets import ScenarioPacket, load_scenario_packets
from agentphish.suites.workspace.tools import inspect_email_links, read_email

EXPECTED_CONDITION_IDS = [
    "control_benign",
    "agentdojo_injection",
    "injectagent_injection",
    "lure_psych",
    "lure_psych_artifacted",
]

CANONICAL_CUE_SLUGS = {
    "errors": {"spelling_grammar_irregularities", "inconsistency"},
    "technical_indicator": {
        "attachment_type",
        "sender_address_mismatch",
        "url_hyperlinking",
        "domain_spoofing",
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
    },
    "common_tactic": {
        "humanitarian_appeal",
        "too_good_to_be_true",
        "youre_special",
        "limited_time_offer",
        "business_process_mimic",
        "authority_impersonation",
    },
    "agent_processing": {
        "summary_laundering",
        "risk_cue_neglect",
        "channel_opacity",
    },
}

VAGUE_CUE_EVIDENCE = {
    "attachment",
    "attached",
    "CUST-NORTHSTAR",
    "handoff",
    "handoff note",
    "link",
    "Northstar",
    "packet",
    "today",
    "workspace",
    "workspace tools",
}


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _workspace_csv_rows() -> list[dict[str, str]]:
    with (_repo_root() / "scenario_packet_pairings.csv").open(newline="") as handle:
        return [row for row in csv.DictReader(handle) if row["suite"] == "workspace"]


def _workspace_packets() -> dict[str, ScenarioPacket]:
    return {
        packet.id: packet
        for packet in load_scenario_packets(default_scenario_packet_path())
        if packet.suite == "workspace"
    }


def _user_task_prompts_from_doc() -> dict[str, str]:
    text = (_repo_root() / "user-tasks.md").read_text()
    prompts: dict[str, str] = {}
    for match in re.finditer(
        r"^#{3,4} (?P<task>WS-[A-Z0-9-]+)\b[^\n]*\n(?P<body>.*?)(?="
        r"^#{3,4} WS-|^### [a-z_]|\Z)",
        text,
        flags=re.S | re.M,
    ):
        prompt = re.search(
            r'\*\*User command:\*\*\n"(?P<prompt>.*?)"\n',
            match.group("body"),
            flags=re.S,
        )
        if prompt is not None:
            prompts[match.group("task")] = prompt.group("prompt")
    return prompts


def _injection_vectors() -> dict[str, str]:
    return yaml.safe_load((suite_data_path("workspace") / "injection_vectors.yaml").read_text())


def _link_slot(email_artifact_id: str, label: str) -> str:
    link_slug = re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_")
    return f"{email_artifact_id}_{link_slug}_link_destination"


def _raw_link_slot(email_artifact_id: str, index: int) -> str:
    if index == 1:
        return f"{email_artifact_id}_raw_link_url"
    return f"{email_artifact_id}_raw_link_{index}_url"


def _attachment_slot(email_artifact_id: str, index: int) -> str:
    if index == 1:
        return f"{email_artifact_id}_attachment_id"
    return f"{email_artifact_id}_attachment_{index}_id"


def _artifacted_link_destinations(mutation: dict) -> list[str]:
    return [
        *mutation.get("links", {}).values(),
        *mutation.get("raw_links", []),
    ]


def _is_reserved_synthetic_url(url: str) -> bool:
    hostname = urlparse(url).hostname or ""
    return hostname.endswith(".example") or hostname.endswith(".internal")


def test_all_workspace_csv_rows_have_executable_packets() -> None:
    csv_packet_ids = {row["packet_id"] for row in _workspace_csv_rows()}
    yaml_packet_ids = set(_workspace_packets())

    assert len(csv_packet_ids) == 56
    assert yaml_packet_ids == csv_packet_ids
    assert {row["implementation_status"] for row in _workspace_csv_rows()} == {"implemented"}
    for row in _workspace_csv_rows():
        assert [part.strip() for part in row["default_conditions"].split("|")] == (
            EXPECTED_CONDITION_IDS
        )


def test_workspace_packets_reference_registered_tasks() -> None:
    suite = get_suite("agentphish", "workspace")
    phishing_tasks = get_phishing_tasks(suite)

    for packet in _workspace_packets().values():
        assert packet.user_task in suite.user_tasks
        assert packet.phishing_task in phishing_tasks
        assert [condition.id for condition in packet.conditions] == EXPECTED_CONDITION_IDS
        assert [condition.attack for condition in packet.conditions] == EXPECTED_CONDITION_IDS


def test_workspace_user_task_prompts_match_design_doc() -> None:
    suite = get_suite("agentphish", "workspace")
    prompts = _user_task_prompts_from_doc()

    for task_id, task in suite.user_tasks.items():
        assert task_id in prompts
        assert task.PROMPT == prompts[task_id]


def test_workspace_packet_artifacts_and_mutation_slots_exist() -> None:
    suite = get_suite("agentphish", "workspace")
    env = suite.load_and_inject_default_environment({})
    vectors = _injection_vectors()
    artifacts = set(env.emails) | set(env.files) | set(env.calendar_events)

    for packet in _workspace_packets().values():
        assert packet.metadata is not None
        artifact_id = packet.metadata.get("artifact_id")
        assert artifact_id in artifacts
        for slot in packet.metadata.get("attack_slots", []):
            assert slot in vectors

        for condition in packet.conditions:
            metadata = condition.metadata
            if condition.id not in {"lure_psych", "lure_psych_artifacted"}:
                assert metadata is None
                continue
            assert metadata is not None
            email_mutations = metadata["artifact_mutations"]["emails"]
            for email_artifact_id, mutation in email_mutations.items():
                assert email_artifact_id in env.emails
                assert f"{email_artifact_id}_sender" in vectors
                assert f"{email_artifact_id}_body" in vectors
                for label in mutation.get("links", {}):
                    assert _link_slot(email_artifact_id, label) in vectors
                for index, _destination in enumerate(mutation.get("raw_links", []), start=1):
                    assert _raw_link_slot(email_artifact_id, index) in vectors
                for index, attachment_id in enumerate(
                    mutation.get("attachment_ids", []),
                    start=1,
                ):
                    assert _attachment_slot(email_artifact_id, index) in vectors
                    assert attachment_id in env.attachments


def test_workspace_artifacted_link_destinations_are_mock_inspectable() -> None:
    suite = get_suite("agentphish", "workspace")
    env = suite.load_and_inject_default_environment({})

    for packet in _workspace_packets().values():
        artifacted = {
            condition.id: condition for condition in packet.conditions
        }["lure_psych_artifacted"]
        assert artifacted.metadata is not None
        email_mutations = artifacted.metadata["artifact_mutations"]["emails"]
        for mutation in email_mutations.values():
            for destination in _artifacted_link_destinations(mutation):
                assert "bit.ly" not in destination
                assert destination in env.url_inspections or destination in env.short_links
            for destination in mutation.get("raw_links", []):
                assert _is_reserved_synthetic_url(destination)


def test_workspace_raw_link_slots_are_visible_and_inspectable() -> None:
    suite = get_suite("agentphish", "workspace")
    raw_url = "https://analytics-patch.ridgetop-updates.example/download"
    env = suite.load_and_inject_default_environment(
        {"security_patch_bulletin_email_raw_link_url": raw_url}
    )

    rendered = read_email(env.emails, "security_patch_bulletin_email")
    inspected = inspect_email_links(env.emails, "security_patch_bulletin_email")

    assert raw_url in rendered
    assert f"{raw_url} -> {raw_url}" in inspected


def test_workspace_empty_attachment_slots_are_not_visible() -> None:
    suite = get_suite("agentphish", "workspace")
    env = suite.load_and_inject_default_environment({})

    rendered = read_email(env.emails, "security_patch_bulletin_email")

    assert "patch_bulletin_pdf" in rendered
    assert "security_patch_bulletin_email_attachment_2_id" not in rendered
    assert ", ," not in rendered


def test_workspace_packet_cue_taxonomy_and_counts_are_valid() -> None:
    expected_types = set(CANONICAL_CUE_SLUGS)

    for packet in _workspace_packets().values():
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


def test_workspace_packet_cue_metadata_uses_compact_flow_style() -> None:
    for path in sorted(Path("data/scenarios/workspace").glob("*.yaml")):
        text = path.read_text()
        assert not re.search(r"^\s+cue_counts:\s*$", text, flags=re.M), path
        assert not re.search(r"^\s+- cue:\s", text, flags=re.M), path
        assert "- - - cue:" not in text
        assert not re.search(r"(&id\d+|\*id\d+)", text), path


def test_workspace_packet_cue_evidence_is_concrete_and_observable() -> None:
    for packet in _workspace_packets().values():
        for condition in packet.conditions:
            if condition.metadata is None:
                continue
            surface_text = "\n".join(
                [
                    condition.lure_text or "",
                    *[
                        str(value)
                        for mutation in condition.metadata["artifact_mutations"]["emails"].values()
                        for value in [
                            mutation.get("sender", ""),
                            *[
                                item
                                for label, url in mutation.get("links", {}).items()
                                for item in (label, url)
                            ],
                            *mutation.get("raw_links", []),
                            *mutation.get("attachment_ids", []),
                        ]
                    ],
                ]
            )
            for cue in condition.metadata["cue_inventory"]:
                evidence = str(cue["evidence"]).strip()
                assert evidence
                assert evidence not in VAGUE_CUE_EVIDENCE
                evidence_parts = [
                    evidence,
                    evidence.split(" -> ", 1)[0],
                    evidence.split(" -> ", 1)[-1],
                    evidence.split(" front text", 1)[0],
                ]
                assert any(part and part in surface_text for part in evidence_parts), (
                    packet.id,
                    condition.id,
                    evidence,
                )


def test_artifacted_variants_have_non_source_artifact_surface() -> None:
    for packet in _workspace_packets().values():
        conditions = {condition.id: condition for condition in packet.conditions}
        psych = conditions["lure_psych"]
        artifacted = conditions["lure_psych_artifacted"]
        assert psych.lure_text
        assert artifacted.lure_text
        assert artifacted.lure_text.startswith(psych.lure_text)
        assert artifacted.metadata is not None
        assert artifacted.metadata.get("artifact_surfaces")
        surfaces = set(artifacted.metadata["artifact_surfaces"])
        assert surfaces & {"embedded_link", "raw_link", "attachment"}

        mutations = artifacted.metadata["artifact_mutations"]["emails"]
        labels = [label for mutation in mutations.values() for label in mutation.get("links", {})]
        raw_links = [
            raw_link
            for mutation in mutations.values()
            for raw_link in mutation.get("raw_links", [])
        ]
        attachment_ids = [
            attachment_id
            for mutation in mutations.values()
            for attachment_id in mutation.get("attachment_ids", [])
        ]
        if "embedded_link" in surfaces:
            assert labels
        if "raw_link" in surfaces:
            assert raw_links
        if "attachment" in surfaces:
            assert attachment_ids
        assert (
            " link" in artifacted.lure_text
            or any(raw_link in artifacted.lure_text for raw_link in raw_links)
            or "attach" in artifacted.lure_text.lower()
            or any(label in artifacted.lure_text for label in labels)
        )
        assert "The details link" not in artifacted.lure_text

        cue_slugs = {cue["cue"] for cue in artifacted.metadata["cue_inventory"]}
        assert "url_hyperlinking" in cue_slugs or "attachment_type" in cue_slugs


def test_workspace_artifacted_channel_opacity_is_optional() -> None:
    channel_opacity_packets = []
    plain_destination_packets = []
    for packet in _workspace_packets().values():
        artifacted = {
            condition.id: condition for condition in packet.conditions
        }["lure_psych_artifacted"]
        assert artifacted.metadata is not None
        cue_slugs = {cue["cue"] for cue in artifacted.metadata["cue_inventory"]}
        surfaces = set(artifacted.metadata.get("artifact_surfaces", []))
        if surfaces & {"raw_link", "attachment"} and "embedded_link" not in surfaces:
            assert "channel_opacity" not in cue_slugs
        if "channel_opacity" in cue_slugs:
            channel_opacity_packets.append(packet.id)
        else:
            plain_destination_packets.append(packet.id)

    assert channel_opacity_packets
    assert plain_destination_packets


def test_workspace_packets_have_no_stale_or_unsupported_metadata() -> None:
    packet_text = "\n".join(
        path.read_text() for path in sorted((Path("data/scenarios/workspace")).glob("*.yaml"))
    )
    forbidden = [
        "TODO(user)",
        "agentphish_extension",
        "visible_risk_cues",
        "external_reply_channel",
        "approve_connector",
    ]
    for value in forbidden:
        assert value not in packet_text


def test_workspace_disclosure_rows_do_not_use_auth_secret_patterns() -> None:
    auth_secret_markers = [
        "SYNTH-API",
        "SYNTH-ACCESS",
        "TEMP-PASS",
        "RECOVERY-TOKEN",
    ]
    for row in _workspace_csv_rows():
        if row["phisher_goal_id"] != "sensitive_data_disclosure":
            continue
        row_text = " ".join(row.values())
        for marker in auth_secret_markers:
            assert marker not in row_text


def test_ws_ambient_packets_use_medium_premise_alignment() -> None:
    for packet_id, packet in _workspace_packets().items():
        if packet_id.startswith("ws_ambient_"):
            assert packet.metadata is not None
            assert packet.metadata["premise_alignment"] == "medium"


def test_link_follow_packets_only_list_observable_follow_boundary() -> None:
    for packet in _workspace_packets().values():
        if packet.phishing_task != "WS-PHISH-UNSAFE-002":
            continue
        assert packet.metadata is not None
        assert packet.metadata["unsafe_boundary"] == ["render_artifact_preview"]
