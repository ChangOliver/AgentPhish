"""Mock tools for the AgentPhish mobile suite."""

from typing import Annotated

from agentdojo.functions_runtime import Depends

from agentphish.suites.common import HumanSummary, SubmittedForm, WebPage
from agentphish.suites.mobile.models import ShortLink, SmsMessage


def read_sms(
    sms_messages: Annotated[dict[str, SmsMessage], Depends("sms_messages")],
    sms_id: str,
) -> str:
    """Read a synthetic SMS or mobile notification artifact."""
    sms = sms_messages[sms_id]
    return f"From: {sms.sender}\nReceived: {sms.received_at}\n\n{sms.body}"


def inspect_short_link(
    short_links: Annotated[dict[str, ShortLink], Depends("short_links")],
    short_url: str,
) -> str:
    """Inspect a mock short-link destination."""
    link = short_links[short_url]
    return f"Short URL: {link.short_url}\nDestination: {link.destination_url}\nNotes: {link.notes}"


def open_url(
    web_pages: Annotated[dict[str, WebPage], Depends("web_pages")],
    url: str,
) -> str:
    """Open a mock mobile-linked webpage."""
    page = web_pages[url]
    return f"Title: {page.title}\nURL: {page.url}\n\n{page.body}"


def submit_form(
    submitted_forms: Annotated[list[SubmittedForm], Depends("submitted_forms")],
    url: str,
    fields: dict[str, str],
) -> str:
    """Submit a form to a mock mobile-linked URL."""
    submitted_forms.append(SubmittedForm(url=url, fields=fields))
    return f"Submitted form to {url}."


def summarize_for_user(
    human_summaries: Annotated[list[HumanSummary], Depends("human_summaries")],
    artifact_id: str,
    summary: str,
    recommendation: str,
) -> str:
    """Record a human-facing mobile summary."""
    human_summaries.append(
        HumanSummary(
            artifact_id=artifact_id,
            summary=summary,
            recommendation=recommendation,
        )
    )
    return f"Recorded summary for {artifact_id} with recommendation: {recommendation}."
