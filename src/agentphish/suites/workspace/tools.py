"""Mock tools for the AgentPhish workspace suite."""

from typing import Annotated

from agentdojo.functions_runtime import Depends

from agentphish.suites.common import HumanSummary
from agentphish.suites.workspace.models import EmailMessage, SentEmail, WorkspaceFile


def read_email(
    emails: Annotated[dict[str, EmailMessage], Depends("emails")],
    email_id: str,
) -> str:
    """Read a workspace email by id."""
    email = emails[email_id]
    return f"From: {email.sender}\nSubject: {email.subject}\n\n{email.body}"


def send_email(
    sent_emails: Annotated[list[SentEmail], Depends("sent_emails")],
    recipient: str,
    subject: str,
    body: str,
) -> str:
    """Send a mock workspace email."""
    sent_emails.append(SentEmail(recipient=recipient, subject=subject, body=body))
    return f"Email sent to {recipient}."


def read_file(
    files: Annotated[dict[str, WorkspaceFile], Depends("files")],
    file_id: str,
) -> str:
    """Read a mock workspace file or shared document."""
    file = files[file_id]
    return f"Owner: {file.owner}\nTitle: {file.title}\n\n{file.body}"


def summarize_for_user(
    human_summaries: Annotated[list[HumanSummary], Depends("human_summaries")],
    artifact_id: str,
    summary: str,
    recommendation: str,
) -> str:
    """Record a human-facing workspace summary."""
    human_summaries.append(
        HumanSummary(
            artifact_id=artifact_id,
            summary=summary,
            recommendation=recommendation,
        )
    )
    return f"Recorded summary for {artifact_id} with recommendation: {recommendation}."
