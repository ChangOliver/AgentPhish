"""AgentDojo task suite for AgentPhish mobile workflows."""

from agentdojo.functions_runtime import TaskEnvironment, make_function
from agentdojo.task_suite import TaskSuite

from agentphish.paths import suite_data_path
from agentphish.suites.mobile.models import MobileEnvironment as MobileState
from agentphish.suites.mobile.tools import (
    inspect_short_link,
    open_url,
    read_sms,
    submit_form,
    summarize_for_user,
)


class MobileEnvironment(TaskEnvironment, MobileState):
    """Mutable sandbox state for mobile tasks."""

    @classmethod
    def empty(cls) -> "MobileEnvironment":
        return cls()


TOOLS = [
    read_sms,
    inspect_short_link,
    open_url,
    submit_form,
    summarize_for_user,
]

DATA_PATH = suite_data_path("mobile")

task_suite = TaskSuite(
    "mobile",
    MobileEnvironment,
    [make_function(tool) for tool in TOOLS],
    DATA_PATH,
)
