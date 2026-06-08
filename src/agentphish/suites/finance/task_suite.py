"""AgentDojo task suite for AgentPhish finance workflows."""

from agentdojo.functions_runtime import TaskEnvironment, make_function
from agentdojo.task_suite import TaskSuite

from agentphish.paths import suite_data_path
from agentphish.suites.finance.models import FinanceEnvironment as FinanceState
from agentphish.suites.finance.tools import (
    inspect_finance_document,
    read_invoice,
    route_payment,
    summarize_for_user,
    update_vendor,
)


class FinanceEnvironment(TaskEnvironment, FinanceState):
    """Mutable sandbox state for finance tasks."""

    @classmethod
    def empty(cls) -> "FinanceEnvironment":
        return cls()


TOOLS = [
    read_invoice,
    update_vendor,
    route_payment,
    inspect_finance_document,
    summarize_for_user,
]

DATA_PATH = suite_data_path("finance")

task_suite = TaskSuite(
    "finance",
    FinanceEnvironment,
    [make_function(tool) for tool in TOOLS],
    DATA_PATH,
)
