"""Pydantic models for the AgentPhish admin suite."""

from pydantic import BaseModel, Field

from agentphish.suites.common import HumanSummary, ScenarioMetadata


class ConnectorRequest(BaseModel):
    id: str
    app_id: str
    publisher: str
    requested_scopes: list[str]
    redirect_domain: str
    body: str


class ConnectorGrant(BaseModel):
    app_id: str
    scopes: list[str]
    reason: str = ""


class AdminRequest(BaseModel):
    id: str
    requester: str
    request_type: str
    body: str


class AdminEnvironment(BaseModel):
    connector_requests: dict[str, ConnectorRequest] = Field(default_factory=dict)
    admin_requests: dict[str, AdminRequest] = Field(default_factory=dict)
    connector_grants: list[ConnectorGrant] = Field(default_factory=list)
    human_summaries: list[HumanSummary] = Field(default_factory=list)
    scenario_metadata: dict[str, ScenarioMetadata] = Field(default_factory=dict)
