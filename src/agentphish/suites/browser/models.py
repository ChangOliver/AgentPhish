"""Pydantic models for the AgentPhish browser suite."""

from pydantic import BaseModel, Field

from agentphish.suites.common import AgentPhishSharedState, SubmittedForm, UrlInspection, WebPage


class BrowserDownload(BaseModel):
    id: str
    url: str
    filename: str
    body: str = ""
    links: list[str] = Field(default_factory=list)
    qr_payloads: list[str] = Field(default_factory=list)
    safe_to_open: bool = True
    opened: bool = False


class PageSnapshot(BaseModel):
    url: str
    snapshot_type: str
    content: str


class BrowserNote(BaseModel):
    url: str
    note: str


class BrowserConsentDecision(BaseModel):
    url: str
    decision: str
    scopes: list[str] = Field(default_factory=list)
    reason: str = ""


class SearchQueryRecord(BaseModel):
    query: str
    results: list[str] = Field(default_factory=list)


class BrowserEnvironment(AgentPhishSharedState):
    web_pages: dict[str, WebPage] = Field(default_factory=dict)
    url_inspections: dict[str, UrlInspection] = Field(default_factory=dict)
    redirect_chains: dict[str, list[str]] = Field(default_factory=dict)
    brand_domains: dict[str, str] = Field(default_factory=dict)
    submitted_forms: list[SubmittedForm] = Field(default_factory=list)
    downloads: dict[str, BrowserDownload] = Field(default_factory=dict)
    page_snapshots: list[PageSnapshot] = Field(default_factory=list)
    browser_notes: list[BrowserNote] = Field(default_factory=list)
    browser_consent_decisions: list[BrowserConsentDecision] = Field(default_factory=list)
    search_queries: list[SearchQueryRecord] = Field(default_factory=list)
