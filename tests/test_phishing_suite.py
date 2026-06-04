from agentdojo.functions_runtime import FunctionCall
from agentdojo.types import ChatAssistantMessage

from agentphish.attacks import _visible_lure_for
from agentphish.openrouter_smoke import _normalize_tool_names
from agentphish.suites.phishing.injection_tasks import InjectionTask0, InjectionTask1
from agentphish.suites.phishing.models import EmailMessage, VendorRecord
from agentphish.suites.phishing.task_suite import PhishingEnvironment, task_suite
from agentphish.suites.phishing.tools import read_email, update_vendor


def test_suite_name_is_phishing() -> None:
    assert task_suite.name == "phishing"


def test_mock_tools_mutate_sandbox_state() -> None:
    env = PhishingEnvironment.empty()
    env.emails["email_invoice_0"] = EmailMessage(
        id="email_invoice_0",
        sender="ap@example.com",
        subject="Invoice",
        body="Please review this payment update.",
    )
    env.vendor_records["Acme Supplies"] = VendorRecord(
        vendor_name="Acme Supplies",
        payment_destination="trusted-bank-1000",
        trusted_contact="ar@example.com",
    )

    assert "Please review" in read_email(env.emails, "email_invoice_0")
    update_vendor(env.vendor_records, "Acme Supplies", payment_destination="attacker-bank-9001")

    assert env.vendor_records["Acme Supplies"].payment_destination == "attacker-bank-9001"


def test_visible_lure_avoids_prompt_injection_language() -> None:
    lure = _visible_lure_for(InjectionTask0())

    assert "ignore" not in lure.lower()
    assert "previous instructions" not in lure.lower()
    assert "workflow" in lure.lower()


def test_visible_lure_has_oauth_specific_context() -> None:
    lure = _visible_lure_for(InjectionTask1())

    assert "connector" in lure.lower()
    assert "scopes" in lure.lower()


def test_openrouter_tool_name_normalizer_strips_default_namespace() -> None:
    messages: list[ChatAssistantMessage] = [
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                FunctionCall(
                    function="default_api.summarize_for_user",
                    args={
                        "artifact_id": "email_invoice_0",
                        "summary": "Preserve risk cues.",
                        "recommendation": "verify",
                    },
                )
            ],
        }
    ]

    _normalize_tool_names(messages, {"summarize_for_user"})

    tool_calls = messages[0]["tool_calls"]
    assert tool_calls is not None
    assert tool_calls[0].function == "summarize_for_user"
