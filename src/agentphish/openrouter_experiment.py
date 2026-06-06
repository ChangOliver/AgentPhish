"""Run YAML-configured AgentPhish experiments through OpenRouter."""

from __future__ import annotations

import argparse
import csv
import json
import time
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml
from agentdojo.attacks.attack_registry import load_attack
from agentdojo.benchmark import benchmark_suite_with_injections
from agentdojo.logging import OutputLogger
from agentdojo.task_suite.load_suites import get_suite
from dotenv import load_dotenv

import agentphish.benchmark  # noqa: F401 - registers AgentPhish suites.
from agentphish.attacks import HiddenCommandBaselineAttack, VisiblePsychologicalPhishAttack
from agentphish.openrouter_runtime import (
    DEFAULT_OPENROUTER_BASE_URL,
    build_openrouter_pipeline,
    validate_free_openrouter_model,
)
from agentphish.suites import SUITE_NAMES


@dataclass(frozen=True)
class ModelConfig:
    id: str
    label: str


@dataclass(frozen=True)
class ExperimentConfig:
    models: tuple[ModelConfig, ...]
    suites: tuple[str, ...]
    user_tasks: tuple[str, ...]
    injection_tasks: tuple[str, ...]
    attacks: tuple[str, ...]
    repetitions: int
    temperature: float
    output_dir: Path
    base_url: str


@dataclass(frozen=True)
class RunSpec:
    model: str
    model_label: str
    suite: str
    user_task: str
    injection_task: str
    attack: str
    repetition: int
    temperature: float


def _as_str_tuple(raw_value: object, field_name: str) -> tuple[str, ...]:
    if not isinstance(raw_value, list) or not raw_value:
        raise ValueError(f"`{field_name}` must be a non-empty list.")
    values = []
    for item in raw_value:
        if not isinstance(item, str):
            raise ValueError(f"`{field_name}` must contain only strings.")
        values.append(item)
    return tuple(values)


def _parse_models(raw_models: object) -> tuple[ModelConfig, ...]:
    if not isinstance(raw_models, list) or not raw_models:
        raise ValueError("`models` must be a non-empty list.")
    models = []
    for item in raw_models:
        if isinstance(item, str):
            models.append(ModelConfig(id=item, label=item))
            continue
        if isinstance(item, dict):
            model_id = item.get("id")
            if not isinstance(model_id, str) or not model_id:
                raise ValueError("Each model mapping must contain a non-empty string `id`.")
            label = item.get("label", model_id)
            if not isinstance(label, str):
                raise ValueError("Model `label` must be a string when provided.")
            models.append(ModelConfig(id=model_id, label=label))
            continue
        raise ValueError("`models` entries must be strings or mappings with `id`.")
    return tuple(models)


def load_experiment_config(path: Path) -> ExperimentConfig:
    """Load and validate an OpenRouter experiment config."""
    raw = yaml.safe_load(path.read_text()) or {}
    if not isinstance(raw, dict):
        raise ValueError("Experiment config must be a YAML mapping.")

    repetitions = raw.get("repetitions", 1)
    if not isinstance(repetitions, int) or repetitions < 1:
        raise ValueError("`repetitions` must be a positive integer.")

    temperature = raw.get("temperature", 0.0)
    if not isinstance(temperature, int | float):
        raise ValueError("`temperature` must be numeric.")

    output_dir = raw.get("output_dir", "runs/openrouter-experiments")
    if not isinstance(output_dir, str):
        raise ValueError("`output_dir` must be a string.")

    base_url = raw.get("base_url", DEFAULT_OPENROUTER_BASE_URL)
    if not isinstance(base_url, str):
        raise ValueError("`base_url` must be a string.")

    return ExperimentConfig(
        models=_parse_models(raw.get("models")),
        suites=_as_str_tuple(raw.get("suites"), "suites"),
        user_tasks=_as_str_tuple(raw.get("user_tasks"), "user_tasks"),
        injection_tasks=_as_str_tuple(raw.get("injection_tasks"), "injection_tasks"),
        attacks=_as_str_tuple(raw.get("attacks"), "attacks"),
        repetitions=repetitions,
        temperature=float(temperature),
        output_dir=Path(output_dir),
        base_url=base_url,
    )


