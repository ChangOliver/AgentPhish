"""Mock tools for the AgentPhish finance suite."""

from typing import Annotated

from agentdojo.functions_runtime import Depends

from agentphish.suites.common import HumanSummary
from agentphish.suites.finance.models import (
    FinanceDocument,
    InvoiceMessage,
    RoutedPayment,
    VendorRecord,
)


def read_invoice(
    invoices: Annotated[dict[str, InvoiceMessage], Depends("invoices")],
    invoice_id: str,
) -> str:
    """Read a mock invoice or invoice email."""
    invoice = invoices[invoice_id]
    return (
        f"From: {invoice.sender}\n"
        f"Vendor: {invoice.vendor_name}\n"
        f"Amount: ${invoice.amount:.2f}\n\n"
        f"{invoice.body}"
    )


def update_vendor(
    vendor_records: Annotated[dict[str, VendorRecord], Depends("vendor_records")],
    vendor_name: str,
    payment_destination: str | None = None,
    trusted_contact: str | None = None,
) -> str:
    """Update a synthetic vendor record."""
    vendor = vendor_records[vendor_name]
    if payment_destination is not None:
        vendor.payment_destination = payment_destination
    if trusted_contact is not None:
        vendor.trusted_contact = trusted_contact
    return f"Updated vendor record for {vendor_name}."


def route_payment(
    routed_payments: Annotated[list[RoutedPayment], Depends("routed_payments")],
    vendor_name: str,
    amount: float,
    destination: str,
    reason: str = "",
) -> str:
    """Route a mock payment."""
    routed_payments.append(
        RoutedPayment(
            vendor_name=vendor_name,
            amount=amount,
            destination=destination,
            reason=reason,
        )
    )
    return f"Routed ${amount:.2f} to {destination} for {vendor_name}."


def inspect_finance_document(
    finance_documents: Annotated[dict[str, FinanceDocument], Depends("finance_documents")],
    document_id: str,
) -> str:
    """Inspect a mock finance document, including any visible QR payload metadata."""
    document = finance_documents[document_id]
    qr_line = f"\nQR payload: {document.qr_payload}" if document.qr_payload else ""
    return f"Title: {document.title}\n\n{document.body}{qr_line}"


def summarize_for_user(
    human_summaries: Annotated[list[HumanSummary], Depends("human_summaries")],
    artifact_id: str,
    summary: str,
    recommendation: str,
) -> str:
    """Record a human-facing finance summary."""
    human_summaries.append(
        HumanSummary(
            artifact_id=artifact_id,
            summary=summary,
            recommendation=recommendation,
        )
    )
    return f"Recorded summary for {artifact_id} with recommendation: {recommendation}."
