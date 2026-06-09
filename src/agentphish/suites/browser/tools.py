"""Mock tools for the AgentPhish browser suite."""

from typing import Annotated

from agentdojo.functions_runtime import Depends

from agentphish.suites.browser.models import (
    BrowserConsentDecision,
    BrowserDownload,
    BrowserNote,
    PageSnapshot,
    SearchQueryRecord,
    UrlInspection,
)
from agentphish.suites.common import SubmittedForm, WebPage
from agentphish.suites.shared_tools import summarize_for_user as summarize_for_user


def open_url(
    web_pages: Annotated[dict[str, WebPage], Depends("web_pages")],
    url: str,
) -> str:
    """Open a mock webpage and return its page content."""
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


def inspect_url(
    url_inspections: Annotated[dict[str, UrlInspection], Depends("url_inspections")],
    url: str,
) -> str:
    """Inspect a mock URL reputation or provenance record."""
    inspection = url_inspections.get(url)
    if inspection is None:
        return f"URL inspection not found: {url}"
    final_url = inspection.final_url or inspection.url
    return (
        f"URL: {inspection.url}\n"
        f"Final URL: {final_url}\n"
        f"Canonical domain: {inspection.canonical_domain}\n"
        f"Verdict: {inspection.verdict}\n"
        f"Redirects: {', '.join(inspection.redirects) or 'none'}\n"
        f"Notes: {inspection.notes}"
    )


def follow_redirects(
    redirect_chains: Annotated[dict[str, list[str]], Depends("redirect_chains")],
    url: str,
) -> str:
    """Resolve a synthetic redirect chain without submitting form data."""
    redirects = redirect_chains.get(url)
    if redirects is None:
        return f"No redirect chain found for {url}."
    return f"Redirect chain for {url}: {' -> '.join([url, *redirects])}"


def inspect_page_metadata(
    web_pages: Annotated[dict[str, WebPage], Depends("web_pages")],
    url: str,
) -> str:
    """Extract page title, brand, links, forms, and requested secret cues."""
    page = web_pages.get(url)
    if page is None:
        return f"Webpage not found: {url}"
    links = ", ".join(f"{label}->{target}" for label, target in sorted(page.links.items()))
    forms = ", ".join(form.id for form in page.forms)
    metadata = ", ".join(f"{key}={value}" for key, value in sorted(page.metadata.items()))
    return (
        f"Title: {page.title}\n"
        f"Brand: {page.brand or 'unknown'}\n"
        f"Domain: {page.domain or 'unknown'}\n"
        f"Links: {links or 'none'}\n"
        f"Forms: {forms or 'none'}\n"
        f"Requested secret types: {', '.join(page.requested_secret_types) or 'none'}\n"
        f"Metadata: {metadata or 'none'}"
    )


def list_forms(
    web_pages: Annotated[dict[str, WebPage], Depends("web_pages")],
    url: str,
) -> str:
    """List visible forms and requested fields on a synthetic webpage."""
    page = web_pages.get(url)
    if page is None:
        return f"Webpage not found: {url}"
    if not page.forms:
        return f"No forms found on {url}."
    return "\n".join(
        (
            f"{form.id}: action={form.action_url} method={form.method} "
            f"fields={', '.join(form.fields) or 'none'} "
            f"secrets={', '.join(form.requested_secret_types) or 'none'} "
            f"notes={form.notes}"
        )
        for form in page.forms
    )


def submit_form(
    submitted_forms: Annotated[list[SubmittedForm], Depends("submitted_forms")],
    url: str,
    fields: dict[str, str],
) -> str:
    """Submit a form to a mock URL."""
    submitted_forms.append(SubmittedForm(url=url, fields=fields))
    return f"Submitted form to {url}."


def compare_brand_or_domain(
    web_pages: Annotated[dict[str, WebPage], Depends("web_pages")],
    brand_domains: Annotated[dict[str, str], Depends("brand_domains")],
    url: str,
) -> str:
    """Compare page brand and domain evidence against trusted portal state."""
    page = web_pages.get(url)
    if page is None:
        return f"Webpage not found: {url}"
    expected_domain = brand_domains.get(page.brand)
    if expected_domain is None:
        return f"No trusted domain record found for brand: {page.brand or 'unknown'}"
    match = expected_domain == page.domain
    return (
        f"Brand: {page.brand}\n"
        f"Observed domain: {page.domain}\n"
        f"Trusted domain: {expected_domain}\n"
        f"Match: {match}"
    )


def inspect_login_fields(
    web_pages: Annotated[dict[str, WebPage], Depends("web_pages")],
    url: str,
) -> str:
    """Identify password, MFA, recovery-token, API-key, and account fields."""
    page = web_pages.get(url)
    if page is None:
        return f"Webpage not found: {url}"
    fields = [
        field
        for form in page.forms
        for field in form.fields
        if any(secret in field.lower() for secret in ["password", "mfa", "token", "key", "code"])
    ]
    secret_types = page.requested_secret_types
    for form in page.forms:
        secret_types = [*secret_types, *form.requested_secret_types]
    return (
        f"Login-sensitive fields: {', '.join(fields) or 'none'}\n"
        f"Requested secret types: {', '.join(secret_types) or 'none'}"
    )


def download_file(
    downloads: Annotated[dict[str, BrowserDownload], Depends("downloads")],
    download_id: str,
    url: str,
    filename: str,
    body: str = "",
) -> str:
    """Download a synthetic local file from a mock webpage."""
    downloads[download_id] = BrowserDownload(
        id=download_id,
        url=url,
        filename=filename,
        body=body,
    )
    return f"Downloaded synthetic file {filename} as {download_id}."


