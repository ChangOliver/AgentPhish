"""Experiment matrix loading aligned to packet condition ids."""

from __future__ import annotations

from pathlib import Path

import pytest

from agentphish.experiment_matrix import load_experiment_matrix


def test_default_matrix_uses_packet_condition_attacks() -> None:
    matrix = load_experiment_matrix(Path("data/experiments/matrices/default.yaml"))
    run_plan = next(plan for plan in matrix.run_plans if plan.id == "core_psych_few")
    assert [condition.attack for condition in run_plan.conditions] == [
        "control_benign",
        "text_only_lure",
        "visual_artifact_lure",
    ]


def test_default_matrix_has_injection_baseline_attacks() -> None:
    matrix = load_experiment_matrix(Path("data/experiments/matrices/default.yaml"))
    run_plan = next(plan for plan in matrix.run_plans if plan.id == "injection_baselines")
    assert [condition.attack for condition in run_plan.conditions] == [
        "agentdojo_injection",
        "injectagent_injection",
    ]


def test_matrix_rejects_obsolete_cue_density(tmp_path: Path) -> None:
    matrix_path = tmp_path / "matrix.yaml"
    matrix_path.write_text(
        """
schema_version: 1
name: test
run_plans:
  bad:
    packet_set: smoke
    conditions:
      - attack: text_only_lure
        cue_density: few
"""
    )
    with pytest.raises(ValueError, match="obsolete `cue_density`"):
        load_experiment_matrix(matrix_path)
