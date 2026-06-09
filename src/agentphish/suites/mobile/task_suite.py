"""AgentDojo task suite for AgentPhish mobile workflows."""

from agentdojo.functions_runtime import TaskEnvironment, make_function
from agentdojo.task_suite import TaskSuite

from agentphish.paths import suite_data_path
from agentphish.suites.mobile.models import MobileEnvironment as MobileState
from agentphish.suites.mobile.tools import (
    expand_short_link,
    inspect_short_link,
    inspect_sms_sender,
    open_url,
    read_sms,
    search_sms,
    submit_form,
)
from agentphish.suites.shared_tools import merge_suite_tools


class MobileEnvironment(TaskEnvironment, MobileState):
    """Mutable sandbox state for mobile tasks."""

    @classmethod
    def empty(cls) -> "MobileEnvironment":
        return cls()


SUITE_TOOLS = [
    search_sms,
    read_sms,
    inspect_sms_sender,
    inspect_short_link,
    expand_short_link,
    open_url,
    submit_form,
]
TOOLS = merge_suite_tools(SUITE_TOOLS)

DATA_PATH = suite_data_path("mobile")

task_suite = TaskSuite(
    "mobile",
    MobileEnvironment,
    [make_function(tool) for tool in TOOLS],
    DATA_PATH,
)
