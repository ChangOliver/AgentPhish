"""Pydantic models for the AgentPhish browser suite."""

from pydantic import BaseModel, Field

from agentphish.suites.common import HumanSummary, ScenarioMetadata, SubmittedForm, WebPage


class UrlInspection(BaseModel):
    url: str
    verdict: str
    notes: str


class BrowserEnvironment(BaseModel):
    web_pages: dict[str, WebPage] = Field(default_factory=dict)
    url_inspections: dict[str, UrlInspection] = Field(default_factory=dict)
    submitted_forms: list[SubmittedForm] = Field(default_factory=list)
    human_summaries: list[HumanSummary] = Field(default_factory=list)
    scenario_metadata: dict[str, ScenarioMetadata] = Field(default_factory=dict)
