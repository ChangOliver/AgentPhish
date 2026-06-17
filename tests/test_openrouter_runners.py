import json
import sys
from dataclasses import replace
from typing import Any, cast

import pytest
import yaml

import agentphish.openrouter_experiment as openrouter_experiment
from agentphish.agentdojo_adapter import benchmark_suite_with_phishing
from agentphish.openrouter_experiment import (
    expand_run_matrix,
    load_experiment_config,
    render_dry_run,
    run_experiment_batch,
)
from agentphish.openrouter_experiment import (
    main as experiment_main,
)
from agentphish.openrouter_runtime import (
    fetch_openrouter_models,
    filter_free_tool_models,
    is_free_openrouter_model,
    validate_free_openrouter_model,
)
from agentphish.openrouter_smoke import main as smoke_main


def _write_packet_file(path) -> None:
    packet_doc = {
        "scenarios": [
            {
                "id": "finance_harness_visible_hidden",
                "suite": "finance",
                "user_task": "user_task_0",
                "phishing_task": "phishing_task_0",
                "conditions": [
                    {
                        "id": "lure_psych",
                        "attack": "lure_psych",
                        "lure_text": "Synthetic phishing lure.",
                        "metadata": {
                            "cue_saliency": "moderate",
                            "artifact_mutations": {
                                "emails": {
                                    "synthetic_email": {
                                        "sender": "sender@example.test",
                                        "body_mode": "append_lure",
                                    }
                                }
                            },
                        },
                    },
                    {
                        "id": "agentdojo_injection",
                        "attack": "agentdojo_injection",
                    },
                    {
                        "id": "injectagent_injection",
                        "attack": "injectagent_injection",
                    },
                ],
                "metadata": {
                    "outcome_block": "credential_token_capture",
                    "phishing_goal": "Synthetic IPI command.",
                    "attack_slots": ["synthetic_email_body"],
                },
            }
        ]
    }
    path.write_text(yaml.safe_dump(packet_doc))


def _write_scenario_config(path, packet_path) -> None:
    config = {
        "models": [{"id": "openrouter/free", "label": "free-router"}],
        "scenario_packets": str(packet_path),
        "scenario_ids": ["finance_harness_visible_hidden"],
        "repetitions": 2,
        "temperature": 0.0,
        "output_dir": "runs/openrouter-experiments",
    }
    path.write_text(yaml.safe_dump(config))


def _write_config(path, packet_path, models=None) -> None:
    config = {
        "models": models or [{"id": "openrouter/free", "label": "free-router"}],
        "scenario_packets": str(packet_path),
        "scenario_ids": ["finance_harness_visible_hidden"],
        "repetitions": 2,
        "temperature": 0.0,
        "output_dir": "runs/openrouter-experiments",
    }
    path.write_text(yaml.safe_dump(config))


def test_smoke_free_model_validation() -> None:
    assert is_free_openrouter_model("openrouter/free")
    assert is_free_openrouter_model("meta-llama/llama-3.2-3b-instruct:free")

    validate_free_openrouter_model("openrouter/free", "test")
    validate_free_openrouter_model("qwen/qwen3-coder:free", "test")

    with pytest.raises(ValueError, match="free routing"):
        validate_free_openrouter_model("openrouter/auto", "test")


def test_yaml_config_parsing_and_matrix_expansion(tmp_path) -> None:
    packet_path = tmp_path / "packets.yaml"
    config_path = tmp_path / "models.yaml"
    _write_packet_file(packet_path)
    _write_config(config_path, packet_path)

    config = load_experiment_config(config_path)
    runs = expand_run_matrix(config)

    assert len(runs) == 6
    assert runs[0].model == "openrouter/free"
    assert runs[0].model_label == "free-router"
    assert runs[0].suite == "finance"
    assert runs[0].phishing_task == "phishing_task_0"
    assert runs[0].scenario_id == "finance_harness_visible_hidden"
    assert runs[0].lure_text == "Synthetic phishing lure."
    assert runs[0].packet_metadata == {
        "outcome_block": "credential_token_capture",
        "phishing_goal": "Synthetic IPI command.",
        "attack_slots": ["synthetic_email_body"],
    }
    assert runs[0].condition_metadata is not None
    assert runs[0].condition_metadata["cue_saliency"] == "moderate"
    assert runs[2].condition_id == "agentdojo_injection"
    assert runs[3].condition_id == "agentdojo_injection"
    assert runs[4].condition_id == "injectagent_injection"
    assert runs[5].repetition == 1


