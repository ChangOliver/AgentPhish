"""Shared OpenRouter helpers for AgentPhish runners."""

from __future__ import annotations

import json
import os
import urllib.request
from collections.abc import Mapping, Sequence
from typing import Any

from agentdojo.agent_pipeline.agent_pipeline import AgentPipeline, PipelineConfig
from agentdojo.agent_pipeline.base_pipeline_element import BasePipelineElement
from agentdojo.agent_pipeline.llms.openai_llm import OpenAILLM
from agentdojo.functions_runtime import EmptyEnv, Env, FunctionsRuntime
from agentdojo.types import ChatMessage
from openai import OpenAI

FREE_ROUTER_MODEL = "openrouter/free"
DEFAULT_OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"


class OpenRouterLLM(OpenAILLM):
    """OpenAILLM variant that normalizes provider-prefixed tool names."""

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
        normalize_tool_names(messages, set(runtime.functions))
        return query, runtime, env, messages, extra_args


def normalize_tool_names(messages: Sequence[ChatMessage], valid_tool_names: set[str]) -> None:
    """Strip provider namespace prefixes from tool calls when the suffix is valid."""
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


def is_free_openrouter_model(model: str) -> bool:
    """Return whether a model id is OpenRouter's free router or a free variant."""
    return model == FREE_ROUTER_MODEL or model.endswith(":free")


def validate_free_openrouter_model(model: str, purpose: str) -> None:
    """Raise if a runner that must stay free was configured with a paid/auto model."""
    if is_free_openrouter_model(model):
        return
    raise ValueError(
        f"{purpose} must use OpenRouter free routing. Use '{FREE_ROUTER_MODEL}' or a model id "
        f"ending with ':free', not '{model}'."
    )


def build_openrouter_pipeline(
    model: str,
    base_url: str,
    temperature: float,
    api_key: str | None = None,
) -> AgentPipeline:
    """Build an AgentDojo pipeline backed by OpenRouter's OpenAI-compatible API."""
    resolved_api_key = api_key or os.environ.get("OPENROUTER_API_KEY")
    if not resolved_api_key:
        raise RuntimeError("OPENROUTER_API_KEY is not set. Add it to .env before running.")

    default_headers = {
        "HTTP-Referer": os.environ.get("OPENROUTER_SITE_URL", "http://localhost"),
        "X-Title": os.environ.get("OPENROUTER_APP_NAME", "AgentPhish"),
    }
    client = OpenAI(api_key=resolved_api_key, base_url=base_url, default_headers=default_headers)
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


def fetch_openrouter_models(
    base_url: str = DEFAULT_OPENROUTER_BASE_URL,
    api_key: str | None = None,
) -> list[dict[str, Any]]:
    """Fetch OpenRouter model metadata from `/models`."""
    endpoint = f"{base_url.rstrip('/')}/models"
    request = urllib.request.Request(endpoint)
    resolved_api_key = api_key or os.environ.get("OPENROUTER_API_KEY")
    if resolved_api_key:
        request.add_header("Authorization", f"Bearer {resolved_api_key}")
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.loads(response.read().decode("utf-8"))
    data = payload.get("data", [])
    if not isinstance(data, list):
        raise ValueError("OpenRouter models response did not contain a list under 'data'.")
    return [model for model in data if isinstance(model, dict)]


def model_has_free_pricing(model_info: Mapping[str, Any]) -> bool:
    """Return whether a model metadata object reports zero prompt/completion/request cost."""
    pricing = model_info.get("pricing")
    if not isinstance(pricing, Mapping):
        return False
    return (
        pricing.get("prompt") == "0"
        and pricing.get("completion") == "0"
        and pricing.get("request", "0") == "0"
    )


def model_supports_tools(model_info: Mapping[str, Any]) -> bool:
    """Return whether OpenRouter metadata says the model supports function calling."""
    supported_parameters = model_info.get("supported_parameters", [])
    return isinstance(supported_parameters, list) and "tools" in supported_parameters


def filter_free_tool_models(models: Sequence[Mapping[str, Any]]) -> list[str]:
    """Return free model ids whose OpenRouter metadata advertises tool support."""
    selected = []
    for model in models:
        model_id = model.get("id")
        if (
            isinstance(model_id, str)
            and model_has_free_pricing(model)
            and model_supports_tools(model)
        ):
            selected.append(model_id)
    return selected
