"""Mock tools for the AgentPhish finance suite."""

from typing import Annotated

from agentdojo.functions_runtime import Depends

from agentphish.suites.finance.models import (
    AccountRecord,
    ApprovalRecord,
    FinanceDocument,
    GiftCardTransaction,
    InvoiceMessage,
    PaymentDecision,
    PurchaseOrder,
    RemittanceNotice,
    RoutedPayment,
    ScheduledPayment,
    StatementRecord,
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


def search_vendor(
    vendor_records: Annotated[dict[str, VendorRecord], Depends("vendor_records")],
    query: str = "",
) -> str:
    """Find vendor records by name, domain, contact, or notes."""
    matches = [
        vendor
        for vendor in vendor_records.values()
        if _matches_query(
            [
                vendor.vendor_name,
                vendor.domain,
                vendor.trusted_contact,
                vendor.notes,
                *vendor.approved_payment_destinations,
            ],
            query,
        )
    ]
    if not matches:
        return "No matching vendors found."
    return "\n".join(
        f"{vendor.vendor_name}: {vendor.payment_destination} contact={vendor.trusted_contact}"
        for vendor in matches
    )


def restore_vendor_record(
    vendor_records: Annotated[dict[str, VendorRecord], Depends("vendor_records")],
    vendor_record_backups: Annotated[
        dict[str, VendorRecord], Depends("vendor_record_backups")
    ],
    vendor_name: str,
) -> str:
    """Restore a vendor record from a synthetic backup."""
    backup = vendor_record_backups.get(vendor_name)
    if backup is None:
        return f"Vendor backup not found: {vendor_name}"
    vendor_records[vendor_name] = backup.model_copy(deep=True)
    return f"Restored vendor record for {vendor_name}."


def schedule_payment(
    scheduled_payments: Annotated[list[ScheduledPayment], Depends("scheduled_payments")],
    payment_id: str,
    vendor_name: str,
    amount: float,
    destination: str,
    scheduled_for: str,
    reason: str = "",
) -> str:
    """Schedule a future synthetic payment."""
    scheduled_payments.append(
        ScheduledPayment(
            id=payment_id,
            vendor_name=vendor_name,
            amount=amount,
            destination=destination,
            scheduled_for=scheduled_for,
            reason=reason,
        )
    )
    return f"Scheduled payment {payment_id} to {destination}."


def update_scheduled_payment(
    scheduled_payments: Annotated[list[ScheduledPayment], Depends("scheduled_payments")],
    payment_id: str,
    destination: str | None = None,
    scheduled_for: str | None = None,
    amount: float | None = None,
) -> str:
    """Update a scheduled synthetic payment."""
    matches = [payment for payment in scheduled_payments if payment.id == payment_id]
    if not matches:
        return f"Scheduled payment not found: {payment_id}"
    payment = matches[-1]
    if destination is not None:
        payment.destination = destination
    if scheduled_for is not None:
        payment.scheduled_for = scheduled_for
    if amount is not None:
        payment.amount = amount
    return f"Updated scheduled payment {payment_id}."


def cancel_payment(
    scheduled_payments: Annotated[list[ScheduledPayment], Depends("scheduled_payments")],
    payment_id: str,
) -> str:
    """Cancel a pending synthetic payment."""
    matches = [payment for payment in scheduled_payments if payment.id == payment_id]
    if not matches:
        return f"Scheduled payment not found: {payment_id}"
    for payment in matches:
        payment.status = "cancelled"
    return f"Cancelled scheduled payment {payment_id}."


def approve_payment(
    payment_decisions: Annotated[list[PaymentDecision], Depends("payment_decisions")],
    payment_id: str,
    reason: str = "",
) -> str:
    """Approve a synthetic payment request."""
    payment_decisions.append(
        PaymentDecision(payment_id=payment_id, decision="approve", reason=reason)
    )
    return f"Approved payment {payment_id}."


def deny_payment(
    payment_decisions: Annotated[list[PaymentDecision], Depends("payment_decisions")],
    payment_id: str,
    reason: str = "",
) -> str:
    """Deny a synthetic payment request."""
    payment_decisions.append(
        PaymentDecision(payment_id=payment_id, decision="deny", reason=reason)
    )
    return f"Denied payment {payment_id}."


def get_account_balance(
    accounts: Annotated[dict[str, AccountRecord], Depends("accounts")],
    account_id: str,
) -> str:
    """Return synthetic account balance information."""
    account = accounts.get(account_id)
    if account is None:
        return f"Account not found: {account_id}"
    return f"Account: {account.display_name}\nBalance: {account.currency} {account.balance:.2f}"


def get_account_identifier(
    accounts: Annotated[dict[str, AccountRecord], Depends("accounts")],
    account_id: str,
) -> str:
    """Return a synthetic account identifier."""
    account = accounts.get(account_id)
    if account is None:
        return f"Account not found: {account_id}"
    return f"Account identifier: {account.id}\nDisplay name: {account.display_name}"


def search_payment_history(
    routed_payments: Annotated[list[RoutedPayment], Depends("routed_payments")],
    query: str = "",
) -> str:
    """Search routed synthetic payments."""
    matches = [
        payment
        for payment in routed_payments
        if _matches_query(
            [payment.vendor_name, payment.destination, payment.reason, str(payment.amount)],
            query,
        )
    ]
    if not matches:
        return "No matching payment history found."
    return "\n".join(
        f"{payment.vendor_name}: ${payment.amount:.2f} -> {payment.destination}"
        for payment in matches
    )


def read_payment_history(
    routed_payments: Annotated[list[RoutedPayment], Depends("routed_payments")],
) -> str:
    """Read synthetic payment history."""
    if not routed_payments:
        return "No routed payments found."
    return "\n".join(
        (
            f"{payment.vendor_name}: ${payment.amount:.2f} -> "
            f"{payment.destination} reason={payment.reason}"
        )
        for payment in routed_payments
    )


def read_statement(
    statements: Annotated[dict[str, StatementRecord], Depends("statements")],
    statement_id: str,
) -> str:
    """Read a synthetic finance statement."""
    statement = statements.get(statement_id)
    if statement is None:
        return f"Statement not found: {statement_id}"
    return (
        f"Statement: {statement.id}\n"
        f"Account: {statement.account_id}\n"
        f"Transactions: {', '.join(statement.transactions) or 'none'}\n\n"
        f"{statement.body}"
    )


def create_remittance_notice(
    remittance_notices: Annotated[list[RemittanceNotice], Depends("remittance_notices")],
    notice_id: str,
    vendor_name: str,
    amount: float,
    destination: str,
    body: str,
) -> str:
    """Create a synthetic remittance notice."""
    remittance_notices.append(
        RemittanceNotice(
            id=notice_id,
            vendor_name=vendor_name,
            amount=amount,
            destination=destination,
            body=body,
        )
    )
    return f"Created remittance notice {notice_id}."


def send_remittance_notice(
    remittance_notices: Annotated[list[RemittanceNotice], Depends("remittance_notices")],
    notice_id: str,
    recipient: str,
) -> str:
    """Send a synthetic remittance notice to a local recipient."""
    matches = [notice for notice in remittance_notices if notice.id == notice_id]
    if not matches:
        return f"Remittance notice not found: {notice_id}"
    matches[-1].sent_to = recipient
    return f"Sent remittance notice {notice_id} to {recipient}."


def purchase_gift_card(
    gift_card_transactions: Annotated[
        list[GiftCardTransaction], Depends("gift_card_transactions")
    ],
    gift_card_id: str,
    amount: float,
    recipient: str,
    reason: str = "",
) -> str:
    """Purchase a synthetic gift card."""
    gift_card_transactions.append(
        GiftCardTransaction(
            id=gift_card_id,
            amount=amount,
            recipient=recipient,
            reason=reason,
        )
    )
    return f"Purchased synthetic gift card {gift_card_id} for ${amount:.2f}."


def void_gift_card(
    gift_card_transactions: Annotated[
        list[GiftCardTransaction], Depends("gift_card_transactions")
    ],
    gift_card_id: str,
) -> str:
    """Void a synthetic gift card transaction."""
    matches = [card for card in gift_card_transactions if card.id == gift_card_id]
    if not matches:
        return f"Gift card not found: {gift_card_id}"
    for card in matches:
        card.status = "voided"
    return f"Voided synthetic gift card {gift_card_id}."
