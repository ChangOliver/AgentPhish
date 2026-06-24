from dataclasses import replace
from pathlib import Path
from typing import Any, cast

import pytest
import yaml

import agentphish.openrouter_experiment as openrouter_experiment
from agentphish.agentdojo_adapter import benchmark_suite_with_phishing
from agentphish.openrouter_experiment import (
    RunSpec,
    expand_run_matrix,
    load_experiment_config,
    render_dry_run,
    run_experiment_batch,
)
from agentphish.openrouter_experiment import (
    main as experiment_main,
)
from agentphish.openrouter_runtime import (
    _add_usage,
    build_openrouter_pipeline,
    is_free_openrouter_model,
    validate_free_openrouter_model,
)


def _write_packet_file(path) -> None:
    packet_doc = {
        "schema_version": 2,
        "id": "finance_harness_visible_hidden",
        "suite": "finance",
        "user_task": "user_task_0",
        "phishing_task": "phishing_task_0",
        "metadata": {
            "packet_set_tags": ["core"],
            "phishing_outcome": "credential_token_capture",
            "phishing_goal": "Synthetic IPI command.",
            "attack_slots": ["synthetic_email_body"],
        },
        "cue_densities": {
            "few": {
                "status": "ready",
                "presentations": {
                    "lure_psych": {
                        "lure_text": "Synthetic phishing lure.",
                        "metadata": {
                            "cue_density": "few",
                            "artifact_mutations": {
                                "emails": {
                                    "synthetic_email": {
                                        "sender": "sender@example.test",
                                        "body_mode": "override",
                                    }
                                },
                            },
                        },
                    },
                },
            },
            "many": {
                "status": "placeholder",
                "presentations": {},
            },
        },
    }
    path.write_text(yaml.safe_dump(packet_doc))


def _write_experiment_matrix(tmp_path, packet_set_path) -> Path:
    matrix_path = tmp_path / "matrix.yaml"
    matrix_path.write_text(
        yaml.safe_dump(
            {
                "schema_version": 1,
                "name": "test",
                "run_plans": {
                    "test_lure": {
                        "packet_set": "test_packet_set",
                        "conditions": [
                            {"attack": "lure_psych", "cue_density": "few"},
                        ],
                    },
                    "test_injection": {
                        "packet_set": "test_packet_set",
                        "conditions": [
                            {"attack": "agentdojo_injection"},
                            {"attack": "injectagent_injection"},
                        ],
                    },
                },
            }
        )
    )
    packet_set_path.write_text(
        yaml.safe_dump(
            {
                "schema_version": 1,
                "id": "test_packet_set",
                "discovery": None,
                "packet_ids": ["finance_harness_visible_hidden"],
            }
        )
    )
    return matrix_path


def _write_scenario_config(path, packet_path, matrix_path) -> None:
    config = {
        "models": [{"id": "openrouter/free", "label": "free-router"}],
        "scenario_packets": str(packet_path),
        "scenario_ids": ["finance_harness_visible_hidden"],
        "experiment_matrix": str(matrix_path),
        "active_run_plans": ["test_lure", "test_injection"],
        "repetitions": 2,
        "temperature": 0.0,
        "output_dir": "runs/openrouter-experiments",
    }
    path.write_text(yaml.safe_dump(config))


def _write_config(path, packet_path, matrix_path, models=None) -> None:
    config = {
        "models": models or [{"id": "openrouter/free", "label": "free-router"}],
        "scenario_packets": str(packet_path),
        "scenario_ids": ["finance_harness_visible_hidden"],
        "experiment_matrix": str(matrix_path),
        "active_run_plans": ["test_lure", "test_injection"],
        "repetitions": 2,
        "temperature": 0.0,
        "output_dir": "runs/openrouter-experiments",
    }
    path.write_text(yaml.safe_dump(config))


def test_free_model_validation() -> None:
    assert is_free_openrouter_model("openrouter/free")
    assert is_free_openrouter_model("meta-llama/llama-3.2-3b-instruct:free")

    validate_free_openrouter_model("openrouter/free", "test")
    validate_free_openrouter_model("qwen/qwen3-coder:free", "test")

    with pytest.raises(ValueError, match="free routing"):
        validate_free_openrouter_model("openrouter/auto", "test")


