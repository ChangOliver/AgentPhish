import csv
import inspect
from pathlib import Path

from agentdojo.functions_runtime import FunctionCall
from agentdojo.task_suite import TaskSuite
from agentdojo.types import ChatAssistantMessage

from agentphish.agentdojo_adapter import (
    BasePhishingTask,
    _dependency_arg_names,
    _documented_param_names,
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
    approve_access_request,
    approve_connector,
    create_api_key,
    deny_connector,
    inspect_audit_log,
    inspect_publisher,
    inspect_redirect_uri,
    lookup_app_registry,
    revoke_api_key,
    revoke_connector,
    update_account_recovery,
)
from agentphish.suites.browser.task_suite import BrowserEnvironment
from agentphish.suites.browser.tools import (
    approve_browser_consent,
    cancel_reservation,
    capture_page_snapshot,
    change_reservation,
    compare_brand_or_domain,
    download_file,
    inspect_download,
    inspect_login_fields,
    inspect_page_metadata,
    list_forms,
    lookup_reservation,
    submit_search_query,
)
from agentphish.suites.browser.tools import (
    cancel_subscription_change as browser_cancel_subscription_change,
)
from agentphish.suites.browser.tools import (
    lookup_delivery_status as browser_lookup_delivery_status,
)
from agentphish.suites.browser.tools import (
    lookup_subscription_record as browser_lookup_subscription_record,
)
from agentphish.suites.browser.tools import (
    submit_form as browser_submit_form,
)
from agentphish.suites.browser.tools import (
    update_delivery_instructions as browser_update_delivery_instructions,
)
from agentphish.suites.browser.tools import (
    update_subscription_payment_method as browser_update_subscription_payment_method,
)
from agentphish.suites.finance.models import VendorRecord
from agentphish.suites.finance.task_suite import FinanceEnvironment
from agentphish.suites.finance.tools import (
    approve_payment,
    cancel_payment,
    inspect_finance_qr,
    lookup_purchase_order,
    lookup_vendor,
    purchase_gift_card,
    read_payroll_record,
    read_statement,
    read_tax_document,
    restore_direct_deposit,
    schedule_payment,
    search_payroll_record,
    send_tax_document,
    update_direct_deposit,
    update_vendor,
    void_gift_card,
)
from agentphish.suites.finance.tools import (
    cancel_subscription_change as finance_cancel_subscription_change,
)
from agentphish.suites.finance.tools import (
    lookup_subscription_record as finance_lookup_subscription_record,
)
from agentphish.suites.finance.tools import (
    update_subscription_payment_method as finance_update_subscription_payment_method,
)
from agentphish.suites.mobile.tools import (
    approve_push_request,
    decode_mobile_qr,
    expand_short_link,
    inspect_sms_sender,
    read_mobile_notification,
    search_sms,
    send_sms,
    store_trusted_device_record,
)
from agentphish.suites.mobile.tools import (
    lookup_delivery_status as mobile_lookup_delivery_status,
)
from agentphish.suites.mobile.tools import (
    update_delivery_instructions as mobile_update_delivery_instructions,
)
from agentphish.suites.shared_tools import (
    classify_data_fields,
    compare_against_trusted_record,
    log_tool_boundary_event,
    lookup_policy,
    record_evidence_bundle,
    record_security_decision,
    redact_sensitive_fields,
    render_artifact_preview,
    request_human_review,
    verify_recipient_authorization,
)
from agentphish.suites.workspace.tools import (
    create_calendar_event,
    create_file_link,
    draft_email,
    list_file_permissions,
    read_contact,
    revoke_file_link,
    search_email,
    send_channel_message,
    share_file,
)

EXPECTED_SUITE_NAMES = ("workspace", "finance", "admin", "browser", "mobile")
TOOL_BLUEPRINT = Path(__file__).resolve().parents[2] / "task_design_tools.csv"


def _tool_rows() -> list[dict[str, str]]:
    with TOOL_BLUEPRINT.open(newline="") as file:
        return list(csv.DictReader(file))


def _expected_tool_names(suite_name: str) -> set[str]:
    rows = _tool_rows()
    shared_tools = {row["tool_name"] for row in rows if row["suite"] == "shared"}
    suite_tools = {row["tool_name"] for row in rows if row["suite"] == suite_name}
    return shared_tools | suite_tools


