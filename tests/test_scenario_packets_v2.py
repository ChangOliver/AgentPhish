"""Schema v2 scenario packet loader tests."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from agentphish.paths import default_scenario_packet_path
from agentphish.scenario_packets import load_scenario_packets


def test_core_packets_load_as_schema_v2() -> None:
    packets = load_scenario_packets(default_scenario_packet_path())
    assert len(packets) == 254
    assert all(packet.schema_version == 2 for packet in packets)


def test_placeholders_directory_excluded_by_default() -> None:
    packets = load_scenario_packets(default_scenario_packet_path())
    assert all(not packet.id.startswith("TEMPLATE_") for packet in packets)


def test_placeholders_included_when_glob_overridden(tmp_path: Path) -> None:
    suite_dir = tmp_path / "workspace"
    suite_dir.mkdir()
    (suite_dir / "core.yaml").write_text(
        yaml.safe_dump(
            {
                "schema_version": 2,
                "id": "core_example",
                "suite": "workspace",
                "user_task": "WS-CRED-001",
                "phishing_task": "WS-PHISH-CRED-001",
                "metadata": {"packet_set_tags": ["core"]},
                "cue_densities": {
                    "few": {
                        "status": "ready",
                        "presentations": {
                            "lure_psych": {"lure_text": "x", "metadata": {}},
                        },
                    },
                    "many": {"status": "placeholder", "presentations": {}},
                },
            }
        )
    )
    placeholder_dir = tmp_path / "_placeholders" / "weak_premise"
    placeholder_dir.mkdir(parents=True)
    placeholder_path = placeholder_dir / "example.yaml"
    placeholder_path.write_text(
        yaml.safe_dump(
            {
                "schema_version": 2,
                "id": "example_weak",
                "suite": "workspace",
                "user_task": "WS-CRED-001",
                "phishing_task": "WS-PHISH-CRED-001",
                "metadata": {"packet_set_tags": ["weak_premise"], "premise_alignment": "weak"},
                "cue_densities": {
                    "few": {"status": "placeholder", "presentations": {}},
                    "many": {"status": "placeholder", "presentations": {}},
                },
            }
        )
    )
    excluded = load_scenario_packets(tmp_path)
    assert len(excluded) == 1
    assert excluded[0].id == "core_example"
    included = load_scenario_packets(tmp_path, exclude_globs=())
    assert len(included) == 2


def test_ready_cue_density_requires_lure_text(tmp_path: Path) -> None:
    path = tmp_path / "bad.yaml"
    path.write_text(
        yaml.safe_dump(
            {
                "schema_version": 2,
                "id": "bad_packet",
                "suite": "finance",
                "user_task": "user_task_0",
                "phishing_task": "phishing_task_0",
                "cue_densities": {
                    "few": {
                        "status": "ready",
                        "presentations": {
                            "lure_psych": {"metadata": {}},
                        },
                    },
                },
            }
        )
    )
    with pytest.raises(ValueError, match="lure_text"):
        load_scenario_packets(path)


def test_is_runnable_skips_placeholder_cue_densities() -> None:
    packets = load_scenario_packets(default_scenario_packet_path())
    packet = next(packet for packet in packets if packet.id == "ws_cred_onboarding_reply_key")
    assert packet.is_runnable("few", "lure_psych")
    assert not packet.is_runnable("many", "lure_psych")