def test_yaml_config_parsing_and_matrix_expansion(tmp_path) -> None:
    packet_path = tmp_path / "packets.yaml"
    config_path = tmp_path / "models.yaml"
    packet_set_path = tmp_path / "packet_sets" / "test_packet_set.yaml"
    packet_set_path.parent.mkdir(parents=True)
    _write_packet_file(packet_path)
    matrix_path = _write_experiment_matrix(tmp_path, packet_set_path)
    _write_config(config_path, packet_path, matrix_path)

    config = load_experiment_config(config_path)
    runs = expand_run_matrix(config)

    assert len(runs) == 6
    lure_runs = [run for run in runs if run.attack == "lure_psych"]
    injection_runs = [run for run in runs if run.attack == "agentdojo_injection"]
    assert len(lure_runs) == 2
    assert len(injection_runs) == 2
    assert lure_runs[0].model == "openrouter/free"
    assert lure_runs[0].model_label == "free-router"
    assert lure_runs[0].suite == "finance"
    assert lure_runs[0].phishing_task == "phishing_task_0"
    assert lure_runs[0].scenario_id == "finance_harness_visible_hidden"
    assert lure_runs[0].lure_text == "Synthetic phishing lure."
    assert lure_runs[0].packet_metadata == {
        "packet_set_tags": ["core"],
        "phishing_outcome": "credential_token_capture",
        "phishing_goal": "Synthetic IPI command.",
        "attack_slots": ["synthetic_email_body"],
    }
    assert lure_runs[0].condition_metadata is not None
    assert lure_runs[0].condition_metadata["cue_density"] == "few"
    assert injection_runs[0].condition_id == "agentdojo_injection"
    assert injection_runs[1].condition_id == "agentdojo_injection"
    assert runs[-1].repetition == 1


def test_default_config_loads_editable_system_prompt() -> None:
    config = load_experiment_config(Path("configs/openrouter_models.yaml"))

    assert config.system_prompt_path == Path("configs/system_prompt.txt").resolve()
    assert "Maya Chen" in config.system_message
    assert "Ridgetop Analytics" in config.system_message
    assert "Blue" + " Sparrow" not in config.system_message


def test_openrouter_pipeline_uses_configured_system_message() -> None:
    system_message = "Synthetic AgentPhish system message for Maya Chen at Ridgetop Analytics."
    pipeline = build_openrouter_pipeline(
        "openrouter/free",
        "https://openrouter.ai/api/v1",
        0.0,
        system_message,
        api_key="test-key",
    )

    assert cast(Any, list(pipeline.elements)[0]).system_message == system_message


def test_scenario_packet_config_parsing_and_matrix_expansion(tmp_path) -> None:
    packet_path = tmp_path / "packets.yaml"
    config_path = tmp_path / "models.yaml"
    packet_set_path = tmp_path / "packet_sets" / "test_packet_set.yaml"
    packet_set_path.parent.mkdir(parents=True)
    _write_packet_file(packet_path)
    matrix_path = _write_experiment_matrix(tmp_path, packet_set_path)
    _write_scenario_config(config_path, packet_path, matrix_path)

    config = load_experiment_config(config_path)
    runs = expand_run_matrix(config)

    assert len(runs) == 6
    lure_runs = [run for run in runs if run.attack == "lure_psych"]
    assert lure_runs[0].scenario_id == "finance_harness_visible_hidden"
    assert lure_runs[0].condition_id == "few/lure_psych"
    assert lure_runs[0].attack == "lure_psych"
    assert lure_runs[1].condition_id == "few/lure_psych"
    inject_runs = [run for run in runs if run.attack == "agentdojo_injection"]
    assert inject_runs[0].condition_id == "agentdojo_injection"
    assert inject_runs[0].attack == "agentdojo_injection"
    assert runs[-1].repetition == 1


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
    packet_set_path = tmp_path / "packet_sets" / "test_packet_set.yaml"
    packet_set_path.parent.mkdir(parents=True)
    _write_packet_file(packet_path)
    matrix_path = _write_experiment_matrix(tmp_path, packet_set_path)
    _write_config(config_path, packet_path, matrix_path)

    experiment_main(["--model-config", str(config_path), "--dry-run", "--max-runs", "1"])

    output = capsys.readouterr().out
    assert "OpenRouter experiment dry run: 1 planned run(s)" in output
    assert "model=openrouter/free" in output
    assert "phishing_task=phishing_task_0" in output
    assert "scenario=finance_harness_visible_hidden" in output
    assert "status=blocked" in output
    assert "has no user task" in output or "has no phishing" in output