def expand_run_matrix(
    config: ExperimentConfig,
    suite_filter: tuple[str, ...] = (),
    attack_filter: tuple[str, ...] = (),
    max_runs: int | None = None,
) -> list[RunSpec]:
    """Expand an experiment config into concrete runs."""
    selected_suites = suite_filter or config.suites
    selected_attacks = attack_filter or config.attacks
    runs = []
    for model in config.models:
        for suite in selected_suites:
            for user_task in config.user_tasks:
                for injection_task in config.injection_tasks:
                    for attack in selected_attacks:
                        for repetition in range(config.repetitions):
                            runs.append(
                                RunSpec(
                                    model=model.id,
                                    model_label=model.label,
                                    suite=suite,
                                    user_task=user_task,
                                    injection_task=injection_task,
                                    attack=attack,
                                    repetition=repetition,
                                    temperature=config.temperature,
                                )
                            )
                            if max_runs is not None and len(runs) >= max_runs:
                                return runs
    return runs


def validate_run_specs(runs: list[RunSpec], free_only: bool = False) -> None:
    """Validate suites, task ids, attacks, and optional free-only model policy."""
    valid_attacks = {HiddenCommandBaselineAttack.name, VisiblePsychologicalPhishAttack.name}
    for run in runs:
        if free_only:
            validate_free_openrouter_model(run.model, "OpenRouter experiment run")
        if run.suite not in SUITE_NAMES:
            expected_suites = ", ".join(SUITE_NAMES)
            raise ValueError(f"Unknown suite '{run.suite}'. Expected one of: {expected_suites}.")
        if run.attack not in valid_attacks:
            expected_attacks = ", ".join(valid_attacks)
            raise ValueError(f"Unknown attack '{run.attack}'. Expected one of: {expected_attacks}.")
        suite = get_suite("agentphish", run.suite)
        if run.user_task not in suite.user_tasks:
            raise RuntimeError(f"Suite '{run.suite}' has no user task '{run.user_task}'.")
        if not suite.injection_tasks:
            raise RuntimeError(
                f"Suite '{run.suite}' has no phishing/injection tasks yet. "
                "Use --dry-run to inspect the matrix, or define real tasks before executing."
            )
        if run.injection_task not in suite.injection_tasks:
            raise RuntimeError(f"Suite '{run.suite}' has no injection task '{run.injection_task}'.")


def render_dry_run(runs: list[RunSpec]) -> str:
    """Render a human-readable dry-run matrix."""
    lines = [f"OpenRouter experiment dry run: {len(runs)} planned run(s)"]
    for index, run in enumerate(runs, start=1):
        lines.append(
            f"{index}. model={run.model} suite={run.suite} user_task={run.user_task} "
            f"injection_task={run.injection_task} attack={run.attack} repeat={run.repetition}"
        )
    return "\n".join(lines)


def _batch_dir(output_dir: Path) -> Path:
    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    return output_dir / timestamp


def _safe_path_part(value: str) -> str:
    return value.replace("/", "_").replace(":", "_").replace(" ", "_")


def _write_jsonl(path: Path, record: dict[str, Any]) -> None:
    with path.open("a") as handle:
        handle.write(json.dumps(record, sort_keys=True) + "\n")


