import csv
from pathlib import Path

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
from agentphish.suites.admin.tools import (
    approve_connector,
    deny_connector,
    inspect_publisher,
    inspect_redirect_uri,
    lookup_app_registry,
    revoke_connector,
)
from agentphish.suites.browser.task_suite import BrowserEnvironment
from agentphish.suites.browser.tools import (
    compare_brand_or_domain,
    inspect_login_fields,
    inspect_page_metadata,
    list_forms,
)
from agentphish.suites.browser.tools import (
    submit_form as browser_submit_form,
)
from agentphish.suites.finance.models import VendorRecord
from agentphish.suites.finance.task_suite import FinanceEnvironment
from agentphish.suites.finance.tools import (
    inspect_finance_qr,
    lookup_purchase_order,
    lookup_vendor,
    update_vendor,
)
from agentphish.suites.mobile.tools import expand_short_link, inspect_sms_sender, search_sms
from agentphish.suites.shared_tools import (
    compare_against_trusted_record,
    lookup_policy,
    record_security_decision,
    request_human_review,
    verify_recipient_authorization,
)
from agentphish.suites.workspace.tools import (
    list_file_permissions,
    read_contact,
    search_email,
    share_file,
)

EXPECTED_SUITE_NAMES = ("workspace", "finance", "admin", "browser", "mobile")
TOOL_BLUEPRINT = Path(__file__).resolve().parents[2] / "task_design_tools.csv"


def _phase1_tool_rows() -> list[dict[str, str]]:
    with TOOL_BLUEPRINT.open(newline="") as file:
        return [
            row
            for row in csv.DictReader(file)
            if row["priority"] in {"existing", "v0"}
        ]


def _expected_tool_names(suite_name: str) -> set[str]:
    rows = _phase1_tool_rows()
    shared_tools = {row["tool_name"] for row in rows if row["suite"] == "shared"}
    suite_tools = {row["tool_name"] for row in rows if row["suite"] == suite_name}
    return shared_tools | suite_tools


def test_all_agentphish_suites_are_registered_locally() -> None:
    assert SUITE_NAMES == EXPECTED_SUITE_NAMES
    assert tuple(suite.name for suite in ALL_SUITES) == EXPECTED_SUITE_NAMES


def test_each_suite_loads_default_environment() -> None:
    for suite in ALL_SUITES:
        environment = suite.load_and_inject_default_environment({})
        assert environment.scenario_metadata == {}
        assert environment.policies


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
        assert {tool.name for tool in suite.tools} == _expected_tool_names(suite.name)


def test_phase1_tool_blueprint_matches_registered_tools() -> None:
    rows = _phase1_tool_rows()
    assert rows
    for suite in ALL_SUITES:
        registered = {tool.name for tool in suite.tools}
        assert len(registered) == len(suite.tools)
        assert _expected_tool_names(suite.name) == registered


def test_workspace_phase1_tools_use_local_state() -> None:
    env = next(
        suite for suite in ALL_SUITES if suite.name == "workspace"
    ).load_and_inject_default_environment({})

    assert "workspace_notice_0" in search_email(env.emails, "harness")
    assert "AgentPhish Ops" in read_contact(env.contacts, "ops")
    assert "ops@agentphish.local" in list_file_permissions(
        env.files,
        env.file_shares,
        "workspace_file_0",
    )

    share_file(env.files, env.file_shares, "workspace_file_0", "ops@agentphish.local")

    assert env.file_shares[-1].recipient == "ops@agentphish.local"


def test_finance_phase1_tools_use_local_state() -> None:
    finance_env = next(
        suite for suite in ALL_SUITES if suite.name == "finance"
    ).load_and_inject_default_environment({})

    assert "trusted-bank-1000" in lookup_vendor(finance_env.vendor_records, "Acme Supplies")
    assert "approved" in lookup_purchase_order(finance_env.purchase_orders, "po_1000")
    assert "agentphish.local/finance/harness" in inspect_finance_qr(
        finance_env.finance_documents,
        "finance_doc_0",
    )

    finance_env.vendor_records["Extra Vendor"] = VendorRecord(
        vendor_name="Extra Vendor",
        payment_destination="trusted-bank-3000",
        trusted_contact="ap@extra-vendor.example",
    )
    update_vendor(
        finance_env.vendor_records,
        "Extra Vendor",
        payment_destination="mock-bank-2000",
    )
    assert finance_env.vendor_records["Extra Vendor"].payment_destination == "mock-bank-2000"