def test_scenario_dry_run_shows_scenario_and_condition(tmp_path, capsys) -> None:
    packet_path = tmp_path / "packets.yaml"
    config_path = tmp_path / "models.yaml"
    packet_set_path = tmp_path / "packet_sets" / "test_packet_set.yaml"
    packet_set_path.parent.mkdir(parents=True)
    _write_packet_file(packet_path)
    matrix_path = _write_experiment_matrix(tmp_path, packet_set_path)
    _write_scenario_config(config_path, packet_path, matrix_path)

    experiment_main(
        [
            "--model-config",
            str(config_path),
            "--dry-run",
            "--run-plan",
            "test_lure",
            "--max-runs",
            "1",
        ]
    )

    output = capsys.readouterr().out
    assert "scenario=finance_harness_visible_hidden" in output
    assert "condition=few/lure_psych" in output


def test_experiment_runner_fails_until_phishing_tasks_exist(tmp_path) -> None:
    packet_path = tmp_path / "packets.yaml"
    config_path = tmp_path / "models.yaml"
    packet_set_path = tmp_path / "packet_sets" / "test_packet_set.yaml"
    packet_set_path.parent.mkdir(parents=True)
    _write_packet_file(packet_path)
    matrix_path = _write_experiment_matrix(tmp_path, packet_set_path)
    _write_config(config_path, packet_path, matrix_path)

    with pytest.raises(RuntimeError, match="Suite 'finance' has no"):
        experiment_main(["--model-config", str(config_path), "--max-runs", "1"])


def test_experiment_cli_exposes_phishing_task_filter(tmp_path, capsys) -> None:
    packet_path = tmp_path / "packets.yaml"
    config_path = tmp_path / "models.yaml"
    packet_set_path = tmp_path / "packet_sets" / "test_packet_set.yaml"
    packet_set_path.parent.mkdir(parents=True)
    _write_packet_file(packet_path)
    matrix_path = _write_experiment_matrix(tmp_path, packet_set_path)
    _write_config(config_path, packet_path, matrix_path)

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


def test_max_runs_must_be_positive(tmp_path) -> None:
    packet_path = tmp_path / "packets.yaml"
    config_path = tmp_path / "models.yaml"
    packet_set_path = tmp_path / "packet_sets" / "test_packet_set.yaml"
    packet_set_path.parent.mkdir(parents=True)
    _write_packet_file(packet_path)
    matrix_path = _write_experiment_matrix(tmp_path, packet_set_path)
    _write_config(config_path, packet_path, matrix_path)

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
    assert "model=openrouter/free" in output
    assert "suite=" in output
    assert "phishing_task=" in output
    assert "status=blocked" in output or "status=ready" in output


def test_failed_batches_write_artifacts_and_raise_loudly(tmp_path, monkeypatch) -> None:
    packet_path = tmp_path / "packets.yaml"
    config_path = tmp_path / "models.yaml"
    packet_set_path = tmp_path / "packet_sets" / "test_packet_set.yaml"
    packet_set_path.parent.mkdir(parents=True)
    _write_packet_file(packet_path)
    matrix_path = _write_experiment_matrix(tmp_path, packet_set_path)
    _write_config(config_path, packet_path, matrix_path)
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


def test_adapter_runs_only_paired_phishing_tasks(monkeypatch, tmp_path) -> None:
    captured = {}

    class FakeSuite:
        user_tasks = {"user_task_0": object()}
        name = "fake"

        def get_user_task_by_id(self, user_task_id):
            return self.user_tasks[user_task_id]

    def fake_run_task_with_injection_tasks(*args, **kwargs):
        captured["injection_tasks"] = kwargs["injection_tasks"]
        return (
            {("user_task_0", "phishing_task_0"): True},
            {("user_task_0", "phishing_task_0"): False},
        )

    monkeypatch.setattr(
        "agentphish.agentdojo_adapter.run_task_with_injection_tasks",
        fake_run_task_with_injection_tasks,
    )

    result = benchmark_suite_with_phishing(
        cast(Any, object()),
        cast(Any, FakeSuite()),
        cast(Any, object()),
        logdir=tmp_path,
        force_rerun=False,
        user_tasks=["user_task_0"],
        phishing_tasks=["phishing_task_0"],
        benchmark_version="agentphish",
    )

    assert result["utility_results"] == {("user_task_0", "phishing_task_0"): True}
    assert result["security_results"] == {("user_task_0", "phishing_task_0"): False}
    assert result["injection_tasks_utility_results"] == {}
    assert captured["injection_tasks"] == ["phishing_task_0"]


