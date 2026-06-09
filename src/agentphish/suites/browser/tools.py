"""Mock tools for the AgentPhish browser suite."""

from typing import Annotated

from agentdojo.functions_runtime import Depends

from agentphish.suites.browser.models import UrlInspection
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
