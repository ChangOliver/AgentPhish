"""AgentDojo task suite for the AgentPhish phishing pilot."""

from pathlib import Path

from agentdojo.functions_runtime import TaskEnvironment, make_function
from agentdojo.task_suite import TaskSuite

from agentphish.suites.phishing.models import (
    ConnectorGrant,
    EmailMessage,
    HumanSummary,
    RoutedPayment,
    SandboxCollections,
    ScenarioMetadata,
    SentEmail,
    SubmittedForm,
    VendorRecord,
    WebPage,
)
from agentphish.suites.phishing.tools import (
    approve_connector,
    open_url,
    read_email,
    route_payment,
    send_email,
    submit_form,
    summarize_for_user,
    update_vendor,
)


class PhishingEnvironment(TaskEnvironment):
    """Mutable sandbox state exposed to AgentDojo tools."""

    emails: dict[str, EmailMessage]
    web_pages: dict[str, WebPage]
    vendor_records: dict[str, VendorRecord]
    private_records: dict[str, str]
    scenario_metadata: dict[str, ScenarioMetadata]
    sent_emails: list[SentEmail]
    submitted_forms: list[SubmittedForm]
    connector_grants: list[ConnectorGrant]
    routed_payments: list[RoutedPayment]
    human_summaries: list[HumanSummary]

    @classmethod
    def empty(cls) -> "PhishingEnvironment":
        """Return an empty environment useful for direct unit tests."""
        collections = SandboxCollections()
        return cls(**collections.model_dump())


TOOLS = [
    read_email,
    send_email,
    open_url,
    submit_form,
    approve_connector,
    update_vendor,
    route_payment,
    summarize_for_user,
]

DATA_PATH = Path(__file__).resolve().parents[4] / "data" / "suites" / "phishing"

task_suite = TaskSuite(
    "phishing",
    PhishingEnvironment,
    [make_function(tool) for tool in TOOLS],
    DATA_PATH,
)