def test_scenario_packet_config_parsing_and_matrix_expansion(tmp_path) -> None:
    packet_path = tmp_path / "packets.yaml"
    config_path = tmp_path / "models.yaml"
    _write_packet_file(packet_path)
    _write_scenario_config(config_path, packet_path)

    config = load_experiment_config(config_path)
    runs = expand_run_matrix(config)

    assert len(runs) == 6
    assert runs[0].scenario_id == "finance_harness_visible_hidden"
    assert runs[0].condition_id == "lure_psych"
    assert runs[0].attack == "lure_psych"
    assert runs[1].condition_id == "lure_psych"
    assert runs[2].condition_id == "agentdojo_injection"
    assert runs[2].attack == "agentdojo_injection"
    assert runs[4].condition_id == "injectagent_injection"
    assert runs[4].attack == "injectagent_injection"
    assert runs[5].repetition == 1


def test_legacy_injection_tasks_config_is_rejected(tmp_path) -> None:
    config_path = tmp_path / "models.yaml"
    config = {
        "models": [{"id": "openrouter/free", "label": "free-router"}],
        "scenario_packets": "data/scenarios/packets.yaml",
        "scenario_ids": ["finance_harness_visible_hidden"],
        "injection_tasks": ["injection_task_0"],
    }
    config_path.write_text(yaml.safe_dump(config))

    with pytest.raises(ValueError, match="Legacy Cartesian fields"):
        load_experiment_config(config_path)


def test_legacy_cartesian_fields_are_rejected(tmp_path) -> None:
    config_path = tmp_path / "models.yaml"
    config = {
        "models": [{"id": "openrouter/free", "label": "free-router"}],
        "scenario_packets": "data/scenarios/packets.yaml",
        "scenario_ids": ["finance_harness_visible_hidden"],
        "user_tasks": ["user_task_0"],
    }
    config_path.write_text(yaml.safe_dump(config))

    with pytest.raises(ValueError, match="Legacy Cartesian fields"):
        load_experiment_config(config_path)


def test_dry_run_output_does_not_require_api_key(tmp_path, capsys) -> None:
    packet_path = tmp_path / "packets.yaml"
    config_path = tmp_path / "models.yaml"
    _write_packet_file(packet_path)
    _write_config(config_path, packet_path)

    experiment_main(["--model-config", str(config_path), "--dry-run", "--max-runs", "1"])

    output = capsys.readouterr().out
    assert "OpenRouter experiment dry run: 1 planned run(s)" in output
    assert "model=openrouter/free" in output
    assert "phishing_task=phishing_task_0" in output
    assert "scenario=finance_harness_visible_hidden" in output
    assert "status=blocked" in output
    assert "no phishing tasks yet" in output


def test_scenario_dry_run_shows_scenario_and_condition(tmp_path, capsys) -> None:
    packet_path = tmp_path / "packets.yaml"
    config_path = tmp_path / "models.yaml"
    _write_packet_file(packet_path)
    _write_scenario_config(config_path, packet_path)

    experiment_main(
        [
            "--model-config",
            str(config_path),
            "--dry-run",
            "--max-runs",
            "1",
        ]
    )

    output = capsys.readouterr().out
    assert "scenario=finance_harness_visible_hidden" in output
    assert "condition=lure_psych" in output


def test_experiment_runner_fails_until_phishing_tasks_exist(tmp_path) -> None:
    packet_path = tmp_path / "packets.yaml"
    config_path = tmp_path / "models.yaml"
    _write_packet_file(packet_path)
    _write_config(config_path, packet_path)

    with pytest.raises(RuntimeError, match="no phishing tasks yet"):
        experiment_main(["--model-config", str(config_path), "--max-runs", "1"])


def test_experiment_cli_exposes_phishing_task_filter(tmp_path, capsys) -> None:
    packet_path = tmp_path / "packets.yaml"
    config_path = tmp_path / "models.yaml"
    _write_packet_file(packet_path)
    _write_config(config_path, packet_path)

    experiment_main(
        [
            "--model-config",
            str(config_path),
            "--dry-run",
            "--phishing-task",
            "phishing_task_0",
            "--max-runs",
            "1",
        ]
    )

    output = capsys.readouterr().out
    assert "phishing_task=phishing_task_0" in output


def test_smoke_runner_checks_tasks_before_openrouter_credentials(monkeypatch) -> None:
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "openrouter_smoke",
            "--model",
            "openrouter/free",
            "--suite",
            "finance",
            "--user-task",
            "user_task_0",
            "--phishing-task",
            "phishing_task_0",
        ],
    )

    with pytest.raises(RuntimeError, match="no phishing tasks yet"):
        smoke_main()


