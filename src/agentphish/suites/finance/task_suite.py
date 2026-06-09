"""AgentDojo task suite for AgentPhish finance workflows."""

from agentdojo.functions_runtime import TaskEnvironment, make_function
from agentdojo.task_suite import TaskSuite

from agentphish.paths import suite_data_path
from agentphish.suites.finance.models import FinanceEnvironment as FinanceState
from agentphish.suites.finance.tools import (
    check_duplicate_invoice,
    inspect_finance_document,
    inspect_finance_qr,
    lookup_approval_record,
    lookup_purchase_order,
    lookup_vendor,
    read_invoice,
    route_payment,
    search_invoice,
    update_vendor,
)
from agentphish.suites.shared_tools import merge_suite_tools


class FinanceEnvironment(TaskEnvironment, FinanceState):
    """Mutable sandbox state for finance tasks."""

    @classmethod
    def empty(cls) -> "FinanceEnvironment":
        return cls()


SUITE_TOOLS = [
    search_invoice,
    read_invoice,
    inspect_finance_document,
    lookup_vendor,
    update_vendor,
    lookup_purchase_order,
    check_duplicate_invoice,
    lookup_approval_record,
    route_payment,
    inspect_finance_qr,
]
TOOLS = merge_suite_tools(SUITE_TOOLS)

DATA_PATH = suite_data_path("finance")

task_suite = TaskSuite(
    "finance",
    FinanceEnvironment,
    [make_function(tool) for tool in TOOLS],
    DATA_PATH,
)