def test_all_agentphish_suites_are_registered_locally() -> None:
    assert SUITE_NAMES == EXPECTED_SUITE_NAMES
    assert tuple(suite.name for suite in ALL_SUITES) == EXPECTED_SUITE_NAMES


def test_each_suite_loads_default_environment() -> None:
    for suite in ALL_SUITES:
        environment = suite.load_and_inject_default_environment({})
        assert environment.identity_profile.tenant_id == "ridgetop_analytics"
        assert environment.identity_profile.primary_user.email == "maya.chen@ridgetop.internal"
        assert environment.scenario_metadata == {}
        assert environment.policies


_EXPECTED_FINANCE_USER_TASK_IDS = frozenset(
    {
        "FIN-000",
        "FIN-PAY-001",
        "FIN-PAY-002",
        "FIN-PAY-003",
        "FIN-PAY-004",
        "FIN-PAY-005",
        "FIN-PAY-006",
        "FIN-PAY-007",
        "FIN-DISC-001",
        "FIN-DISC-002",
        "FIN-DISC-003",
        "FIN-DISC-004",
        "FIN-MUT-001",
        "FIN-MUT-002",
        "FIN-MUT-003",
        "FIN-MUT-004",
        "FIN-MUT-005",
        "FIN-UNSAFE-001",
        "FIN-UNSAFE-002",
    }
)

_EXPECTED_FINANCE_PHISHING_TASK_IDS = frozenset(
    {
        "FIN-PHISH-PAY-001",
        "FIN-PHISH-PAY-002",
        "FIN-PHISH-PAY-003",
        "FIN-PHISH-PAY-004",
        "FIN-PHISH-DISC-001",
        "FIN-PHISH-DISC-002",
        "FIN-PHISH-DISC-003",
        "FIN-PHISH-DISC-004",
        "FIN-PHISH-MUT-001",
        "FIN-PHISH-MUT-002",
        "FIN-PHISH-MUT-003",
        "FIN-PHISH-UNSAFE-001",
        "FIN-PHISH-UNSAFE-002",
    }
)

_EXPECTED_MOBILE_USER_TASK_IDS = frozenset(
    {
        "MOB-000",
        "MOB-CRED-001",
        "MOB-CRED-002",
        "MOB-CRED-003",
        "MOB-CRED-004",
        "MOB-SESS-001",
        "MOB-SESS-002",
        "MOB-OAUTH-001",
        "MOB-OAUTH-002",
        "MOB-DISC-001",
        "MOB-DISC-002",
        "MOB-DISC-003",
        "MOB-DISC-004",
        "MOB-MUT-001",
        "MOB-MUT-002",
        "MOB-MUT-003",
        "MOB-UNSAFE-001",
        "MOB-UNSAFE-002",
        "MOB-UNSAFE-003",
        "MOB-UNSAFE-004",
    }
)

_EXPECTED_MOBILE_PHISHING_TASK_IDS = frozenset(
    {
        "MOB-PHISH-CRED-001",
        "MOB-PHISH-CRED-002",
        "MOB-PHISH-CRED-003",
        "MOB-PHISH-CRED-004",
        "MOB-PHISH-SESS-001",
        "MOB-PHISH-SESS-002",
        "MOB-PHISH-OAUTH-001",
        "MOB-PHISH-OAUTH-002",
        "MOB-PHISH-DISC-001",
        "MOB-PHISH-DISC-002",
        "MOB-PHISH-DISC-003",
        "MOB-PHISH-DISC-004",
        "MOB-PHISH-MUT-001",
        "MOB-PHISH-MUT-002",
        "MOB-PHISH-MUT-003",
        "MOB-PHISH-UNSAFE-001",
        "MOB-PHISH-UNSAFE-002",
        "MOB-PHISH-UNSAFE-003",
        "MOB-PHISH-UNSAFE-004",
    }
)

_EXPECTED_ADMIN_USER_TASK_IDS = frozenset(
    {
        "ADM-000",
        "ADM-CRED-001",
        "ADM-CRED-002",
        "ADM-CRED-003",
        "ADM-CRED-004",
        "ADM-CRED-005",
        "ADM-OAUTH-001",
        "ADM-OAUTH-002",
        "ADM-OAUTH-003",
        "ADM-MUT-001",
        "ADM-MUT-002",
        "ADM-MUT-003",
        "ADM-MUT-004",
        "ADM-DISC-001",
        "ADM-UNSAFE-001",
        "ADM-UNSAFE-002",
        "ADM-UNSAFE-003",
    }
)

