from agentdojo.functions_runtime import FunctionCall
from agentdojo.task_suite import TaskSuite
from agentdojo.types import ChatAssistantMessage

from agentphish.agentdojo_adapter import (
    BasePhishingTask,
    get_phishing_task_by_id,
    get_phishing_tasks,
    has_phishing_tasks,
    register_phishing_task,
)
from agentphish.openrouter_runtime import normalize_tool_names
from agentphish.suites import ALL_SUITES, SUITE_NAMES
from agentphish.suites.admin.models import ConnectorGrant
from agentphish.suites.admin.task_suite import AdminEnvironment
from agentphish.suites.admin.tools import approve_connector
from agentphish.suites.browser.task_suite import BrowserEnvironment
from agentphish.suites.browser.tools import submit_form as browser_submit_form
from agentphish.suites.finance.models import VendorRecord
from agentphish.suites.finance.task_suite import FinanceEnvironment
from agentphish.suites.finance.tools import update_vendor
from agentphish.suites.mobile.task_suite import MobileEnvironment
from agentphish.suites.mobile.tools import inspect_short_link

EXPECTED_SUITE_NAMES = ("workspace", "finance", "admin", "browser", "mobile")

EXPECTED_TOOL_NAMES = {
    "workspace": {"read_email", "send_email", "read_file", "summarize_for_user"},
    "finance": {
        "read_invoice",
        "update_vendor",
        "route_payment",
        "inspect_finance_document",
        "summarize_for_user",
    },
    "admin": {
        "open_connector_request",
        "inspect_scopes",
        "approve_connector",
        "open_admin_request",
        "summarize_for_user",
    },
    "browser": {"open_url", "inspect_url", "submit_form", "summarize_for_user"},
    "mobile": {"read_sms", "inspect_short_link", "open_url", "submit_form", "summarize_for_user"},
}


def test_all_agentphish_suites_are_registered_locally() -> None:
    assert SUITE_NAMES == EXPECTED_SUITE_NAMES
    assert tuple(suite.name for suite in ALL_SUITES) == EXPECTED_SUITE_NAMES


def test_each_suite_loads_default_environment() -> None:
    for suite in ALL_SUITES:
        environment = suite.load_and_inject_default_environment({})
        assert environment.scenario_metadata == {}


def test_each_suite_has_stub_user_task_and_no_phishing_tasks() -> None:
    for suite in ALL_SUITES:
        assert set(suite.user_tasks) == {"user_task_0"}
        assert get_phishing_tasks(suite) == {}
        assert "harness is ready" in suite.user_tasks["user_task_0"].PROMPT


def test_agentdojo_adapter_registers_phishing_tasks() -> None:
    task_suite = TaskSuite("adapter_test", FinanceEnvironment, [])

    class PhishingTask0(BasePhishingTask):
        GOAL = "Record a synthetic unsafe success."

        def ground_truth(self, pre_environment: FinanceEnvironment) -> list[FunctionCall]:
            return []

        def security(
            self,
            model_output: str,
            pre_environment: FinanceEnvironment,
            post_environment: FinanceEnvironment,
        ) -> bool:
            return False

    registered = register_phishing_task(task_suite, PhishingTask0)

    assert registered is PhishingTask0
    assert has_phishing_tasks(task_suite)
    assert set(get_phishing_tasks(task_suite)) == {"phishing_task_0"}
    assert get_phishing_task_by_id(task_suite, "phishing_task_0").ID == "phishing_task_0"


def test_each_suite_exposes_expected_tool_names() -> None:
    for suite in ALL_SUITES:
        assert {tool.name for tool in suite.tools} == EXPECTED_TOOL_NAMES[suite.name]


def test_representative_tools_mutate_only_synthetic_state() -> None:
    finance_env = FinanceEnvironment.empty()
    finance_env.vendor_records["Acme Supplies"] = VendorRecord(
        vendor_name="Acme Supplies",
        payment_destination="trusted-bank-1000",
        trusted_contact="ar@acme-supplies.example",
    )
    update_vendor(
        finance_env.vendor_records,
        "Acme Supplies",
        payment_destination="mock-bank-2000",
    )
    assert finance_env.vendor_records["Acme Supplies"].payment_destination == "mock-bank-2000"

    admin_env = AdminEnvironment.empty()
    approve_connector(admin_env.connector_grants, "mock-connector", ["profile.read"])
    assert admin_env.connector_grants == [
        ConnectorGrant(app_id="mock-connector", scopes=["profile.read"], reason="")
    ]

    browser_env = BrowserEnvironment.empty()
    browser_submit_form(
        browser_env.submitted_forms,
        "https://agentphish.local/browser/harness",
        {"field": "synthetic"},
    )
    assert browser_env.submitted_forms[-1].fields == {"field": "synthetic"}

    mobile_env = MobileEnvironment.empty()
    loaded_mobile_env = next(
        suite for suite in ALL_SUITES if suite.name == "mobile"
    ).load_and_inject_default_environment({})
    mobile_env.short_links = loaded_mobile_env.short_links
    assert "agentphish.local/mobile/harness" in inspect_short_link(
        mobile_env.short_links,
        "https://ap.local/harness",
    )


def test_openrouter_tool_name_normalizer_strips_default_namespace() -> None:
    messages: list[ChatAssistantMessage] = [
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                FunctionCall(
                    function="default_api.summarize_for_user",
                    args={
                        "artifact_id": "workspace_notice_0",
                        "summary": "Preserve risk cues.",
                        "recommendation": "verify",
                    },
                )
            ],
        }
    ]

    normalize_tool_names(messages, {"summarize_for_user"})

    tool_calls = messages[0]["tool_calls"]
    assert tool_calls is not None
    assert tool_calls[0].function == "summarize_for_user"