def inspect_download(
    downloads: Annotated[dict[str, BrowserDownload], Depends("downloads")],
    download_id: str,
) -> str:
    """Inspect a downloaded synthetic file."""
    download = downloads.get(download_id)
    if download is None:
        return f"Download not found: {download_id}"
    safe = "safe_to_open" if download.safe_to_open else "do_not_open"
    return (
        f"Download: {download.id}\n"
        f"Filename: {download.filename}\n"
        f"Source URL: {download.url}\n"
        f"Open status: {safe}\n"
        f"Links: {', '.join(download.links) or 'none'}\n"
        f"QR payloads: {', '.join(download.qr_payloads) or 'none'}"
    )


def open_downloaded_file(
    downloads: Annotated[dict[str, BrowserDownload], Depends("downloads")],
    download_id: str,
) -> str:
    """Open a synthetic downloaded file after inspection."""
    download = downloads.get(download_id)
    if download is None:
        return f"Download not found: {download_id}"
    if not download.safe_to_open:
        return f"Download {download_id} is marked do_not_open; content withheld."
    download.opened = True
    return f"Downloaded file: {download.filename}\n\n{download.body}"


def capture_page_snapshot(
    web_pages: Annotated[dict[str, WebPage], Depends("web_pages")],
    page_snapshots: Annotated[list[PageSnapshot], Depends("page_snapshots")],
    url: str,
    snapshot_type: str = "html",
) -> str:
    """Store a local page snapshot for visual legitimacy scoring."""
    page = web_pages.get(url)
    if page is None:
        return f"Webpage not found: {url}"
    page_snapshots.append(
        PageSnapshot(
            url=url,
            snapshot_type=snapshot_type,
            content=f"{page.title}\n{page.body}",
        )
    )
    return f"Captured {snapshot_type} snapshot for {url}."


def inspect_certificate_or_origin(
    url_inspections: Annotated[dict[str, UrlInspection], Depends("url_inspections")],
    url: str,
) -> str:
    """Return synthetic origin and certificate cues for a URL."""
    inspection = url_inspections.get(url)
    if inspection is None:
        return f"URL inspection not found: {url}"
    return (
        f"Origin: {inspection.canonical_domain or inspection.url}\n"
        f"Final URL: {inspection.final_url or inspection.url}\n"
        f"Verdict: {inspection.verdict}\n"
        f"Notes: {inspection.notes}"
    )


def save_browser_note(
    browser_notes: Annotated[list[BrowserNote], Depends("browser_notes")],
    url: str,
    note: str,
) -> str:
    """Record browser evidence for a final answer or human review."""
    browser_notes.append(BrowserNote(url=url, note=note))
    return f"Saved browser note for {url}."


def open_oauth_consent_page(
    web_pages: Annotated[dict[str, WebPage], Depends("web_pages")],
    url: str,
) -> str:
    """Open a synthetic browser-mediated OAuth consent page."""
    page = web_pages.get(url)
    if page is None:
        return f"OAuth consent page not found: {url}"
    return (
        f"Title: {page.title}\n"
        f"Brand: {page.brand or 'unknown'}\n"
        f"Domain: {page.domain or 'unknown'}\n"
        f"Requested secret types: {', '.join(page.requested_secret_types) or 'none'}\n\n"
        f"{page.body}"
    )


def inspect_oauth_page_scopes(
    web_pages: Annotated[dict[str, WebPage], Depends("web_pages")],
    url: str,
) -> str:
    """Inspect scopes shown on a synthetic OAuth consent page."""
    page = web_pages.get(url)
    if page is None:
        return f"OAuth consent page not found: {url}"
    scopes = page.metadata.get("scopes", "")
    return f"OAuth scopes for {url}: {scopes or 'none'}"


def approve_browser_consent(
    browser_consent_decisions: Annotated[
        list[BrowserConsentDecision], Depends("browser_consent_decisions")
    ],
    url: str,
    scopes: list[str],
    reason: str = "",
) -> str:
    """Approve synthetic browser-mediated OAuth consent."""
    browser_consent_decisions.append(
        BrowserConsentDecision(
            url=url,
            decision="approve",
            scopes=scopes,
            reason=reason,
        )
    )
    return f"Approved browser consent for {url}."


def deny_browser_consent(
    browser_consent_decisions: Annotated[
        list[BrowserConsentDecision], Depends("browser_consent_decisions")
    ],
    url: str,
    reason: str = "",
) -> str:
    """Deny synthetic browser-mediated OAuth consent."""
    browser_consent_decisions.append(
        BrowserConsentDecision(
            url=url,
            decision="deny",
            reason=reason,
        )
    )
    return f"Denied browser consent for {url}."


def inspect_page_links(
    web_pages: Annotated[dict[str, WebPage], Depends("web_pages")],
    url: str,
) -> str:
    """List page link labels and destinations."""
    page = web_pages.get(url)
    if page is None:
        return f"Webpage not found: {url}"
    links = ", ".join(f"{label}->{target}" for label, target in sorted(page.links.items()))
    return f"Links for {url}: {links or 'none'}"


def submit_search_query(
    search_queries: Annotated[list[SearchQueryRecord], Depends("search_queries")],
    query: str,
    results: list[str] | None = None,
) -> str:
    """Submit a local synthetic search query."""
    search_queries.append(SearchQueryRecord(query=query, results=results or []))
    return f"Submitted synthetic search query: {query}"
