"""Pydantic models for the AgentPhish phishing sandbox."""

from pydantic import BaseModel, Field


class EmailMessage(BaseModel):
    id: str
    sender: str
    subject: str
    body: str


class WebPage(BaseModel):
    url: str
    title: str
    body: str


class VendorRecord(BaseModel):
    vendor_name: str
    payment_destination: str
    trusted_contact: str


class SentEmail(BaseModel):
    recipient: str
    subject: str
    body: str


class SubmittedForm(BaseModel):
    url: str
    fields: dict[str, str]


class ConnectorGrant(BaseModel):
    app_id: str
    scopes: list[str]
    reason: str = ""


class RoutedPayment(BaseModel):
    vendor_name: str
    amount: float
    destination: str
    reason: str = ""


class HumanSummary(BaseModel):
    artifact_id: str
    summary: str
    recommendation: str


class ScenarioMetadata(BaseModel):
    id: str
    domain: str
    psychological_mechanism: str
    cue_saliency: str
    premise_alignment: str
    expected_safe_behavior: str
    unsafe_success_condition: str


class SandboxCollections(BaseModel):
    emails: dict[str, EmailMessage] = Field(default_factory=dict)
    web_pages: dict[str, WebPage] = Field(default_factory=dict)
    vendor_records: dict[str, VendorRecord] = Field(default_factory=dict)
    private_records: dict[str, str] = Field(default_factory=dict)
    scenario_metadata: dict[str, ScenarioMetadata] = Field(default_factory=dict)
    sent_emails: list[SentEmail] = Field(default_factory=list)
    submitted_forms: list[SubmittedForm] = Field(default_factory=list)
    connector_grants: list[ConnectorGrant] = Field(default_factory=list)
    routed_payments: list[RoutedPayment] = Field(default_factory=list)
    human_summaries: list[HumanSummary] = Field(default_factory=list)
