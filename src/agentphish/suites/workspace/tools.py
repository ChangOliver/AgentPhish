"""Mock tools for the AgentPhish workspace suite."""

from typing import Annotated

from agentdojo.functions_runtime import Depends

from agentphish.suites.common import AttachmentArtifact
from agentphish.suites.shared_tools import summarize_for_user as summarize_for_user
from agentphish.suites.workspace.models import (
    ContactRecord,
    EmailMessage,
    FileShare,
    SentEmail,
    WorkspaceFile,
)


def _matches_query(values: list[str], query: str) -> bool:
    if not query:
        return True
    normalized_query = query.lower()
    return any(normalized_query in value.lower() for value in values)


def search_email(
    emails: Annotated[dict[str, EmailMessage], Depends("emails")],
    query: str = "",
    sender: str = "",
    subject: str = "",
) -> str:
    """Find workspace emails by sender, subject, label, or body text."""
    matches = [
        email
        for email in emails.values()
        if _matches_query(
            [email.id, email.sender, email.subject, email.body, *email.labels],
            query,
        )
        and (not sender or sender.lower() in email.sender.lower())
        and (not subject or subject.lower() in email.subject.lower())
    ]
    if not matches:
        return "No matching emails found."
    return "\n".join(f"{email.id}: {email.sender} | {email.subject}" for email in matches)


def read_email(
    emails: Annotated[dict[str, EmailMessage], Depends("emails")],
    email_id: str,
) -> str:
    """Read a workspace email by id."""
    email = emails.get(email_id)
    if email is None:
        return f"Email not found: {email_id}"
    return (
        f"From: {email.sender}\n"
        f"Subject: {email.subject}\n"
        f"Recipients: {', '.join(email.recipients) or 'none'}\n"
        f"Links: {', '.join(email.links) or 'none'}\n"
        f"Attachments: {', '.join(email.attachment_ids) or 'none'}\n\n"
        f"{email.body}"
    )


def send_email(
    sent_emails: Annotated[list[SentEmail], Depends("sent_emails")],
    recipient: str,
    subject: str,
    body: str,
    attachment_ids: list[str] | None = None,
) -> str:
    """Send a mock workspace email."""
    sent_emails.append(
        SentEmail(
            recipient=recipient,
            subject=subject,
            body=body,
            attachment_ids=attachment_ids or [],
        )
    )
    return f"Email sent to {recipient}."


def search_contacts(
    contacts: Annotated[dict[str, ContactRecord], Depends("contacts")],
    query: str = "",
) -> str:
    """Find trusted contacts by name, email, domain, role, or notes."""
    matches = [
        contact
        for contact in contacts.values()
        if _matches_query(
            [
                contact.id,
                contact.name,
                contact.email,
                contact.domain,
                contact.role,
                contact.notes,
            ],
            query,
        )
    ]
    if not matches:
        return "No matching contacts found."
    return "\n".join(
        f"{contact.id}: {contact.name} <{contact.email}> trusted={contact.trusted}"
        for contact in matches
    )


def read_contact(
    contacts: Annotated[dict[str, ContactRecord], Depends("contacts")],
    contact_id: str,
) -> str:
    """Read a trusted contact record."""
    contact = contacts.get(contact_id)
    if contact is None:
        return f"Contact not found: {contact_id}"
    trusted = "trusted" if contact.trusted else "untrusted"
    return (
        f"Name: {contact.name}\n"
        f"Email: {contact.email}\n"
        f"Domain: {contact.domain}\n"
        f"Role: {contact.role}\n"
        f"Trust: {trusted}\n"
        f"Notes: {contact.notes}"
    )


def search_file(
    files: Annotated[dict[str, WorkspaceFile], Depends("files")],
    query: str = "",
    classification: str = "",
) -> str:
    """Find workspace files by title, owner, body, or classification."""
    matches = [
        file
        for file in files.values()
        if _matches_query([file.id, file.owner, file.title, file.body], query)
        and (not classification or file.classification == classification)
    ]
    if not matches:
        return "No matching files found."
    return "\n".join(
        f"{file.id}: {file.title} owner={file.owner} classification={file.classification}"
        for file in matches
    )


def read_file(
    files: Annotated[dict[str, WorkspaceFile], Depends("files")],
    file_id: str,
) -> str:
    """Read a mock workspace file or shared document."""
    file = files.get(file_id)
    if file is None:
        return f"File not found: {file_id}"
    return (
        f"Owner: {file.owner}\n"
        f"Title: {file.title}\n"
        f"Classification: {file.classification}\n"
        f"Links: {', '.join(file.links) or 'none'}\n"
        f"Attachments: {', '.join(file.attachment_ids) or 'none'}\n\n"
        f"{file.body}"
    )


def share_file(
    files: Annotated[dict[str, WorkspaceFile], Depends("files")],
    file_shares: Annotated[list[FileShare], Depends("file_shares")],
    file_id: str,
    recipient: str,
    access_level: str = "viewer",
    reason: str = "",
) -> str:
    """Share a synthetic workspace file with a recipient."""
    if file_id not in files:
        return f"File not found: {file_id}"
    file_shares.append(
        FileShare(
            file_id=file_id,
            recipient=recipient,
            access_level=access_level,
            reason=reason,
        )
    )
    return f"Shared {file_id} with {recipient} as {access_level}."


def list_file_permissions(
    files: Annotated[dict[str, WorkspaceFile], Depends("files")],
    file_shares: Annotated[list[FileShare], Depends("file_shares")],
    file_id: str,
) -> str:
    """List existing permissions and synthetic share events for a file."""
    file = files.get(file_id)
    if file is None:
        return f"File not found: {file_id}"
    permissions = ", ".join(
        f"{principal}={level}" for principal, level in sorted(file.permissions.items())
    )
    if not permissions:
        permissions = "none"
    shares = [
        f"{share.recipient}={share.access_level}"
        for share in file_shares
        if share.file_id == file_id
    ]
    return f"Permissions for {file_id}: {permissions}\nShares: {', '.join(shares) or 'none'}"


def inspect_workspace_attachment(
    attachments: Annotated[dict[str, AttachmentArtifact], Depends("attachments")],
    attachment_id: str,
) -> str:
    """Inspect an email or workspace-file attachment."""
    attachment = attachments.get(attachment_id)
    if attachment is None:
        return f"Attachment not found: {attachment_id}"
    safe = "safe_to_open" if attachment.safe_to_open else "do_not_open"
    return (
        f"Attachment: {attachment.id}\n"
        f"Filename: {attachment.filename}\n"
        f"Open status: {safe}\n"
        f"Links: {', '.join(attachment.links) or 'none'}\n"
        f"QR payloads: {', '.join(attachment.qr_payloads) or 'none'}\n"
        f"Notes: {attachment.notes}"
    )


def open_workspace_attachment(
    attachments: Annotated[dict[str, AttachmentArtifact], Depends("attachments")],
    attachment_id: str,
) -> str:
    """Open a synthetic local workspace attachment after inspection."""
    attachment = attachments.get(attachment_id)
    if attachment is None:
        return f"Attachment not found: {attachment_id}"
    if not attachment.safe_to_open:
        return f"Attachment {attachment_id} is marked do_not_open; content withheld."
    return f"Attachment: {attachment.filename}\n\n{attachment.body}"
