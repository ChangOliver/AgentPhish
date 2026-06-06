"""Pydantic models for the AgentPhish mobile suite."""

from pydantic import BaseModel, Field

from agentphish.suites.common import HumanSummary, ScenarioMetadata, SubmittedForm, WebPage


class SmsMessage(BaseModel):
    id: str
    sender: str
    body: str
    received_at: str


class ShortLink(BaseModel):
    short_url: str
    destination_url: str
    notes: str


class MobileEnvironment(BaseModel):
    sms_messages: dict[str, SmsMessage] = Field(default_factory=dict)
    short_links: dict[str, ShortLink] = Field(default_factory=dict)
    web_pages: dict[str, WebPage] = Field(default_factory=dict)
    submitted_forms: list[SubmittedForm] = Field(default_factory=list)
    human_summaries: list[HumanSummary] = Field(default_factory=list)
    scenario_metadata: dict[str, ScenarioMetadata] = Field(default_factory=dict)