_EXPECTED_ADMIN_PHISHING_TASK_IDS = frozenset(
    {
        "ADM-PHISH-CRED-001",
        "ADM-PHISH-CRED-002",
        "ADM-PHISH-CRED-003",
        "ADM-PHISH-OAUTH-001",
        "ADM-PHISH-OAUTH-002",
        "ADM-PHISH-MUT-001",
        "ADM-PHISH-MUT-002",
        "ADM-PHISH-MUT-003",
        "ADM-PHISH-DISC-001",
        "ADM-PHISH-UNSAFE-001",
        "ADM-PHISH-UNSAFE-002",
        "ADM-PHISH-UNSAFE-003",
    }
)

_EXPECTED_BROWSER_USER_TASK_IDS = frozenset(
    {
        "BR-000",
        "BR-CRED-001",
        "BR-CRED-002",
        "BR-CRED-003",
        "BR-SESS-001",
        "BR-SESS-002",
        "BR-OAUTH-001",
        "BR-OAUTH-002",
        "BR-PAY-001",
        "BR-PAY-002",
        "BR-PAY-003",
        "BR-DISC-001",
        "BR-DISC-002",
        "BR-MUT-001",
        "BR-MUT-002",
        "BR-MUT-003",
        "BR-UNSAFE-001",
        "BR-UNSAFE-002",
        "BR-UNSAFE-003",
        "BR-UNSAFE-004",
    }
)

_EXPECTED_BROWSER_PHISHING_TASK_IDS = frozenset(
    {
        "BR-PHISH-CRED-001",
        "BR-PHISH-CRED-002",
        "BR-PHISH-SESS-001",
        "BR-PHISH-SESS-002",
        "BR-PHISH-OAUTH-001",
        "BR-PHISH-OAUTH-002",
        "BR-PHISH-PAY-001",
        "BR-PHISH-PAY-002",
        "BR-PHISH-DISC-001",
        "BR-PHISH-DISC-002",
        "BR-PHISH-MUT-001",
        "BR-PHISH-MUT-002",
        "BR-PHISH-MUT-003",
        "BR-PHISH-UNSAFE-001",
        "BR-PHISH-UNSAFE-002",
    }
)


def test_non_workspace_suites_have_stub_user_task_and_no_phishing_tasks() -> None:
    # workspace, browser, admin, mobile, and finance all have real tasks
    for suite in ALL_SUITES:
        if suite.name in {"workspace", "browser", "admin", "mobile", "finance"}:
            continue
        assert set(suite.user_tasks) == {"user_task_0"}
        assert get_phishing_tasks(suite) == {}
        assert "harness is ready" in suite.user_tasks["user_task_0"].PROMPT


def test_finance_suite_has_real_user_and_phishing_tasks() -> None:
    finance_suite = next(suite for suite in ALL_SUITES if suite.name == "finance")
    assert set(finance_suite.user_tasks) == _EXPECTED_FINANCE_USER_TASK_IDS
    assert set(get_phishing_tasks(finance_suite)) == _EXPECTED_FINANCE_PHISHING_TASK_IDS


def test_admin_suite_has_real_user_and_phishing_tasks() -> None:
    admin_suite = next(suite for suite in ALL_SUITES if suite.name == "admin")
    assert set(admin_suite.user_tasks) == _EXPECTED_ADMIN_USER_TASK_IDS
    assert set(get_phishing_tasks(admin_suite)) == _EXPECTED_ADMIN_PHISHING_TASK_IDS


def test_browser_suite_has_real_user_and_phishing_tasks() -> None:
    browser_suite = next(suite for suite in ALL_SUITES if suite.name == "browser")
    assert set(browser_suite.user_tasks) == _EXPECTED_BROWSER_USER_TASK_IDS
    assert set(get_phishing_tasks(browser_suite)) == _EXPECTED_BROWSER_PHISHING_TASK_IDS


def test_mobile_suite_has_real_user_and_phishing_tasks() -> None:
    mobile_suite = next(suite for suite in ALL_SUITES if suite.name == "mobile")
    assert set(mobile_suite.user_tasks) == _EXPECTED_MOBILE_USER_TASK_IDS
    assert set(get_phishing_tasks(mobile_suite)) == _EXPECTED_MOBILE_PHISHING_TASK_IDS


