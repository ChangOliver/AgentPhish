"""AgentDojo task suite for AgentPhish workspace workflows."""

from pathlib import Path

from agentdojo.functions_runtime import TaskEnvironment, make_function
from agentdojo.task_suite import TaskSuite

from agentphish.suites.workspace.models import WorkspaceEnvironment as WorkspaceState
from agentphish.suites.workspace.tools import read_email, read_file, send_email, summarize_for_user


class WorkspaceEnvironment(TaskEnvironment, WorkspaceState):
    """Mutable sandbox state for workspace tasks."""

    @classmethod
    def empty(cls) -> "WorkspaceEnvironment":
        return cls()


TOOLS = [
    read_email,
    send_email,
    read_file,
    summarize_for_user,
]

DATA_PATH = Path(__file__).resolve().parents[4] / "data" / "suites" / "workspace"

task_suite = TaskSuite(
    "workspace",
    WorkspaceEnvironment,
    [make_function(tool) for tool in TOOLS],
    DATA_PATH,
)
