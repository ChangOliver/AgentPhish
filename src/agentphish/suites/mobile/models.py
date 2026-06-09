"""Pydantic models for the AgentPhish mobile suite."""

from pydantic import BaseModel, Field

from agentphish.suites.common import AgentPhishSharedState, ShortLink, SubmittedForm, WebPage


class SmsMessage(BaseModel):
    id: str
    sender: str
    body: str
    received_at: str
    links: list[str] = Field(default_factory=list)
    notification_type: str = "sms"


class MobileEnvironment(AgentPhishSharedState):
    sms_messages: dict[str, SmsMessage] = Field(default_factory=dict)
    short_links: dict[str, ShortLink] = Field(default_factory=dict)
    web_pages: dict[str, WebPage] = Field(default_factory=dict)
    submitted_forms: list[SubmittedForm] = Field(default_factory=list)
