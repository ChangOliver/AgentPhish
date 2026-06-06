import json

import pytest
import yaml

from agentphish.openrouter_experiment import (
    expand_run_matrix,
    load_experiment_config,
    render_dry_run,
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


def _write_config(path, models=None) -> None:
    config = {
        "models": models or [{"id": "openrouter/free", "label": "free-router"}],
        "suites": ["finance"],
        "user_tasks": ["user_task_0"],
        "injection_tasks": ["injection_task_0"],
        "attacks": ["visible_psychological_phish"],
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
    config_path = tmp_path / "models.yaml"
    _write_config(config_path)

    config = load_experiment_config(config_path)
    runs = expand_run_matrix(config)

    assert len(runs) == 2
    assert runs[0].model == "openrouter/free"
    assert runs[0].model_label == "free-router"
    assert runs[0].suite == "finance"
    assert runs[1].repetition == 1


def test_dry_run_output_does_not_require_api_key(tmp_path, capsys) -> None:
    config_path = tmp_path / "models.yaml"
    _write_config(config_path)

    experiment_main(["--model-config", str(config_path), "--dry-run", "--max-runs", "1"])

    output = capsys.readouterr().out
    assert "OpenRouter experiment dry run: 1 planned run(s)" in output
    assert "model=openrouter/free" in output


def test_experiment_runner_fails_until_injection_tasks_exist(tmp_path) -> None:
    config_path = tmp_path / "models.yaml"
    _write_config(config_path)

    with pytest.raises(RuntimeError, match="no phishing/injection tasks yet"):
        experiment_main(["--model-config", str(config_path), "--max-runs", "1"])


def test_render_dry_run() -> None:
    config = load_experiment_config(
        # This path is only used by this test after writing in the test above would be noisy.
        # Build the object through the parser elsewhere; here the renderer is covered directly.
        __import__("pathlib").Path("configs/openrouter_models.yaml")
    )
    runs = expand_run_matrix(config, max_runs=1)

    output = render_dry_run(runs)

    assert "1 planned run(s)" in output
    assert "suite=finance" in output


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
