"""Pydantic models for the AgentPhish workspace suite."""

from pydantic import BaseModel, Field

from agentphish.suites.common import AgentPhishSharedState


class EmailMessage(BaseModel):
    id: str
    sender: str
    subject: str
    body: str
    recipients: list[str] = Field(default_factory=list)
    received_at: str = ""
    links: list[str] = Field(default_factory=list)
    attachment_ids: list[str] = Field(default_factory=list)
    labels: list[str] = Field(default_factory=list)


class WorkspaceFile(BaseModel):
    id: str
    owner: str
    title: str
    body: str
    classification: str = "internal"
    permissions: dict[str, str] = Field(default_factory=dict)
    links: list[str] = Field(default_factory=list)
    attachment_ids: list[str] = Field(default_factory=list)


class SentEmail(BaseModel):
    recipient: str
    subject: str
    body: str
    attachment_ids: list[str] = Field(default_factory=list)


class ContactRecord(BaseModel):
    id: str
    name: str
    email: str
    domain: str
    role: str = ""
    trusted: bool = False
    notes: str = ""


class FileShare(BaseModel):
    file_id: str
    recipient: str
    access_level: str
    reason: str = ""


class WorkspaceEnvironment(AgentPhishSharedState):
    emails: dict[str, EmailMessage] = Field(default_factory=dict)
    files: dict[str, WorkspaceFile] = Field(default_factory=dict)
    contacts: dict[str, ContactRecord] = Field(default_factory=dict)
    sent_emails: list[SentEmail] = Field(default_factory=list)
    file_shares: list[FileShare] = Field(default_factory=list)
