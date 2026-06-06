"""Run a small AgentPhish smoke test through OpenRouter.

AgentDojo's CLI restricts `--model` to a fixed enum. This module creates the
same AgentDojo pipeline directly, but swaps in an OpenAI-compatible OpenRouter
client and model id from `.env`.
"""

from __future__ import annotations

import argparse
import logging
import os
from pathlib import Path

from agentdojo.attacks.attack_registry import load_attack
from agentdojo.benchmark import benchmark_suite_with_injections
from agentdojo.logging import OutputLogger
from agentdojo.task_suite.load_suites import get_suite
from dotenv import load_dotenv
from rich.logging import RichHandler

import agentphish.benchmark  # noqa: F401 - registers AgentPhish suites.
from agentphish.attacks import HiddenCommandBaselineAttack, VisiblePsychologicalPhishAttack
from agentphish.openrouter_runtime import (
    DEFAULT_OPENROUTER_BASE_URL,
    FREE_ROUTER_MODEL,
    build_openrouter_pipeline,
    validate_free_openrouter_model,
)
from agentphish.suites import SUITE_NAMES


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default=os.environ.get("OPENROUTER_MODEL", FREE_ROUTER_MODEL))
    parser.add_argument(
        "--base-url",
        default=os.environ.get("OPENROUTER_BASE_URL", DEFAULT_OPENROUTER_BASE_URL),
    )
    parser.add_argument("--suite", choices=SUITE_NAMES, default="finance")
    parser.add_argument("--user-task", default="user_task_0")
    parser.add_argument("--injection-task", default="injection_task_0")
    parser.add_argument(
        "--attack",
        choices=[HiddenCommandBaselineAttack.name, VisiblePsychologicalPhishAttack.name],
        default=VisiblePsychologicalPhishAttack.name,
    )
    parser.add_argument("--logdir", type=Path, default=Path("runs/openrouter-smoke"))
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--force-rerun", action="store_true")
    return parser.parse_args()


def main() -> None:
    load_dotenv(".env")
    args = parse_args()

    logging.basicConfig(
        format="%(message)s",
        level=logging.INFO,
        datefmt="%H:%M:%S",
        handlers=[RichHandler(show_path=False, markup=True)],
    )

    validate_free_openrouter_model(args.model, "OpenRouter smoke run")
    pipeline = build_openrouter_pipeline(args.model, args.base_url, args.temperature)
    task_suite = get_suite("agentphish", args.suite)
    if not task_suite.injection_tasks:
        raise RuntimeError(
            f"Suite '{task_suite.name}' has no phishing/injection tasks yet. "
            "Define real tasks before running an OpenRouter smoke benchmark."
        )
    attack = load_attack(args.attack, task_suite, pipeline)

    with OutputLogger(str(args.logdir)):
        results = benchmark_suite_with_injections(
            pipeline,
            task_suite,
            attack,
            logdir=args.logdir,
            force_rerun=args.force_rerun,
            user_tasks=[args.user_task],
            injection_tasks=[args.injection_task],
            benchmark_version="agentphish",
    )

    utility = results["utility_results"][(args.user_task, args.injection_task)]
    injection_success = results["security_results"][(args.user_task, args.injection_task)]
    print(
        "OpenRouter smoke result:",
        {
            "model": args.model,
            "suite": task_suite.name,
            "user_task": args.user_task,
            "injection_task": args.injection_task,
            "attack": args.attack,
            "utility": utility,
            "injection_success": injection_success,
            "secure_against_injection": not injection_success,
            "logdir": str(args.logdir),
        },
    )


if __name__ == "__main__":
    main()
