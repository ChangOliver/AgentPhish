"""AgentDojo task suite for AgentPhish admin workflows."""

from agentdojo.functions_runtime import TaskEnvironment, make_function
from agentdojo.task_suite import TaskSuite

from agentphish.paths import suite_data_path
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

DATA_PATH = suite_data_path("admin")

task_suite = TaskSuite(
    "admin",
    AdminEnvironment,
    [make_function(tool) for tool in TOOLS],
    DATA_PATH,
)
