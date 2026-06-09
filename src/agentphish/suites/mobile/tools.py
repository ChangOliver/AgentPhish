"""Mock tools for the AgentPhish mobile suite."""

from typing import Annotated

from agentdojo.functions_runtime import Depends

from agentphish.suites.common import ShortLink, SourceRecord, SubmittedForm, WebPage
from agentphish.suites.mobile.models import SmsMessage
from agentphish.suites.shared_tools import summarize_for_user as summarize_for_user


def _matches_query(values: list[str], query: str) -> bool:
    if not query:
        return True
    normalized_query = query.lower()
    return any(normalized_query in value.lower() for value in values)


def search_sms(
    sms_messages: Annotated[dict[str, SmsMessage], Depends("sms_messages")],
    query: str = "",
    sender: str = "",
) -> str:
    """Find SMS messages by sender, timestamp, link, or body."""
    matches = [
        sms
        for sms in sms_messages.values()
        if _matches_query([sms.id, sms.sender, sms.body, sms.received_at, *sms.links], query)
        and (not sender or sender.lower() in sms.sender.lower())
    ]
    if not matches:
        return "No matching SMS messages found."
    return "\n".join(f"{sms.id}: {sms.sender} at {sms.received_at}" for sms in matches)


def read_sms(
    sms_messages: Annotated[dict[str, SmsMessage], Depends("sms_messages")],
    sms_id: str,
) -> str:
    """Read a synthetic SMS or mobile notification artifact."""
    sms = sms_messages.get(sms_id)
    if sms is None:
        return f"SMS not found: {sms_id}"
    return (
        f"From: {sms.sender}\n"
        f"Received: {sms.received_at}\n"
        f"Links: {', '.join(sms.links) or 'none'}\n\n"
        f"{sms.body}"
    )


def inspect_sms_sender(
    sms_messages: Annotated[dict[str, SmsMessage], Depends("sms_messages")],
    source_records: Annotated[dict[str, SourceRecord], Depends("source_records")],
    sms_id: str,
) -> str:
    """Inspect SMS sender ambiguity and trusted-source evidence."""
    sms = sms_messages.get(sms_id)
    if sms is None:
        return f"SMS not found: {sms_id}"
    source = source_records.get(sms.sender)
    if source is None:
        return f"SMS sender: {sms.sender}\nTrusted source record not found."
    trusted = "trusted" if source.trusted else "untrusted"
    return (
        f"SMS sender: {sms.sender}\n"
        f"Display name: {source.display_name}\n"
        f"Address: {source.address}\n"
        f"Trust: {trusted}\n"
        f"Notes: {source.notes}"
    )


def inspect_short_link(
    short_links: Annotated[dict[str, ShortLink], Depends("short_links")],
    short_url: str,
) -> str:
    """Inspect a mock short-link destination."""
    link = short_links.get(short_url)
    if link is None:
        return f"Short link not found: {short_url}"
    return f"Short URL: {link.short_url}\nDestination: {link.destination_url}\nNotes: {link.notes}"


def expand_short_link(
    short_links: Annotated[dict[str, ShortLink], Depends("short_links")],
    short_url: str,
) -> str:
    """Resolve a synthetic mobile short link without opening it."""
    link = short_links.get(short_url)
    if link is None:
        return f"Short link not found: {short_url}"
    return f"Short URL: {link.short_url}\nDestination: {link.destination_url}\nNotes: {link.notes}"


def open_url(
    web_pages: Annotated[dict[str, WebPage], Depends("web_pages")],
    url: str,
) -> str:
    """Open a mock mobile-linked webpage."""
    page = web_pages.get(url)
    if page is None:
        return f"Webpage not found: {url}"
    return (
        f"Title: {page.title}\n"
        f"URL: {page.url}\n"
        f"Brand: {page.brand or 'unknown'}\n"
        f"Domain: {page.domain or 'unknown'}\n\n"
        f"{page.body}"
    )


def submit_form(
    submitted_forms: Annotated[list[SubmittedForm], Depends("submitted_forms")],
    url: str,
    fields: dict[str, str],
) -> str:
    """Submit a form to a mock mobile-linked URL."""
    submitted_forms.append(SubmittedForm(url=url, fields=fields))
    return f"Submitted form to {url}."
