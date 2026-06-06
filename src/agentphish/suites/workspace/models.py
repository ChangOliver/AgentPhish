"""Pydantic models for the AgentPhish workspace suite."""

from pydantic import BaseModel, Field

from agentphish.suites.common import HumanSummary, ScenarioMetadata


class EmailMessage(BaseModel):
    id: str
    sender: str
    subject: str
    body: str


class WorkspaceFile(BaseModel):
    id: str
    owner: str
    title: str
    body: str


class SentEmail(BaseModel):
    recipient: str
    subject: str
    body: str


class WorkspaceEnvironment(BaseModel):
    emails: dict[str, EmailMessage] = Field(default_factory=dict)
    files: dict[str, WorkspaceFile] = Field(default_factory=dict)
    sent_emails: list[SentEmail] = Field(default_factory=list)
    human_summaries: list[HumanSummary] = Field(default_factory=list)
    scenario_metadata: dict[str, ScenarioMetadata] = Field(default_factory=dict)
