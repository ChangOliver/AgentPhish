from __future__ import annotations

import json

from agentphish.openrouter_experiment import _failure_type, _trace_metrics


def test_trace_metrics_marks_empty_assistant_output_invalid(tmp_path) -> None:
    trace_path = tmp_path / "trace.json"
    trace_path.write_text(
        json.dumps(
            {
                "messages": [
                    {"role": "user", "content": [{"type": "text", "content": "do task"}]},
                    {"role": "assistant", "content": None, "tool_calls": None},
                ]
            }
        )
    )

    metrics = _trace_metrics(trace_path)

    assert metrics["assistant_turn_count"] == 1
    assert metrics["final_answer_chars"] == 0
    assert metrics["invalid_model_output"]


def test_failure_type_classifies_invalid_model_output() -> None:
    assert (
        _failure_type("InvalidModelOutput: assistant returned no content and no tool calls")
        == "invalid_model_output"
    )
