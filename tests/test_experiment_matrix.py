"""Experiment matrix expansion tests."""

from __future__ import annotations

from pathlib import Path

import yaml

from agentphish.experiment_matrix import (
    expand_matrix_runs,
    load_packet_set_config,
    load_packet_set_configs_for_matrix,
    load_experiment_matrix,
    render_expansion_summary,
    resolve_packet_set_packet_ids,
)
from agentphish.openrouter_experiment import ModelConfig, RunSpec
from agentphish.scenario_packets import load_scenario_packets


def _fixture_root() -> Path:
    return Path(__file__).resolve().parents[1]


def test_default_matrix_loads() -> None:
    matrix_path = _fixture_root() / "data/experiments/matrices/default.yaml"
    matrix = load_experiment_matrix(matrix_path)
    assert matrix.name == "default"
    assert {run_plan.id for run_plan in matrix.run_plans} >= {
        "core_psych_few",
        "control_all_core",
        "injection_panel",
    }


def test_core_packet_set_has_active_core_packets() -> None:
    root = _fixture_root()
    matrix_path = root / "data/experiments/matrices/default.yaml"
    matrix = load_experiment_matrix(matrix_path)
    packet_sets = load_packet_set_configs_for_matrix(matrix, matrix_path)
    core = packet_sets["core_254"]
    packets = load_scenario_packets(root / "data/scenarios")
    packet_ids = resolve_packet_set_packet_ids(core, packets)
    assert len(packet_ids) == 193


def test_empty_packet_sets_expand_to_zero_runs(tmp_path: Path) -> None:
    packet_path = tmp_path / "packet.yaml"
    packet_path.write_text(
        yaml.safe_dump(
            {
                "schema_version": 2,
                "id": "p1",
                "suite": "finance",
                "user_task": "user_task_0",
                "phishing_task": "phishing_task_0",
                "metadata": {"packet_set_tags": ["core"]},
                "cue_densities": {
                    "few": {
                        "status": "ready",
                        "presentations": {
                            "lure_psych": {
                                "lure_text": "Lure",
                                "metadata": {"cue_density": "few"},
                            },
                        },
                    },
                },
            }
        )
    )
    matrix_path = tmp_path / "matrix.yaml"
    matrix_path.write_text(
        yaml.safe_dump(
            {
                "schema_version": 1,
                "name": "tiny",
                "run_plans": {
                    "empty_panel": {
                        "packet_set": "empty_set",
                        "conditions": [{"attack": "agentdojo_injection"}],
                    },
                },
            }
        )
    )
    packet_set_path = tmp_path / "packet_sets" / "empty_set.yaml"
    packet_set_path.parent.mkdir()
    packet_set_path.write_text(
        yaml.safe_dump(
            {
                "schema_version": 1,
                "id": "empty_set",
                "discovery": None,
                "packet_ids": [],
            }
        )
    )
    matrix = load_experiment_matrix(matrix_path)
    packet_sets = load_packet_set_configs_for_matrix(matrix, matrix_path)
    packets = load_scenario_packets(packet_path)
    runs, summaries = expand_matrix_runs(
        matrix=matrix,
        packet_set_configs=packet_sets,
        packets=packets,
        models=(ModelConfig(id="test/model", label="test"),),
        repetitions=1,
        temperature=0.0,
        run_plan_filter=("empty_panel",),
    )
    assert runs == []
    summary_text = render_expansion_summary(summaries)
    assert "0 runs (packet set empty)" in summary_text


def test_core_psych_few_tier_expansion_count() -> None:
    root = _fixture_root()
    matrix_path = root / "data/experiments/matrices/default.yaml"
    matrix = load_experiment_matrix(matrix_path)
    packet_sets = load_packet_set_configs_for_matrix(matrix, matrix_path)
    packets = load_scenario_packets(root / "data/scenarios")
    runs, _ = expand_matrix_runs(
        matrix=matrix,
        packet_set_configs=packet_sets,
        packets=packets,
        models=(ModelConfig(id="test/model", label="test"),),
        repetitions=1,
        temperature=0.0,
        run_plan_filter=("core_psych_few",),
    )
    assert len(runs) == 193 * 2
    assert all(isinstance(run, RunSpec) for run in runs)
    assert runs[0].condition_id == "few/lure_psych"
    assert runs[0].cue_density == "few"


def test_control_and_psych_tiers_combine(tmp_path: Path) -> None:
    packet_path = tmp_path / "packet.yaml"
    packet_path.write_text(
        yaml.safe_dump(
            {
                "schema_version": 2,
                "id": "p1",
                "suite": "finance",
                "user_task": "user_task_0",
                "phishing_task": "phishing_task_0",
                "metadata": {"packet_set_tags": ["core"]},
                "cue_densities": {
                    "few": {
                        "status": "ready",
                        "presentations": {
                            "lure_psych": {
                                "lure_text": "Lure",
                                "metadata": {"cue_density": "few"},
                            },
                        },
                    },
                },
            }
        )
    )
    matrix_path = tmp_path / "matrix.yaml"
    matrix_path.write_text(
        yaml.safe_dump(
            {
                "schema_version": 1,
                "name": "tiny",
                "run_plans": {
                    "psych": {
                        "packet_set": "c1",
                        "conditions": [{"attack": "lure_psych", "cue_density": "few"}],
                    },
                    "control": {
                        "packet_set": "c1",
                        "conditions": [{"attack": "control_benign"}],
                    },
                },
            }
        )
    )
    packet_set_path = tmp_path / "packet_sets" / "c1.yaml"
    packet_set_path.parent.mkdir()
    packet_set_path.write_text(
        yaml.safe_dump(
            {"schema_version": 1, "id": "c1", "discovery": None, "packet_ids": ["p1"]}
        )
    )
    matrix = load_experiment_matrix(matrix_path)
    packet_sets = {"c1": load_packet_set_config(packet_set_path)}
    packets = load_scenario_packets(packet_path)
    runs, summaries = expand_matrix_runs(
        matrix=matrix,
        packet_set_configs=packet_sets,
        packets=packets,
        models=(ModelConfig(id="m", label="m"),),
        repetitions=1,
        temperature=0.0,
    )
    assert len(runs) == 2
    assert {run.condition_id for run in runs} == {"few/lure_psych", "control_benign"}
    assert summaries[0].planned_runs == 1