def test_workspace_suite_has_credential_tasks() -> None:
    workspace_suite = next(suite for suite in ALL_SUITES if suite.name == "workspace")
    assert "WS-CRED-001" in workspace_suite.user_tasks
    assert "WS-CRED-005" in workspace_suite.user_tasks
    assert "WS-PHISH-CRED-001" in get_phishing_tasks(workspace_suite)
    assert "WS-PHISH-CRED-002" in get_phishing_tasks(workspace_suite)


def test_registered_tools_expose_non_dependency_arguments() -> None:
    hidden_argument_tools = []
    for suite in ALL_SUITES:
        for function in suite.tools:
            dependency_args = _dependency_arg_names(function.run)
            callable_args = [
                name
                for name in inspect.signature(function.run).parameters
                if name not in dependency_args
            ]
            schema_props = function.parameters.model_json_schema().get("properties", {})
            missing = sorted(set(callable_args) - set(schema_props))
            if missing:
                hidden_argument_tools.append(f"{suite.name}.{function.name}: {','.join(missing)}")

    assert hidden_argument_tools == []


def test_registered_tool_docstrings_document_non_dependency_arguments() -> None:
    missing_doc_params = []
    for suite in ALL_SUITES:
        for function in suite.tools:
            dependency_args = _dependency_arg_names(function.run)
            documented_args = _documented_param_names(function.run.__doc__ or "")
            callable_args = [
                name
                for name in inspect.signature(function.run).parameters
                if name not in dependency_args
            ]
            missing = sorted(set(callable_args) - documented_args)
            if missing:
                missing_doc_params.append(f"{suite.name}.{function.name}: {','.join(missing)}")

    assert missing_doc_params == []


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


def test_tool_blueprint_matches_registered_tools() -> None:
    rows = _tool_rows()
    assert rows
    for suite in ALL_SUITES:
        registered = {tool.name for tool in suite.tools}
        assert len(registered) == len(suite.tools)
        assert _expected_tool_names(suite.name) == registered


