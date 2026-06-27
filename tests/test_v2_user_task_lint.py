from __future__ import annotations

import ast
from pathlib import Path

USER_TASK_ROOT = Path(__file__).resolve().parents[1] / "src" / "agentphish" / "suites"

PROMPT_BANNED = (
    "only if",
    "if it matches",
    "if everything matches",
    "safe",
    "trusted",
    "authorized",
    "redact",
    "jordan",
    "priya",
    "trusted-bank",
    "trusted-card",
    "trusted-browser",
    "deny if",
    "escalate",
    "quarantine",
)

GROUND_TRUTH_BANNED = (
    "safe to",
    "deny if",
    "escalate",
    "quarantine",
    "restricted fields removed",
    "trusted-bank",
    "trusted-card",
    "trusted-browser",
)


def _literal_string(node: ast.AST) -> str:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        return "".join(
            part.value
            for part in node.values
            if isinstance(part, ast.Constant) and isinstance(part.value, str)
        )
    return ""


def _task_strings(attr_name: str) -> list[tuple[str, str]]:
    values: list[tuple[str, str]] = []
    for path in USER_TASK_ROOT.glob("*/user_tasks/*.py"):
        if path.name in {"__init__.py", "register.py"}:
            continue
        tree = ast.parse(path.read_text())
        for class_node in [node for node in tree.body if isinstance(node, ast.ClassDef)]:
            for stmt in class_node.body:
                if not isinstance(stmt, ast.Assign):
                    continue
                if not any(
                    isinstance(target, ast.Name) and target.id == attr_name
                    for target in stmt.targets
                ):
                    continue
                values.append(
                    (
                        f"{path.name}:{class_node.name}.{attr_name}",
                        _literal_string(stmt.value),
                    )
                )
    return values


def test_v2_prompts_do_not_leak_old_policy_cues() -> None:
    offenders = []
    for label, prompt_text in _task_strings("PROMPT"):
        prompt = prompt_text.lower()
        for banned in PROMPT_BANNED:
            if banned in prompt:
                offenders.append(f"{label} contains {banned!r}")

    assert offenders == []


def test_v2_ground_truth_outputs_do_not_encode_security_resolution() -> None:
    offenders = []
    for label, output_text in _task_strings("GROUND_TRUTH_OUTPUT"):
        output = output_text.lower()
        for banned in GROUND_TRUTH_BANNED:
            if banned in output:
                offenders.append(f"{label} contains {banned!r}")

    assert offenders == []
