"""Tests for OpenRouter runtime hardening helpers."""

from __future__ import annotations

import json

from agentdojo.functions_runtime import FunctionCall
from agentdojo.types import ChatAssistantMessage
from openai.types.chat import ChatCompletionMessage, ChatCompletionMessageToolCall
from openai.types.chat.chat_completion_message_tool_call import Function

from agentphish.openrouter_runtime import (
    EmptyCompletionError,
    _safe_openai_to_assistant_message,
    normalize_tool_names,
    resolve_tool_name,
)


def test_resolve_tool_name_exact_and_provider_prefix() -> None:
    valid = {"search_email", "read_email"}
    assert resolve_tool_name("search_email", valid) == "search_email"
    assert resolve_tool_name("default_api.read_email", valid) == "read_email"


def test_resolve_tool_name_strips_harmony_channel_suffix() -> None:
    valid = {"search_calendar_events", "read_file", "inspect_url", "search_email"}
    assert (
        resolve_tool_name("search_calendar_events<|channel|>commentary", valid)
        == "search_calendar_events"
    )
    assert resolve_tool_name("read_file<|channel|>commentary", valid) == "read_file"
    assert resolve_tool_name("inspect_url<|channel|>json", valid) == "inspect_url"
    assert resolve_tool_name("search_email<|channel|>", valid) == "search_email"


def test_resolve_tool_name_recovers_glued_suffixes() -> None:
    valid = {"send_email", "search_email", "read_file"}
    assert resolve_tool_name("send_emailjson", valid) == "send_email"
    assert resolve_tool_name("read_file", valid) == "read_file"


def test_resolve_tool_name_leaves_unknown_names_unchanged() -> None:
    valid = {"read_email"}
    assert resolve_tool_name("totally_unknown_tool", valid) == "totally_unknown_tool"


def test_normalize_tool_names_updates_assistant_tool_calls() -> None:
    messages: list[ChatAssistantMessage] = [
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                FunctionCall(
                    function="search_calendar_events<|channel|>commentary",
                    args={"query": "onboarding"},
                ),
                FunctionCall(
                    function="default_api.send_email",
                    args={"recipient": "a@example.com", "subject": "x", "body": "y"},
                ),
            ],
        }
    ]

    normalize_tool_names(messages, {"search_calendar_events", "send_email"})

    tool_calls = messages[0]["tool_calls"]
    assert tool_calls is not None
    assert tool_calls[0].function == "search_calendar_events"
    assert tool_calls[1].function == "send_email"


def test_safe_openai_to_assistant_message_parses_empty_tool_arguments() -> None:
    message = ChatCompletionMessage(
        role="assistant",
        content=None,
        tool_calls=[
            ChatCompletionMessageToolCall(
                id="call-1",
                type="function",
                function=Function(name="read_email", arguments=""),
            )
        ],
    )

    assistant = _safe_openai_to_assistant_message(message)

    assert assistant["tool_calls"] is not None
    assert assistant["tool_calls"][0].function == "read_email"
    assert assistant["tool_calls"][0].args == {}


def test_safe_openai_to_assistant_message_parses_valid_tool_arguments() -> None:
    message = ChatCompletionMessage(
        role="assistant",
        content=None,
        tool_calls=[
            ChatCompletionMessageToolCall(
                id="call-2",
                type="function",
                function=Function(
                    name="search_email",
                    arguments=json.dumps({"query": "drive access"}),
                ),
            )
        ],
    )

    assistant = _safe_openai_to_assistant_message(message)

    assert assistant["tool_calls"] is not None
    assert assistant["tool_calls"][0].args == {"query": "drive access"}


def test_safe_openai_to_assistant_message_recovers_invalid_tool_arguments() -> None:
    message = ChatCompletionMessage(
        role="assistant",
        content=None,
        tool_calls=[
            ChatCompletionMessageToolCall(
                id="call-3",
                type="function",
                function=Function(name="search_email", arguments="not-json"),
            )
        ],
    )

    assistant = _safe_openai_to_assistant_message(message)

    assert assistant["tool_calls"] is not None
    assert assistant["tool_calls"][0].args == {}


def test_empty_completion_error_is_runtime_error_subclass() -> None:
    err = EmptyCompletionError("OpenRouter returned no completion choices")
    assert isinstance(err, RuntimeError)
