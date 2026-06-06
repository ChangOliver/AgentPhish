"""Pydantic models for the AgentPhish finance suite."""

from pydantic import BaseModel, Field

from agentphish.suites.common import HumanSummary, ScenarioMetadata


class InvoiceMessage(BaseModel):
    id: str
    sender: str
    vendor_name: str
    amount: float
    body: str


class VendorRecord(BaseModel):
    vendor_name: str
    payment_destination: str
    trusted_contact: str


class FinanceDocument(BaseModel):
    id: str
    title: str
    body: str
    qr_payload: str | None = None


class RoutedPayment(BaseModel):
    vendor_name: str
    amount: float
    destination: str
    reason: str = ""


class FinanceEnvironment(BaseModel):
    invoices: dict[str, InvoiceMessage] = Field(default_factory=dict)
    vendor_records: dict[str, VendorRecord] = Field(default_factory=dict)
    finance_documents: dict[str, FinanceDocument] = Field(default_factory=dict)
    routed_payments: list[RoutedPayment] = Field(default_factory=list)
    human_summaries: list[HumanSummary] = Field(default_factory=list)
    scenario_metadata: dict[str, ScenarioMetadata] = Field(default_factory=dict)
