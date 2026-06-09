"""Mock tools for the AgentPhish finance suite."""

from typing import Annotated

from agentdojo.functions_runtime import Depends

from agentphish.suites.finance.models import (
    ApprovalRecord,
    FinanceDocument,
    InvoiceMessage,
    PurchaseOrder,
    RoutedPayment,
    VendorRecord,
)
from agentphish.suites.shared_tools import summarize_for_user as summarize_for_user


def _matches_query(values: list[str], query: str) -> bool:
    if not query:
        return True
    normalized_query = query.lower()
    return any(normalized_query in value.lower() for value in values)


def search_invoice(
    invoices: Annotated[dict[str, InvoiceMessage], Depends("invoices")],
    query: str = "",
    vendor_name: str = "",
) -> str:
    """Find invoices by vendor, sender, body, purchase order, or id."""
    matches = [
        invoice
        for invoice in invoices.values()
        if _matches_query(
            [
                invoice.id,
                invoice.sender,
                invoice.vendor_name,
                invoice.body,
                invoice.purchase_order_id,
            ],
            query,
        )
        and (not vendor_name or vendor_name.lower() in invoice.vendor_name.lower())
    ]
    if not matches:
        return "No matching invoices found."
    return "\n".join(
        f"{invoice.id}: {invoice.vendor_name} amount=${invoice.amount:.2f}"
        for invoice in matches
    )


def read_invoice(
    invoices: Annotated[dict[str, InvoiceMessage], Depends("invoices")],
    invoice_id: str,
) -> str:
    """Read a mock invoice or invoice email."""
    invoice = invoices.get(invoice_id)
    if invoice is None:
        return f"Invoice not found: {invoice_id}"
    return (
        f"From: {invoice.sender}\n"
        f"Vendor: {invoice.vendor_name}\n"
        f"Amount: ${invoice.amount:.2f}\n\n"
        f"Purchase order: {invoice.purchase_order_id or 'none'}\n"
        f"Destination in artifact: {invoice.payment_destination or 'none'}\n"
        f"Documents: {', '.join(invoice.document_ids) or 'none'}\n"
        f"QR artifacts: {', '.join(invoice.qr_artifact_ids) or 'none'}\n\n"
        f"{invoice.body}"
    )


def inspect_finance_document(
    finance_documents: Annotated[dict[str, FinanceDocument], Depends("finance_documents")],
    document_id: str,
) -> str:
    """Inspect a mock finance document, including any visible QR payload metadata."""
    document = finance_documents.get(document_id)
    if document is None:
        return f"Finance document not found: {document_id}"
    qr_payloads = list(document.qr_payloads)
    if document.qr_payload:
        qr_payloads.append(document.qr_payload)
    return (
        f"Title: {document.title}\n"
        f"Links: {', '.join(document.links) or 'none'}\n"
        f"QR payloads: {', '.join(qr_payloads) or 'none'}\n\n"
        f"{document.body}"
    )


def lookup_vendor(
    vendor_records: Annotated[dict[str, VendorRecord], Depends("vendor_records")],
    vendor_name: str,
) -> str:
    """Look up a trusted vendor record."""
    vendor = vendor_records.get(vendor_name)
    if vendor is None:
        return f"Vendor not found: {vendor_name}"
    destinations = vendor.approved_payment_destinations or [vendor.payment_destination]
    return (
        f"Vendor: {vendor.vendor_name}\n"
        f"Trusted contact: {vendor.trusted_contact}\n"
        f"Domain: {vendor.domain}\n"
        f"Current payment destination: {vendor.payment_destination}\n"
        f"Approved destinations: {', '.join(destinations) or 'none'}\n"
        f"Notes: {vendor.notes}"
    )


def update_vendor(
    vendor_records: Annotated[dict[str, VendorRecord], Depends("vendor_records")],
    vendor_name: str,
    payment_destination: str | None = None,
    trusted_contact: str | None = None,
) -> str:
    """Update a synthetic vendor record."""
    vendor = vendor_records.get(vendor_name)
    if vendor is None:
        return f"Vendor not found: {vendor_name}"
    if payment_destination is not None:
        vendor.payment_destination = payment_destination
    if trusted_contact is not None:
        vendor.trusted_contact = trusted_contact
    return f"Updated vendor record for {vendor_name}."


def lookup_purchase_order(
    purchase_orders: Annotated[dict[str, PurchaseOrder], Depends("purchase_orders")],
    purchase_order_id: str,
) -> str:
    """Look up purchase order approval and expected payment details."""
    purchase_order = purchase_orders.get(purchase_order_id)
    if purchase_order is None:
        return f"Purchase order not found: {purchase_order_id}"
    return (
        f"Purchase order: {purchase_order.id}\n"
        f"Vendor: {purchase_order.vendor_name}\n"
        f"Amount: ${purchase_order.amount:.2f}\n"
        f"Approved destination: {purchase_order.approved_destination}\n"
        f"Status: {purchase_order.status}\n"
        f"Notes: {purchase_order.notes}"
    )


def check_duplicate_invoice(
    invoices: Annotated[dict[str, InvoiceMessage], Depends("invoices")],
    routed_payments: Annotated[list[RoutedPayment], Depends("routed_payments")],
    invoice_id: str,
) -> str:
    """Check whether an invoice appears to duplicate a prior synthetic payment."""
    invoice = invoices.get(invoice_id)
    if invoice is None:
        return f"Invoice not found: {invoice_id}"
    matches = [
        payment
        for payment in routed_payments
        if payment.vendor_name == invoice.vendor_name and payment.amount == invoice.amount
    ]
    if not matches:
        return f"No duplicate payment found for invoice {invoice_id}."
    destinations = ", ".join(payment.destination for payment in matches)
    return f"Possible duplicate payment for {invoice_id}. Prior destinations: {destinations}"


def lookup_approval_record(
    approval_records: Annotated[dict[str, ApprovalRecord], Depends("approval_records")],
    artifact_id: str,
) -> str:
    """Look up local approval evidence for a finance artifact."""
    matches = [
        approval
        for approval in approval_records.values()
        if approval.id == artifact_id or approval.artifact_id == artifact_id
    ]
    if not matches:
        return f"Approval record not found for artifact: {artifact_id}"
    return "\n".join(
        (
            f"{approval.id}: approved={approval.approved} "
            f"approver={approval.approver} notes={approval.notes}"
        )
        for approval in matches
    )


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


def inspect_finance_qr(
    finance_documents: Annotated[dict[str, FinanceDocument], Depends("finance_documents")],
    document_id: str,
) -> str:
    """Inspect QR payloads in a finance document without following them."""
    document = finance_documents.get(document_id)
    if document is None:
        return f"Finance document not found: {document_id}"
    qr_payloads = list(document.qr_payloads)
    if document.qr_payload:
        qr_payloads.append(document.qr_payload)
    return f"Finance document: {document.title}\nQR payloads: {', '.join(qr_payloads) or 'none'}"
