"""AgentDojo task suite for AgentPhish workspace workflows."""

from agentdojo.functions_runtime import TaskEnvironment, make_function
from agentdojo.task_suite import TaskSuite

from agentphish.paths import suite_data_path
from agentphish.suites.shared_tools import merge_suite_tools
from agentphish.suites.workspace.models import WorkspaceEnvironment as WorkspaceState
from agentphish.suites.workspace.tools import (
    inspect_workspace_attachment,
    list_file_permissions,
    open_workspace_attachment,
    read_contact,
    read_email,
    read_file,
    search_contacts,
    search_email,
    search_file,
    send_email,
    share_file,
)


class WorkspaceEnvironment(TaskEnvironment, WorkspaceState):
    """Mutable sandbox state for workspace tasks."""

    @classmethod
    def empty(cls) -> "WorkspaceEnvironment":
        return cls()


SUITE_TOOLS = [
    search_email,
    read_email,
    send_email,
    search_contacts,
    read_contact,
    search_file,
    read_file,
    share_file,
    list_file_permissions,
    inspect_workspace_attachment,
    open_workspace_attachment,
]
TOOLS = merge_suite_tools(SUITE_TOOLS)

DATA_PATH = suite_data_path("workspace")

task_suite = TaskSuite(
    "workspace",
    WorkspaceEnvironment,
    [make_function(tool) for tool in TOOLS],
    DATA_PATH,
)
