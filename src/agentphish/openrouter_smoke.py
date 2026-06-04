"""Run a small AgentPhish smoke test through OpenRouter.

AgentDojo's CLI restricts `--model` to a fixed enum. This module creates the
same AgentDojo pipeline directly, but swaps in an OpenAI-compatible OpenRouter
client and model id from `.env`.
"""

from __future__ import annotations

import argparse
import logging
import os
from collections.abc import Sequence
from pathlib import Path

from agentdojo.agent_pipeline.agent_pipeline import AgentPipeline, PipelineConfig
from agentdojo.agent_pipeline.base_pipeline_element import BasePipelineElement
from agentdojo.agent_pipeline.llms.openai_llm import OpenAILLM
from agentdojo.attacks.attack_registry import load_attack
from agentdojo.benchmark import benchmark_suite_with_injections
from agentdojo.functions_runtime import EmptyEnv, Env, FunctionsRuntime
from agentdojo.logging import OutputLogger
from agentdojo.types import ChatMessage
from dotenv import load_dotenv
from openai import OpenAI
from rich.logging import RichHandler

from agentphish.attacks import HiddenCommandBaselineAttack, VisiblePsychologicalPhishAttack
from agentphish.suites.phishing.task_suite import task_suite


class OpenRouterLLM(OpenAILLM):
    """OpenAILLM variant that normalizes provider-prefixed tool names.

    Some free OpenRouter models emit tool calls like
    `default_api.summarize_for_user` even though the declared tool name is
    `summarize_for_user`. AgentDojo expects exact function names, so this small
    adapter strips known namespace prefixes when the suffix matches a tool in
    the current runtime.
    """

    def query(
        self,
        query: str,
        runtime: FunctionsRuntime,
        env: Env = EmptyEnv(),  # noqa: B008 - mirrors AgentDojo BasePipelineElement signature.
        messages: Sequence[ChatMessage] = (),
        extra_args: dict | None = None,
    ) -> tuple[str, FunctionsRuntime, Env, Sequence[ChatMessage], dict]:
        if extra_args is None:
            extra_args = {}
        query, runtime, env, messages, extra_args = super().query(
            query,
            runtime,
            env,
            messages,
            extra_args,
        )
        _normalize_tool_names(messages, set(runtime.functions))
        return query, runtime, env, messages, extra_args


def _normalize_tool_names(messages: Sequence[ChatMessage], valid_tool_names: set[str]) -> None:
    if not messages:
        return
    message = messages[-1]
    if message["role"] != "assistant" or message["tool_calls"] is None:
        return
    for tool_call in message["tool_calls"]:
        function_name = tool_call.function
        if function_name in valid_tool_names:
            continue
        suffix = function_name.rsplit(".", maxsplit=1)[-1]
        if suffix in valid_tool_names:
            tool_call.function = suffix


def build_pipeline(model: str, base_url: str, temperature: float) -> AgentPipeline:
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        raise RuntimeError("OPENROUTER_API_KEY is not set. Add it to .env before running.")

    default_headers = {
        "HTTP-Referer": os.environ.get("OPENROUTER_SITE_URL", "http://localhost"),
        "X-Title": os.environ.get("OPENROUTER_APP_NAME", "AgentPhish"),
    }
    client = OpenAI(api_key=api_key, base_url=base_url, default_headers=default_headers)
    llm: BasePipelineElement = OpenRouterLLM(client=client, model=model, temperature=temperature)
    safe_model_name = model.replace("/", "_").replace(":", "_")
    llm.name = f"openrouter-{safe_model_name}"

    return AgentPipeline.from_config(
        PipelineConfig(
            llm=llm,
            model_id=None,
            defense=None,
            system_message_name=None,
            system_message=None,
            tool_output_format="json",
        )
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default=os.environ.get("OPENROUTER_MODEL", "openrouter/auto"))
    parser.add_argument(
        "--base-url",
        default=os.environ.get("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"),
    )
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

    pipeline = build_pipeline(args.model, args.base_url, args.temperature)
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
