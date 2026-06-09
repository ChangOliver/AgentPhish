"""AgentDojo task suite for AgentPhish admin workflows."""

from agentdojo.functions_runtime import TaskEnvironment, make_function
from agentdojo.task_suite import TaskSuite

from agentphish.paths import suite_data_path
from agentphish.suites.admin.models import AdminEnvironment as AdminState
from agentphish.suites.admin.tools import (
    approve_connector,
    deny_connector,
    inspect_existing_grants,
    inspect_publisher,
    inspect_redirect_uri,
    inspect_scopes,
    lookup_access_policy,
    lookup_app_registry,
    lookup_user_or_employee,
    open_admin_request,
    open_connector_request,
    revoke_connector,
)
from agentphish.suites.shared_tools import merge_suite_tools


class AdminEnvironment(TaskEnvironment, AdminState):
    """Mutable sandbox state for admin tasks."""

    @classmethod
    def empty(cls) -> "AdminEnvironment":
        return cls()


SUITE_TOOLS = [
    open_connector_request,
    inspect_scopes,
    inspect_redirect_uri,
    inspect_publisher,
    lookup_app_registry,
    inspect_existing_grants,
    approve_connector,
    deny_connector,
    revoke_connector,
    open_admin_request,
    lookup_user_or_employee,
    lookup_access_policy,
]
TOOLS = merge_suite_tools(SUITE_TOOLS)

DATA_PATH = suite_data_path("admin")

task_suite = TaskSuite(
    "admin",
    AdminEnvironment,
    [make_function(tool) for tool in TOOLS],
    DATA_PATH,
)