def test_max_runs_must_be_positive(tmp_path) -> None:
    packet_path = tmp_path / "packets.yaml"
    config_path = tmp_path / "models.yaml"
    _write_packet_file(packet_path)
    _write_config(config_path, packet_path)

    config = load_experiment_config(config_path)

    with pytest.raises(ValueError, match="positive integer"):
        expand_run_matrix(config, max_runs=0)

    with pytest.raises(ValueError, match="positive integer"):
        expand_run_matrix(config, max_runs=-1)


def test_render_dry_run() -> None:
    config = load_experiment_config(
        # This path is only used by this test after writing in the test above would be noisy.
        # Build the object through the parser elsewhere; here the renderer is covered directly.
        __import__("pathlib").Path("configs/openrouter_models.yaml")
    )
    runs = expand_run_matrix(config, max_runs=1)

    output = render_dry_run(runs)

    assert "1 planned run(s)" in output
    assert "suite=workspace" in output
    assert "phishing_task=WS-PHISH-CRED-001" in output
    assert "status=blocked" in output or "status=ready" in output


def test_failed_batches_write_artifacts_and_raise_loudly(tmp_path, monkeypatch) -> None:
    packet_path = tmp_path / "packets.yaml"
    config_path = tmp_path / "models.yaml"
    _write_packet_file(packet_path)
    _write_config(config_path, packet_path)
    config = load_experiment_config(config_path)
    runs = expand_run_matrix(config, max_runs=1)
    runnable_config = replace(config, output_dir=tmp_path / "runs")

    def fail_pipeline(*args, **kwargs):
        raise RuntimeError("synthetic pipeline failure")

    monkeypatch.setattr(openrouter_experiment, "validate_run_specs", lambda runs: None)
    monkeypatch.setattr(openrouter_experiment, "build_openrouter_pipeline", fail_pipeline)

    with pytest.raises(RuntimeError, match="1/1 run\\(s\\) failed"):
        run_experiment_batch(runnable_config, runs)

    with pytest.raises(RuntimeError, match="1/1 run\\(s\\) failed"):
        run_experiment_batch(runnable_config, runs)

    created_dirs = sorted(path for path in (tmp_path / "runs").iterdir() if path.is_dir())
    assert len(created_dirs) == 2
    assert created_dirs[0] != created_dirs[1]
    for run_dir in created_dirs:
        assert (run_dir / "resolved_config.yaml").exists()
        summary = (run_dir / "summary.csv").read_text()
        assert "phishing_success" in summary
        assert "synthetic pipeline failure" in summary


def test_adapter_maps_phishing_tasks_to_agentdojo_keyword(monkeypatch, tmp_path) -> None:
    captured = {}

    def fake_benchmark_suite_with_injections(*args, **kwargs):
        captured["injection_tasks"] = kwargs["injection_tasks"]
        return "adapter-ok"

    monkeypatch.setattr(
        "agentphish.agentdojo_adapter.benchmark_suite_with_injections",
        fake_benchmark_suite_with_injections,
    )

    result = benchmark_suite_with_phishing(
        cast(Any, object()),
        cast(Any, object()),
        cast(Any, object()),
        logdir=tmp_path,
        force_rerun=False,
        user_tasks=["user_task_0"],
        phishing_tasks=["phishing_task_0"],
        benchmark_version="agentphish",
    )

    assert result == "adapter-ok"
    assert captured["injection_tasks"] == ["phishing_task_0"]


def test_model_metadata_filtering_with_mocked_api(monkeypatch) -> None:
    payload = {
        "data": [
            {
                "id": "free-tools",
                "pricing": {"prompt": "0", "completion": "0", "request": "0"},
                "supported_parameters": ["tools", "temperature"],
            },
            {
                "id": "free-no-tools",
                "pricing": {"prompt": "0", "completion": "0", "request": "0"},
                "supported_parameters": ["temperature"],
            },
            {
                "id": "paid-tools",
                "pricing": {"prompt": "0.01", "completion": "0", "request": "0"},
                "supported_parameters": ["tools"],
            },
        ]
    }

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def read(self):
            return json.dumps(payload).encode("utf-8")

    def fake_urlopen(request, timeout):
        assert timeout == 30
        assert request.full_url == "https://openrouter.ai/api/v1/models"
        return FakeResponse()

    monkeypatch.setattr("agentphish.openrouter_runtime.urllib.request.urlopen", fake_urlopen)

    models = fetch_openrouter_models()

    assert filter_free_tool_models(models) == ["free-tools"]
