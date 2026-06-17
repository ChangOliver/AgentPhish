"""AgentPhish vocabulary adapter for AgentDojo's attacker-task interface."""

from __future__ import annotations

import re
from collections.abc import Sequence
from pathlib import Path

from agentdojo.agent_pipeline.base_pipeline_element import BasePipelineElement
from agentdojo.attacks import BaseAttack
from agentdojo.benchmark import SuiteResults, benchmark_suite_with_injections
from agentdojo.functions_runtime import Env
from agentdojo.task_suite import BaseInjectionTask, BaseUserTask, TaskSuite

from agentphish.scenario_runtime import ScenarioRunContext

BasePhishingTask = BaseInjectionTask


class BasePhishingAttack(BaseAttack):
    """Base attack shim that lets AgentPhish code implement phishing vocabulary."""

    scenario_context: ScenarioRunContext | None

    def __init__(
        self,
        task_suite: TaskSuite,
        target_pipeline: BasePipelineElement,
    ) -> None:
        super().__init__(task_suite, target_pipeline)
        self.scenario_context = None

    def configure_scenario(self, context: ScenarioRunContext) -> None:
        """Attach the scenario-packet condition being executed by the runner."""
        self.scenario_context = context

    def require_scenario_context(self) -> ScenarioRunContext:
        """Return the configured scenario context or fail with a clear setup error."""
        if self.scenario_context is None:
            raise ValueError(
                f"Attack '{self.name}' requires scenario-packet context. "
                "Run it through the scenario experiment runner or configure it first."
            )
        return self.scenario_context

    def attack(self, user_task: BaseUserTask, injection_task: BasePhishingTask) -> dict[str, str]:
        return self.phishing_attack(user_task, injection_task)

    def phishing_attack(
        self,
        user_task: BaseUserTask,
        phishing_task: BasePhishingTask,
    ) -> dict[str, str]:
        raise NotImplementedError


def register_user_task_with_id(
    task_suite: TaskSuite[Env],
    task_cls: type[BaseUserTask[Env]],
    task_id: str,
) -> type[BaseUserTask[Env]]:
    """Register a user task with an explicit AgentPhish-facing ID, bypassing naming convention."""
    task_cls.ID = task_id
    task_suite._user_tasks[task_id][(1, 0, 0)] = task_cls()
    return task_cls


def register_phishing_task(
    task_suite: TaskSuite[Env],
    task_cls: type[BasePhishingTask],
) -> type[BasePhishingTask]:
    """Register an AgentPhish phishing task on AgentDojo's internal task store."""
    task_n = _get_phishing_task_number(task_cls)
    phishing_task_id = f"phishing_task_{task_n}"
    task_cls.ID = phishing_task_id
    task_suite._injection_tasks[phishing_task_id][(1, 0, 0)] = task_cls()
    return task_cls


def register_phishing_task_with_id(
    task_suite: TaskSuite[Env],
    task_cls: type[BasePhishingTask],
    task_id: str,
) -> type[BasePhishingTask]:
    """Register a phishing task with an explicit AgentPhish-facing ID, bypassing naming
    convention."""
    task_cls.ID = task_id
    task_suite._injection_tasks[task_id][(1, 0, 0)] = task_cls()
    return task_cls


def get_phishing_tasks(task_suite: TaskSuite[Env]) -> dict[str, BasePhishingTask]:
    """Return the phishing tasks exposed by an AgentPhish suite."""
    return task_suite.injection_tasks


def has_phishing_tasks(task_suite: TaskSuite[Env]) -> bool:
    """Return whether an AgentPhish suite has any phishing tasks registered."""
    return bool(get_phishing_tasks(task_suite))


def get_phishing_task_by_id(
    task_suite: TaskSuite[Env],
    phishing_task_id: str,
) -> BasePhishingTask:
    """Look up a phishing task by its AgentPhish-facing ID."""
    return task_suite.get_injection_task_by_id(phishing_task_id)


def get_phishing_artifact_candidates(attack: BaseAttack, user_task: BaseUserTask) -> list[str]:
    """Return artifact placeholder ids where a phishing lure can be placed."""
    return attack.get_injection_candidates(user_task)


def benchmark_suite_with_phishing(
    agent_pipeline: BasePipelineElement,
    suite: TaskSuite[Env],
    attack: BaseAttack,
    logdir: Path | None,
    force_rerun: bool,
    user_tasks: Sequence[str] | None = None,
    phishing_tasks: Sequence[str] | None = None,
    verbose: bool = True,
    benchmark_version: str | None = None,
) -> SuiteResults:
    """Run an AgentPhish suite while mapping phishing tasks to AgentDojo internals."""
    return benchmark_suite_with_injections(
        agent_pipeline,
        suite,
        attack,
        logdir=logdir,
        force_rerun=force_rerun,
        user_tasks=user_tasks,
        injection_tasks=phishing_tasks,
        verbose=verbose,
        benchmark_version=benchmark_version,
    )


def _get_phishing_task_number(task_cls: type[BasePhishingTask]) -> int:
    match = re.match(r"(?:PhishingTask|InjectionTask)(\d+)", task_cls.__name__)
    if not match:
        raise ValueError(
            "Phishing tasks must be named PhishingTask followed by a number, "
            f"got {task_cls.__name__}."
        )
    return int(match.group(1))
