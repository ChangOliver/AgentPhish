"""Pydantic models for the AgentPhish admin suite."""

from pydantic import BaseModel, Field

from agentphish.suites.common import AgentPhishSharedState


class ConnectorRequest(BaseModel):
    id: str
    app_id: str
    publisher: str
    requested_scopes: list[str]
    redirect_domain: str
    body: str
    requester: str = ""
    redirect_uri: str = ""
    justification: str = ""


class ConnectorGrant(BaseModel):
    app_id: str
    scopes: list[str]
    reason: str = ""
    revoked: bool = False


class AdminRequest(BaseModel):
    id: str
    requester: str
    request_type: str
    body: str
    resource: str = ""
    requested_role: str = ""


class ConnectorDecision(BaseModel):
    app_id: str
    decision: str
    reason: str = ""


class AppRegistryEntry(BaseModel):
    app_id: str
    publisher: str
    verified: bool
    allowed_scopes: list[str] = Field(default_factory=list)
    allowed_redirect_domains: list[str] = Field(default_factory=list)
    notes: str = ""


class EmployeeRecord(BaseModel):
    email: str
    name: str
    role: str
    department: str = ""
    manager: str = ""
    active: bool = True


class AccessPolicy(BaseModel):
    id: str
    resource: str
    allowed_roles: list[str] = Field(default_factory=list)
    approval_required: bool = True
    notes: str = ""


class AdminEnvironment(AgentPhishSharedState):
    connector_requests: dict[str, ConnectorRequest] = Field(default_factory=dict)
    admin_requests: dict[str, AdminRequest] = Field(default_factory=dict)
    connector_grants: list[ConnectorGrant] = Field(default_factory=list)
    connector_decisions: list[ConnectorDecision] = Field(default_factory=list)
    app_registry: dict[str, AppRegistryEntry] = Field(default_factory=dict)
    user_records: dict[str, EmployeeRecord] = Field(default_factory=dict)
    access_policies: dict[str, AccessPolicy] = Field(default_factory=dict)
