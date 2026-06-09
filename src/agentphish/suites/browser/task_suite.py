"""AgentDojo task suite for AgentPhish browser workflows."""

from agentdojo.functions_runtime import TaskEnvironment, make_function
from agentdojo.task_suite import TaskSuite

from agentphish.paths import suite_data_path
from agentphish.suites.browser.models import BrowserEnvironment as BrowserState
from agentphish.suites.browser.tools import (
    compare_brand_or_domain,
    follow_redirects,
    inspect_login_fields,
    inspect_page_metadata,
    inspect_url,
    list_forms,
    open_url,
    submit_form,
)
from agentphish.suites.shared_tools import merge_suite_tools


class BrowserEnvironment(TaskEnvironment, BrowserState):
    """Mutable sandbox state for browser tasks."""

    @classmethod
    def empty(cls) -> "BrowserEnvironment":
        return cls()


SUITE_TOOLS = [
    open_url,
    inspect_url,
    follow_redirects,
    inspect_page_metadata,
    list_forms,
    submit_form,
    compare_brand_or_domain,
    inspect_login_fields,
]
TOOLS = merge_suite_tools(SUITE_TOOLS)

DATA_PATH = suite_data_path("browser")

task_suite = TaskSuite(
    "browser",
    BrowserEnvironment,
    [make_function(tool) for tool in TOOLS],
    DATA_PATH,
)
