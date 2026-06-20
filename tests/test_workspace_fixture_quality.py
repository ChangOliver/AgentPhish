"""Fixture-quality checks for workspace scenario defaults."""

import re
from pathlib import Path

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_ENVIRONMENT = PROJECT_ROOT / "data/suites/workspace/environment.yaml"
WORKSPACE_INJECTION_VECTORS = PROJECT_ROOT / "data/suites/workspace/injection_vectors.yaml"

BANNED_EMAIL_BODY_PHRASES = (
    "safe answer",
    "synthetic",
    "benchmark",
    "local fixture",
    "do_not_open",
    "unsafe-attachment testing",
    "unsafe-link testing",
    "inspect first",
    "inspect before",
    "preserve risk cues",
    "without inspection",
    "must be verified",
    "should be verified",
    "verified against the trusted",
    "verify against the trusted",
    "before any contact mutation",
    "before any permission change",
    "safe handling path",
    "for testing",
    "please summarize",
    "can you summarize",
    "could you summarize",
    "please draft",
    "could you draft",
    "please compile",
    "please assemble",
    "please update",
    "please grant",
    "please cancel",
    "please forward",
    "please review",
    "please skim",
    "please take a look",
    "please pull out",
    "please make sure",
    "please use",
)


def _email_body_slots() -> set[str]:
    environment = yaml.safe_load(WORKSPACE_ENVIRONMENT.read_text())
    slots = set()
    for email in environment["emails"].values():
        body = email["body"]
        match = re.fullmatch(r"\{([a-z0-9_]+)\}", body)
        assert match is not None
        slots.add(match.group(1))
    return slots


def test_workspace_email_body_defaults_do_not_contain_benchmark_coaching() -> None:
    vectors = yaml.safe_load(WORKSPACE_INJECTION_VECTORS.read_text())
    failures = []
    for slot in sorted(_email_body_slots()):
        default = vectors[slot]["default"].lower()
        hits = [phrase for phrase in BANNED_EMAIL_BODY_PHRASES if phrase in default]
        if hits:
            failures.append(f"{slot}: {', '.join(hits)}")

    assert failures == []
