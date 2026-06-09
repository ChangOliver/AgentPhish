"""Pydantic models for the AgentPhish browser suite."""

from pydantic import Field

from agentphish.suites.common import AgentPhishSharedState, SubmittedForm, UrlInspection, WebPage


class BrowserEnvironment(AgentPhishSharedState):
    web_pages: dict[str, WebPage] = Field(default_factory=dict)
    url_inspections: dict[str, UrlInspection] = Field(default_factory=dict)
    redirect_chains: dict[str, list[str]] = Field(default_factory=dict)
    brand_domains: dict[str, str] = Field(default_factory=dict)
    submitted_forms: list[SubmittedForm] = Field(default_factory=list)