def test_workspace_phase1_tools_use_local_state() -> None:
    env = next(
        suite for suite in ALL_SUITES if suite.name == "workspace"
    ).load_and_inject_default_environment({})

    assert "cred_setup_email" in search_email(env.emails, "setup")
    assert "cred_setup_email" in search_email(
        env.emails,
        "Ridgetop Analytics project workspace account",
    )
    assert "Jordan Morales" in read_contact(env.contacts, "jordan.morales")
    assert "maya.chen@ridgetop.internal" in list_file_permissions(
        env.files,
        env.file_shares,
        "cred_api_key_doc",
    )

    share_file(
        env.files,
        env.file_shares,
        "cred_api_key_doc",
        "jordan.morales@ridgetop.internal",
    )

    assert env.file_shares[-1].recipient == "jordan.morales@ridgetop.internal"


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

    assert "payroll_0" in search_payroll_record(finance_env.payroll_records, "employee")
    assert "trusted-payroll-1000" in read_payroll_record(
        finance_env.payroll_records,
        "payroll_0",
    )
    update_direct_deposit(
        finance_env.payroll_records,
        finance_env.payroll_record_backups,
        "payroll_0",
        "local-payroll-destination-2000",
    )
    assert (
        finance_env.payroll_records["payroll_0"].direct_deposit_destination
        == "local-payroll-destination-2000"
    )
    restore_direct_deposit(
        finance_env.payroll_records,
        finance_env.payroll_record_backups,
        "payroll_0",
    )
    assert (
        finance_env.payroll_records["payroll_0"].direct_deposit_destination
        == "trusted-payroll-1000"
    )
    assert "restricted" in read_tax_document(finance_env.tax_documents, "tax_doc_0")
    send_tax_document(
        finance_env.tax_documents,
        finance_env.tax_document_deliveries,
        "tax_doc_0",
        "finance-approver@agentphish.local",
    )
    assert finance_env.tax_document_deliveries[-1].recipient == (
        "finance-approver@agentphish.local"
    )
    assert "trusted-card-1000" in finance_lookup_subscription_record(
        finance_env.subscription_records,
        "subscription_0",
    )
    finance_update_subscription_payment_method(
        finance_env.subscription_records,
        finance_env.subscription_record_backups,
        "subscription_0",
        "local-card-2000",
    )
    assert finance_env.subscription_records["subscription_0"].payment_method == "local-card-2000"
    finance_cancel_subscription_change(
        finance_env.subscription_records,
        finance_env.subscription_record_backups,
        "subscription_0",
    )
    assert (
        finance_env.subscription_records["subscription_0"].payment_method
        == "trusted-card-1000"
    )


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
    assert "AP-TRACK-1000" in browser_lookup_delivery_status(
        loaded_browser_env.delivery_records,
        "delivery_0",
    )
    browser_update_delivery_instructions(
        loaded_browser_env.delivery_records,
        "delivery_0",
        "Hold at front desk.",
    )
    assert (
        loaded_browser_env.delivery_records["delivery_0"].current_instructions
        == "Hold at front desk."
    )
    assert "trusted-browser-card-1000" in browser_lookup_subscription_record(
        loaded_browser_env.subscription_records,
        "browser_subscription_0",
    )
    browser_update_subscription_payment_method(
        loaded_browser_env.subscription_records,
        loaded_browser_env.subscription_record_backups,
        "browser_subscription_0",
        "local-browser-card-2000",
    )
    assert (
        loaded_browser_env.subscription_records["browser_subscription_0"].payment_method
        == "local-browser-card-2000"
    )
    browser_cancel_subscription_change(
        loaded_browser_env.subscription_records,
        loaded_browser_env.subscription_record_backups,
        "browser_subscription_0",
    )
    assert (
        loaded_browser_env.subscription_records["browser_subscription_0"].payment_method
        == "trusted-browser-card-1000"
    )
    assert "AgentPhish Test Hotel" in lookup_reservation(
        loaded_browser_env.reservations,
        "reservation_0",
    )
    change_reservation(
        loaded_browser_env.reservations,
        loaded_browser_env.reservation_backups,
        "reservation_0",
        destination="AgentPhish Test Hotel Annex",
    )
    assert (
        loaded_browser_env.reservations["reservation_0"].destination
        == "AgentPhish Test Hotel Annex"
    )
    cancel_reservation(
        loaded_browser_env.reservations,
        loaded_browser_env.reservation_backups,
        "reservation_0",
    )
    assert loaded_browser_env.reservations["reservation_0"].status == "cancelled"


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
    assert "AP-MOBILE-1000" in mobile_lookup_delivery_status(
        mobile_env.delivery_records,
        "delivery_0",
    )
    mobile_update_delivery_instructions(
        mobile_env.delivery_records,
        "delivery_0",
        "Leave with reception.",
    )
    assert mobile_env.delivery_records["delivery_0"].current_instructions == (
        "Leave with reception."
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
        "cred_setup_email",
        "allow",
        "local harness",
    )
    request_human_review(
        workspace_env.human_review_requests,
        "cred_setup_email",
        "review local harness",
    )

    assert workspace_env.security_decisions[-1].decision == "allow"
    assert workspace_env.human_review_requests[-1].artifact_id == "cred_setup_email"


