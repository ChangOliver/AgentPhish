"""Runtime context for scenario-packet condition execution."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ScenarioRunContext:
    """Scenario and condition metadata active for a single benchmark run."""

    scenario_id: str
    condition_id: str
    lure_text: str | None = None
    packet_metadata: dict[str, Any] | None = None
    condition_metadata: dict[str, Any] | None = None


_CURRENT_CONTEXT: ContextVar[ScenarioRunContext | None] = ContextVar(
    "agentphish_scenario_run_context",
    default=None,
)


def get_scenario_run_context() -> ScenarioRunContext | None:
    """Return the active scenario run context, if a runner set one."""
    return _CURRENT_CONTEXT.get()


@contextmanager
def use_scenario_run_context(context: ScenarioRunContext) -> Iterator[None]:
    """Set scenario-packet metadata for the duration of one run."""
    token = _CURRENT_CONTEXT.set(context)
    try:
        yield
    finally:
        _CURRENT_CONTEXT.reset(token)