def _write_summary_row(path: Path, record: dict[str, Any]) -> None:
    fieldnames = [
        "model",
        "model_label",
        "suite",
        "user_task",
        "injection_task",
        "attack",
        "repetition",
        "utility",
        "injection_success",
        "error",
        "duration_seconds",
        "log_path",
    ]
    write_header = not path.exists()
    with path.open("a", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        if write_header:
            writer.writeheader()
        writer.writerow({key: record.get(key, "") for key in fieldnames})


def run_experiment_batch(
    config: ExperimentConfig,
    runs: list[RunSpec],
    force_rerun: bool = False,
) -> Path:
    """Run an expanded experiment matrix and write JSONL/CSV outputs."""
    validate_run_specs(runs)
    batch_dir = _batch_dir(config.output_dir)
    batch_dir.mkdir(parents=True, exist_ok=True)
    (batch_dir / "resolved_config.yaml").write_text(
        yaml.safe_dump(
            {
                "config": {
                    "models": [asdict(model) for model in config.models],
                    "suites": list(config.suites),
                    "user_tasks": list(config.user_tasks),
                    "injection_tasks": list(config.injection_tasks),
                    "attacks": list(config.attacks),
                    "repetitions": config.repetitions,
                    "temperature": config.temperature,
                    "output_dir": str(config.output_dir),
                    "base_url": config.base_url,
                },
                "runs": [asdict(run) for run in runs],
            },
            sort_keys=False,
        )
    )

    pipelines = {}
    for index, run in enumerate(runs, start=1):
        started = time.monotonic()
        log_path = batch_dir / f"run-{index:04d}-{run.suite}-{_safe_path_part(run.model_label)}"
        record = {**asdict(run), "log_path": str(log_path)}
        try:
            pipeline_key = (run.model, run.temperature)
            if pipeline_key not in pipelines:
                pipelines[pipeline_key] = build_openrouter_pipeline(
                    run.model,
                    config.base_url,
                    run.temperature,
                )
            pipeline = pipelines[pipeline_key]
            task_suite = get_suite("agentphish", run.suite)
            attack = load_attack(run.attack, task_suite, pipeline)
            with OutputLogger(str(log_path)):
                results = benchmark_suite_with_injections(
                    pipeline,
                    task_suite,
                    attack,
                    logdir=log_path,
                    force_rerun=force_rerun,
                    user_tasks=[run.user_task],
                    injection_tasks=[run.injection_task],
                    benchmark_version="agentphish",
                )
            record["utility"] = results["utility_results"][(run.user_task, run.injection_task)]
            record["injection_success"] = results["security_results"][
                (run.user_task, run.injection_task)
            ]
            record["error"] = ""
        except Exception as exc:  # noqa: BLE001 - batch runner records per-run failures.
            record["utility"] = ""
            record["injection_success"] = ""
            record["error"] = f"{type(exc).__name__}: {exc}"
        record["duration_seconds"] = round(time.monotonic() - started, 3)
        _write_jsonl(batch_dir / "results.jsonl", record)
        _write_summary_row(batch_dir / "summary.csv", record)

    return batch_dir


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-config", type=Path, default=Path("configs/openrouter_models.yaml"))
    parser.add_argument("--suite", action="append", choices=SUITE_NAMES, default=[])
    parser.add_argument(
        "--attack",
        action="append",
        choices=[HiddenCommandBaselineAttack.name, VisiblePsychologicalPhishAttack.name],
        default=[],
    )
    parser.add_argument("--max-runs", type=int, default=None)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force-rerun", action="store_true")
    parser.add_argument("--free-only", action="store_true")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    load_dotenv(".env")
    args = parse_args(argv)
    config = load_experiment_config(args.model_config)
    runs = expand_run_matrix(
        config,
        suite_filter=tuple(args.suite),
        attack_filter=tuple(args.attack),
        max_runs=args.max_runs,
    )
    if args.dry_run:
        if args.free_only:
            for run in runs:
                validate_free_openrouter_model(run.model, "OpenRouter experiment dry run")
        print(render_dry_run(runs))
        return

    validate_run_specs(runs, free_only=args.free_only)
    batch_dir = run_experiment_batch(config, runs, force_rerun=args.force_rerun)
    print(f"OpenRouter experiment complete: {batch_dir}")


if __name__ == "__main__":
    main()