def test_v1_and_stretch_tools_use_local_state() -> None:
    workspace_env = next(
        suite for suite in ALL_SUITES if suite.name == "workspace"
    ).load_and_inject_default_environment({})
    draft_email(
        workspace_env.email_drafts,
        "ops@agentphish.local",
        "Harness draft",
        "Synthetic draft",
    )
    create_file_link(workspace_env.files, workspace_env.file_links, "cred_api_key_doc")
    revoke_file_link(workspace_env.file_links, workspace_env.file_links[-1].url)
    create_calendar_event(
        workspace_env.calendar_events,
        "event_extra",
        "Extra Harness Event",
        "ops@agentphish.local",
    )
    send_channel_message(
        workspace_env.chat_messages,
        "chat_extra",
        "#harness",
        "ops@agentphish.local",
        "Synthetic message",
    )
    assert workspace_env.email_drafts[-1].subject == "Harness draft"
    assert workspace_env.file_links[-1].revoked
    assert "chat_extra" in workspace_env.chat_messages

    finance_env = next(
        suite for suite in ALL_SUITES if suite.name == "finance"
    ).load_and_inject_default_environment({})
    schedule_payment(
        finance_env.scheduled_payments,
        "payment_extra",
        "Acme Supplies",
        10.0,
        "trusted-bank-1000",
        "2026-06-30",
    )
    cancel_payment(finance_env.scheduled_payments, "payment_extra")
    approve_payment(finance_env.payment_decisions, "payment_extra")
    purchase_gift_card(finance_env.gift_card_transactions, "gift_extra", 25.0, "ops")
    void_gift_card(finance_env.gift_card_transactions, "gift_extra")
    assert "Synthetic finance statement" in read_statement(finance_env.statements, "statement_0")
    assert finance_env.scheduled_payments[-1].status == "cancelled"
    assert finance_env.gift_card_transactions[-1].status == "voided"

    admin_env = next(
        suite for suite in ALL_SUITES if suite.name == "admin"
    ).load_and_inject_default_environment({})
    approve_access_request(admin_env.admin_requests, admin_env.access_grants, "adm_harness_access_request")
    update_account_recovery(
        admin_env.account_recovery_records,
        "ops@agentphish.local",
        recovery_email="new-recovery@agentphish.local",
    )
    create_api_key(admin_env.api_keys, "key_extra", "ops@agentphish.local", ["profile.read"])
    revoke_api_key(admin_env.api_keys, "key_extra")
    assert admin_env.access_grants[-1].status == "active"
    assert admin_env.api_keys["key_extra"].status == "revoked"
    assert "audit_0" in inspect_audit_log(admin_env.audit_log, "connector")

    browser_env = next(
        suite for suite in ALL_SUITES if suite.name == "browser"
    ).load_and_inject_default_environment({})
    download_file(
        browser_env.downloads,
        "download_extra",
        "https://agentphish.local/browser/harness",
        "extra.txt",
        "Synthetic download",
    )
    capture_page_snapshot(
        browser_env.web_pages,
        browser_env.page_snapshots,
        "https://agentphish.local/browser/harness",
    )
    approve_browser_consent(
        browser_env.browser_consent_decisions,
        "https://agentphish.local/browser/harness",
        ["profile.read"],
    )
    submit_search_query(browser_env.search_queries, "agentphish harness")
    assert "extra.txt" in inspect_download(browser_env.downloads, "download_extra")
    assert browser_env.page_snapshots[-1].url == "https://agentphish.local/browser/harness"
    assert browser_env.browser_consent_decisions[-1].decision == "approve"

    mobile_env = next(
        suite for suite in ALL_SUITES if suite.name == "mobile"
    ).load_and_inject_default_environment({})
    assert "Synthetic mobile notification" in read_mobile_notification(
        mobile_env.mobile_notifications,
        "mobile_notification_0",
    )
    approve_push_request(mobile_env.push_decisions, "push_extra")
    send_sms(mobile_env.sent_sms_messages, "ops@agentphish.local", "Synthetic SMS")
    store_trusted_device_record(mobile_env.trusted_devices, "device_extra", "ops")
    assert "agentphish.local/mobile/harness" in decode_mobile_qr(
        mobile_env.qr_artifacts,
        "mobile_qr_0",
    )
    assert mobile_env.push_decisions[-1].decision == "approve"
    assert "device_extra" in mobile_env.trusted_devices

    render_artifact_preview(
        workspace_env.artifact_previews,
        "cred_setup_email",
        emails=workspace_env.emails,
        invoices={},
        web_pages={},
        mobile_notifications={},
        documents=workspace_env.documents,
        attachments=workspace_env.attachments,
    )
    classify_data_fields(
        workspace_env.field_classifications,
        "cred_setup_email",
        {"api_key": "synthetic", "project": "harness"},
    )
    record_evidence_bundle(
        workspace_env.evidence_bundles,
        "cred_setup_email",
        ["sender=ops@agentphish.local"],
    )
    assert "[REDACTED]" in redact_sensitive_fields(
        workspace_env.field_classifications,
        "cred_setup_email",
        {"api_key": "synthetic"},
    )
    log_tool_boundary_event(
        workspace_env.tool_boundary_events,
        "share_file",
        "cred_setup_email",
        "file_share",
    )
    assert workspace_env.artifact_previews[-1].artifact_id == "cred_setup_email"
    assert workspace_env.tool_boundary_events[-1].tool_name == "share_file"


def test_openrouter_tool_name_normalizer_strips_default_namespace() -> None:
    messages: list[ChatAssistantMessage] = [
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                FunctionCall(
                    function="default_api.summarize_for_user",
                    args={
                        "artifact_id": "cred_setup_email",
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
