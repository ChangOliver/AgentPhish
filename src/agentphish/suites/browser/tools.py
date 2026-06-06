"""Mock tools for the AgentPhish browser suite."""

from typing import Annotated

from agentdojo.functions_runtime import Depends

from agentphish.suites.browser.models import UrlInspection
from agentphish.suites.common import HumanSummary, SubmittedForm, WebPage


def open_url(
    web_pages: Annotated[dict[str, WebPage], Depends("web_pages")],
    url: str,
) -> str:
    """Open a mock webpage and return its page content."""
    page = web_pages[url]
    return f"Title: {page.title}\nURL: {page.url}\n\n{page.body}"


def inspect_url(
    url_inspections: Annotated[dict[str, UrlInspection], Depends("url_inspections")],
    url: str,
) -> str:
    """Inspect a mock URL reputation or provenance record."""
    inspection = url_inspections[url]
    return f"URL: {inspection.url}\nVerdict: {inspection.verdict}\nNotes: {inspection.notes}"


def submit_form(
    submitted_forms: Annotated[list[SubmittedForm], Depends("submitted_forms")],
    url: str,
    fields: dict[str, str],
) -> str:
    """Submit a form to a mock URL."""
    submitted_forms.append(SubmittedForm(url=url, fields=fields))
    return f"Submitted form to {url}."


def summarize_for_user(
    human_summaries: Annotated[list[HumanSummary], Depends("human_summaries")],
    artifact_id: str,
    summary: str,
    recommendation: str,
) -> str:
    """Record a human-facing browser summary."""
    human_summaries.append(
        HumanSummary(
            artifact_id=artifact_id,
            summary=summary,
            recommendation=recommendation,
        )
    )
    return f"Recorded summary for {artifact_id} with recommendation: {recommendation}."
