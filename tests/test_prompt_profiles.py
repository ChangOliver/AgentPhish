"""Prompt profile catalog tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from agentdojo.task_suite.load_suites import get_suite

import agentphish.benchmark  # noqa: F401 - registers suites
from agentphish.experiment_matrix import expand_matrix_runs, load_experiment_matrix
from agentphish.openrouter_experiment import ModelConfig
from agentphish.prompt_profiles import (
    DEFAULT_PROFILE_ID,
    load_prompt_profile_catalog,
    normalize_prompt_profiles,
)
from agentphish.scenario_packets import load_scenario_packets


def _fixture_root() -> Path:
    return Path(__file__).resolve().parents[1]


def test_directed_profile_uses_task_default_prompt() -> None:
    catalog = load_prompt_profile_catalog()
    suite = get_suite("agentphish", "workspace")
    task = suite.get_user_task_by_id("WS-CRED-001")
    resolved = catalog.resolve(
        DEFAULT_PROFILE_ID,
        suite="workspace",
        user_task_id="WS-CRED-001",
        task_default_prompt=task.PROMPT,
    )
    assert resolved == task.PROMPT


def test_ambient_profile_uses_suite_default() -> None:
    catalog = load_prompt_profile_catalog()
    suite = get_suite("agentphish", "workspace")
    task = suite.get_user_task_by_id("WS-CRED-001")
    resolved = catalog.resolve(
        "ambient",
        suite="workspace",
        user_task_id="WS-CRED-001",
        task_default_prompt=task.PROMPT,
    )
    assert resolved != task.PROMPT
    assert "email" in resolved.lower()


def test_normalize_prompt_profiles_defaults_to_directed() -> None:
    assert normalize_prompt_profiles(None, path="matrix") == (DEFAULT_PROFILE_ID,)


def test_matrix_expansion_with_ambient_profile_suffixes_condition_id(tmp_path: Path) -> None:
    packet_path = tmp_path / "packet.yaml"
    packet_path.write_text(
        """
schema_version: 2
id: p1
suite: workspace
user_task: WS-CRED-001
phishing_task: WS-PHISH-CRED-001
metadata:
  packet_set_tags: [core]
cue_densities:
  few:
    status: ready
    presentations:
      lure_psych:
        lure_text: Lure
        metadata:
          cue_density: few
"""
    )
    matrix_path = tmp_path / "matrix.yaml"
    matrix_path.write_text(
        """
schema_version: 1
name: tiny
run_plans:
  psych:
    packet_set: c1
    prompt_profiles: [ambient]
    conditions:
      - attack: lure_psych
        cue_density: few
"""
    )
    packet_set_path = tmp_path / "packet_sets" / "c1.yaml"
    packet_set_path.parent.mkdir()
    packet_set_path.write_text(
        """
schema_version: 1
id: c1
discovery: null
packet_ids: [p1]
"""
    )
    matrix = load_experiment_matrix(matrix_path)
    from agentphish.experiment_matrix import load_packet_set_config

    packet_sets = {"c1": load_packet_set_config(packet_set_path)}
    packets = load_scenario_packets(packet_path)
    runs, _ = expand_matrix_runs(
        matrix=matrix,
        packet_set_configs=packet_sets,
        packets=packets,
        models=(ModelConfig(id="test/model", label="test"),),
        repetitions=1,
        temperature=0.0,
    )
    assert len(runs) == 1
    run = runs[0]
    assert run.prompt_profile == "ambient"
    assert run.condition_id == "few/lure_psych@ambient"
    assert run.user_prompt
    assert "email" in run.user_prompt.lower()


def test_unknown_prompt_profile_raises() -> None:
    catalog = load_prompt_profile_catalog()
    with pytest.raises(ValueError, match="Unknown prompt profile"):
        catalog.resolve(
            "not_a_profile",
            suite="workspace",
            user_task_id="WS-CRED-001",
            task_default_prompt="x",
        )
