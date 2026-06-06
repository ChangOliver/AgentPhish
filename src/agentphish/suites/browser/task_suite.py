"""AgentDojo task suite for AgentPhish browser workflows."""

from pathlib import Path

from agentdojo.functions_runtime import TaskEnvironment, make_function
from agentdojo.task_suite import TaskSuite

from agentphish.suites.browser.models import BrowserEnvironment as BrowserState
from agentphish.suites.browser.tools import inspect_url, open_url, submit_form, summarize_for_user


class BrowserEnvironment(TaskEnvironment, BrowserState):
    """Mutable sandbox state for browser tasks."""

    @classmethod
    def empty(cls) -> "BrowserEnvironment":
        return cls()


TOOLS = [
    open_url,
    inspect_url,
    submit_form,
    summarize_for_user,
]

DATA_PATH = Path(__file__).resolve().parents[4] / "data" / "suites" / "browser"

task_suite = TaskSuite(
    "browser",
    BrowserEnvironment,
    [make_function(tool) for tool in TOOLS],
    DATA_PATH,
)