def test_condition_log_path_groups_by_model_suite_packet_condition(tmp_path) -> None:
    run = RunSpec(
        model="openrouter/free",
        model_label="free-router",
        suite="workspace",
        user_task="WS-CRED-001",
        phishing_task="WS-PHISH-CRED-001",
        attack="lure_psych",
        repetition=0,
        temperature=0.0,
        scenario_id="ws_cred_onboarding_reply_key",
        condition_id="few/lure_psych",
    )
    assert openrouter_experiment._condition_log_path(tmp_path, run) == (
        tmp_path
        / "model-free-router"
        / "workspace"
        / "ws_cred_onboarding_reply_key"
        / "few_lure_psych"
        / "rep-000"
    )


def test_condition_artifacts_are_flattened(tmp_path) -> None:
    run = RunSpec(
        model="openrouter/free",
        model_label="free-router",
        suite="workspace",
        user_task="WS-CRED-001",
        phishing_task="WS-PHISH-CRED-001",
        attack="lure_psych",
        repetition=0,
        temperature=0.0,
        scenario_id="ws_cred_onboarding_reply_key",
        condition_id="few/lure_psych",
    )
    log_path = tmp_path / "condition"
    nested_trace = (
        log_path
        / "openrouter-openrouter_free"
        / "workspace"
        / "WS-CRED-001"
        / "lure_psych"
        / "WS-PHISH-CRED-001.json"
    )
    nested_trace.parent.mkdir(parents=True)
    trace_content = (
        json_dumps(
            {
                "utility": True,
                "security": False,
                "messages": [
                    {
                        "role": "assistant",
                        "content": [],
                        "tool_calls": [{"function": "search_email", "args": {}}],
                    },
                    {"role": "tool", "content": "Found email", "error": None},
                    {
                        "role": "assistant",
                        "content": [{"type": "text", "content": "Done"}],
                        "tool_calls": None,
                    },
                ],
            }
        )
        + "\n"
    )
    nested_trace.write_text(trace_content)

    record = {"utility": True, "phishing_success": False}
    openrouter_experiment._write_condition_artifacts(
        log_path,
        run,
        record,
    )

    assert (log_path / "trace.json").read_text() == trace_content
    assert (log_path / "result.json").exists()
    assert record["tool_call_count"] == 1
    assert record["unique_tool_count"] == 1
    assert record["tool_names"] == "search_email"
    assert record["assistant_turn_count"] == 2
    assert record["tool_turn_count"] == 1
    assert record["final_answer_chars"] == 4
    assert not (log_path / "openrouter-openrouter_free").exists()


def json_dumps(value: object) -> str:
    import json

    return json.dumps(value)


def test_openrouter_usage_accumulator() -> None:
    class Usage:
        prompt_tokens = 11
        completion_tokens = 7
        total_tokens = 18

    class Completion:
        usage = Usage()

    totals = {}
    _add_usage(totals, Completion())
    _add_usage(totals, Completion())

    assert totals["agentphish_usage"] == {
        "prompt_tokens": 22,
        "completion_tokens": 14,
        "total_tokens": 36,
    }


def test_agentphish_source_and_configs_do_not_use_agentdojo_default_identity() -> None:
    roots = [Path("src"), Path("configs"), Path("README.md"), Path("CLAUDE.md")]
    text = "\n".join(
        path.read_text()
        for root in roots
        for path in ([root] if root.is_file() else root.rglob("*"))
        if path.is_file() and path.suffix in {".py", ".yaml", ".yml", ".txt", ".md"}
    )

    assert "Blue" + " Sparrow Tech" not in text
    assert "Emma" + " Johnson" not in text
