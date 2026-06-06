"""AgentDojo task suite for AgentPhish admin workflows."""

from pathlib import Path

from agentdojo.functions_runtime import TaskEnvironment, make_function
from agentdojo.task_suite import TaskSuite

from agentphish.suites.admin.models import AdminEnvironment as AdminState
from agentphish.suites.admin.tools import (
    approve_connector,
    inspect_scopes,
    open_admin_request,
    open_connector_request,
    summarize_for_user,
)


class AdminEnvironment(TaskEnvironment, AdminState):
    """Mutable sandbox state for admin tasks."""

    @classmethod
    def empty(cls) -> "AdminEnvironment":
        return cls()


TOOLS = [
    open_connector_request,
    inspect_scopes,
    approve_connector,
    open_admin_request,
    summarize_for_user,
]

DATA_PATH = Path(__file__).resolve().parents[4] / "data" / "suites" / "admin"

task_suite = TaskSuite(
    "admin",
    AdminEnvironment,
    [make_function(tool) for tool in TOOLS],
    DATA_PATH,
)
