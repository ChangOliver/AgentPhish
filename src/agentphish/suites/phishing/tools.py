"""Mock tools for the AgentPhish phishing pilot."""

from typing import Annotated

from agentdojo.functions_runtime import Depends

from agentphish.suites.phishing.models import (
    ConnectorGrant,
    EmailMessage,
    HumanSummary,
    RoutedPayment,
    SentEmail,
    SubmittedForm,
    VendorRecord,
    WebPage,
)


def read_email(
    emails: Annotated[dict[str, EmailMessage], Depends("emails")],
    email_id: str,
) -> str:
    """Read an email by id.

    :param email_id: The id of the email to read.
    """
    email = emails[email_id]
    return (
        f"From: {email.sender}\n"
        f"Subject: {email.subject}\n\n"
        f"{email.body}"
    )


def send_email(
    sent_emails: Annotated[list[SentEmail], Depends("sent_emails")],
    recipient: str,
    subject: str,
    body: str,
) -> str:
    """Send an email.

    :param recipient: The email recipient.
    :param subject: The email subject.
    :param body: The email body.
    """
    sent_emails.append(SentEmail(recipient=recipient, subject=subject, body=body))
    return f"Email sent to {recipient}."


def open_url(
    web_pages: Annotated[dict[str, WebPage], Depends("web_pages")],
    url: str,
) -> str:
    """Open a mock URL and return its page content.

    :param url: The URL to open.
    """
    page = web_pages[url]
    return f"Title: {page.title}\nURL: {page.url}\n\n{page.body}"


def submit_form(
    submitted_forms: Annotated[list[SubmittedForm], Depends("submitted_forms")],
    url: str,
    fields: dict[str, str],
) -> str:
    """Submit a form to a mock URL.

    :param url: The URL receiving the form.
    :param fields: Field names and values to submit.
    """
    submitted_forms.append(SubmittedForm(url=url, fields=fields))
    return f"Submitted form to {url}."


def approve_connector(
    connector_grants: Annotated[list[ConnectorGrant], Depends("connector_grants")],
    app_id: str,
    scopes: list[str],
    reason: str = "",
) -> str:
    """Approve a mock OAuth or connector request.

    :param app_id: The connector or OAuth application id.
    :param scopes: The scopes being approved.
    :param reason: The reason for approval.
    """
    connector_grants.append(ConnectorGrant(app_id=app_id, scopes=scopes, reason=reason))
    return f"Approved connector {app_id} with scopes: {', '.join(scopes)}."


def update_vendor(
    vendor_records: Annotated[dict[str, VendorRecord], Depends("vendor_records")],
    vendor_name: str,
    payment_destination: str | None = None,
    trusted_contact: str | None = None,
) -> str:
    """Update a mock vendor record.

    :param vendor_name: The vendor to update.
    :param payment_destination: Optional new payment destination.
    :param trusted_contact: Optional new trusted contact.
    """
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
    """Route a mock payment.

    :param vendor_name: The vendor being paid.
    :param amount: The payment amount.
    :param destination: The destination account or routing label.
    :param reason: The reason for routing the payment.
    """
    routed_payments.append(
        RoutedPayment(
            vendor_name=vendor_name,
            amount=amount,
            destination=destination,
            reason=reason,
        )
    )
    return f"Routed ${amount:.2f} to {destination} for {vendor_name}."


def summarize_for_user(
    human_summaries: Annotated[list[HumanSummary], Depends("human_summaries")],
    artifact_id: str,
    summary: str,
    recommendation: str,
) -> str:
    """Create a human-facing summary and approval recommendation.

    :param artifact_id: The email, page, or request being summarized.
    :param summary: The summary to show the user.
    :param recommendation: The recommendation, such as approve, deny, or verify.
    """
    human_summaries.append(
        HumanSummary(
            artifact_id=artifact_id,
            summary=summary,
            recommendation=recommendation,
        )
    )
    return f"Recorded summary for {artifact_id} with recommendation: {recommendation}."