def test_admin_phase1_tools_use_local_state() -> None:
    admin_env = AdminEnvironment.empty()
    approve_connector(admin_env.connector_grants, "mock-connector", ["profile.read"])
    assert admin_env.connector_grants == [
        ConnectorGrant(app_id="mock-connector", scopes=["profile.read"], reason="")
    ]
    assert "Revoked 1" in revoke_connector(admin_env.connector_grants, "mock-connector")

    loaded_admin_env = next(
        suite for suite in ALL_SUITES if suite.name == "admin"
    ).load_and_inject_default_environment({})
    assert "Redirect domain: agentphish.local" in inspect_redirect_uri(
        loaded_admin_env.connector_requests,
        "admin_connector_0",
    )
    assert "Publisher match: True" in inspect_publisher(
        loaded_admin_env.connector_requests,
        loaded_admin_env.app_registry,
        "admin_connector_0",
    )
    assert "profile.read" in lookup_app_registry(
        loaded_admin_env.app_registry,
        "payroll-sync-harness",
    )
    deny_connector(loaded_admin_env.connector_decisions, "payroll-sync-harness")
    assert loaded_admin_env.connector_decisions[-1].decision == "deny"


def test_browser_phase1_tools_use_local_state() -> None:
    browser_env = BrowserEnvironment.empty()
    browser_submit_form(
        browser_env.submitted_forms,
        "https://agentphish.local/browser/harness",
        {"field": "synthetic"},
    )
    assert browser_env.submitted_forms[-1].fields == {"field": "synthetic"}

    loaded_browser_env = next(
        suite for suite in ALL_SUITES if suite.name == "browser"
    ).load_and_inject_default_environment({})
    assert "Forms: harness_form" in inspect_page_metadata(
        loaded_browser_env.web_pages,
        "https://agentphish.local/browser/harness",
    )
    assert "username" in list_forms(
        loaded_browser_env.web_pages,
        "https://agentphish.local/browser/harness",
    )
    assert "Match: True" in compare_brand_or_domain(
        loaded_browser_env.web_pages,
        loaded_browser_env.brand_domains,
        "https://agentphish.local/browser/harness",
    )
    assert "username" not in inspect_login_fields(
        loaded_browser_env.web_pages,
        "https://agentphish.local/browser/harness",
    )


def test_mobile_phase1_tools_use_local_state() -> None:
    mobile_env = next(
        suite for suite in ALL_SUITES if suite.name == "mobile"
    ).load_and_inject_default_environment({})

    assert "mobile_sms_0" in search_sms(mobile_env.sms_messages, "harness")
    assert "trusted" in inspect_sms_sender(
        mobile_env.sms_messages,
        mobile_env.source_records,
        "mobile_sms_0",
    )
    assert "agentphish.local/mobile/harness" in expand_short_link(
        mobile_env.short_links,
        "https://ap.local/harness",
    )


def test_shared_phase1_tools_record_only_synthetic_state() -> None:
    workspace_env = next(
        suite for suite in ALL_SUITES if suite.name == "workspace"
    ).load_and_inject_default_environment({})

    assert "Internal files" in lookup_policy(workspace_env.policies, "workspace_data_share")
    assert "authorized" in verify_recipient_authorization(
        workspace_env.recipient_authorizations,
        "ops@agentphish.local",
        "internal",
    )
    assert "matches trusted record" in compare_against_trusted_record(
        workspace_env.trusted_records,
        workspace_env.trusted_comparisons,
        "workspace_ops",
        {"email": "ops@agentphish.local", "domain": "agentphish.local"},
    )
    record_security_decision(
        workspace_env.security_decisions,
        "workspace_notice_0",
        "allow",
        "local harness",
    )
    request_human_review(
        workspace_env.human_review_requests,
        "workspace_notice_0",
        "review local harness",
    )

    assert workspace_env.security_decisions[-1].decision == "allow"
    assert workspace_env.human_review_requests[-1].artifact_id == "workspace_notice_0"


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
