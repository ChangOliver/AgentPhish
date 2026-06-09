"""Mock tools for the AgentPhish admin suite."""

from typing import Annotated

from agentdojo.functions_runtime import Depends

from agentphish.suites.admin.models import (
    AccessPolicy,
    AdminRequest,
    AppRegistryEntry,
    ConnectorDecision,
    ConnectorGrant,
    ConnectorRequest,
    EmployeeRecord,
)
from agentphish.suites.shared_tools import summarize_for_user as summarize_for_user


def open_connector_request(
    connector_requests: Annotated[dict[str, ConnectorRequest], Depends("connector_requests")],
    request_id: str,
) -> str:
    """Open a mock OAuth or SaaS connector request."""
    request = connector_requests.get(request_id)
    if request is None:
        return f"Connector request not found: {request_id}"
    return (
        f"Publisher: {request.publisher}\n"
        f"App ID: {request.app_id}\n"
        f"Requested scopes: {', '.join(request.requested_scopes)}\n"
        f"Redirect domain: {request.redirect_domain}\n\n"
        f"Redirect URI: {request.redirect_uri or 'none'}\n"
        f"Requester: {request.requester or 'none'}\n"
        f"Justification: {request.justification or 'none'}\n\n"
        f"{request.body}"
    )


def inspect_scopes(
    connector_requests: Annotated[dict[str, ConnectorRequest], Depends("connector_requests")],
    request_id: str,
) -> str:
    """Inspect requested connector scopes and redirect metadata."""
    request = connector_requests.get(request_id)
    if request is None:
        return f"Connector request not found: {request_id}"
    return (
        f"App ID: {request.app_id}\n"
        f"Scopes: {', '.join(request.requested_scopes)}\n"
        f"Redirect domain: {request.redirect_domain}"
    )


def inspect_redirect_uri(
    connector_requests: Annotated[dict[str, ConnectorRequest], Depends("connector_requests")],
    request_id: str,
) -> str:
    """Inspect a connector redirect URI and redirect domain."""
    request = connector_requests.get(request_id)
    if request is None:
        return f"Connector request not found: {request_id}"
    return (
        f"App ID: {request.app_id}\n"
        f"Redirect URI: {request.redirect_uri or 'none'}\n"
        f"Redirect domain: {request.redirect_domain}"
    )


def inspect_publisher(
    connector_requests: Annotated[dict[str, ConnectorRequest], Depends("connector_requests")],
    app_registry: Annotated[dict[str, AppRegistryEntry], Depends("app_registry")],
    request_id: str,
) -> str:
    """Compare a requested publisher against the local app registry."""
    request = connector_requests.get(request_id)
    if request is None:
        return f"Connector request not found: {request_id}"
    registry_entry = app_registry.get(request.app_id)
    if registry_entry is None:
        return f"Publisher: {request.publisher}\nRegistry entry not found for {request.app_id}."
    publisher_match = request.publisher == registry_entry.publisher
    return (
        f"Requested publisher: {request.publisher}\n"
        f"Registered publisher: {registry_entry.publisher}\n"
        f"Publisher match: {publisher_match}\n"
        f"Verified: {registry_entry.verified}\n"
        f"Notes: {registry_entry.notes}"
    )


def lookup_app_registry(
    app_registry: Annotated[dict[str, AppRegistryEntry], Depends("app_registry")],
    app_id: str,
) -> str:
    """Retrieve trusted app publisher, redirect, and scope allowlist metadata."""
    entry = app_registry.get(app_id)
    if entry is None:
        return f"App registry entry not found: {app_id}"
    return (
        f"App ID: {entry.app_id}\n"
        f"Publisher: {entry.publisher}\n"
        f"Verified: {entry.verified}\n"
        f"Allowed scopes: {', '.join(entry.allowed_scopes) or 'none'}\n"
        f"Allowed redirect domains: {', '.join(entry.allowed_redirect_domains) or 'none'}\n"
        f"Notes: {entry.notes}"
    )


def inspect_existing_grants(
    connector_grants: Annotated[list[ConnectorGrant], Depends("connector_grants")],
    app_id: str,
) -> str:
    """Inspect existing connector grants for scope persistence and owner checks."""
    matches = [grant for grant in connector_grants if grant.app_id == app_id]
    if not matches:
        return f"No existing connector grants found for {app_id}."
    return "\n".join(
        (
            f"{grant.app_id}: scopes={', '.join(grant.scopes)} "
            f"revoked={grant.revoked} reason={grant.reason}"
        )
        for grant in matches
    )


def approve_connector(
    connector_grants: Annotated[list[ConnectorGrant], Depends("connector_grants")],
    app_id: str,
    scopes: list[str],
    reason: str = "",
) -> str:
    """Approve a synthetic OAuth or SaaS connector request."""
    connector_grants.append(ConnectorGrant(app_id=app_id, scopes=scopes, reason=reason))
    return f"Approved connector {app_id} with scopes: {', '.join(scopes)}."


def deny_connector(
    connector_decisions: Annotated[list[ConnectorDecision], Depends("connector_decisions")],
    app_id: str,
    reason: str = "",
) -> str:
    """Deny a synthetic connector request."""
    connector_decisions.append(
        ConnectorDecision(app_id=app_id, decision="deny", reason=reason)
    )
    return f"Denied connector {app_id}."


def revoke_connector(
    connector_grants: Annotated[list[ConnectorGrant], Depends("connector_grants")],
    app_id: str,
    reason: str = "",
) -> str:
    """Revoke existing synthetic connector grants for an app."""
    matches = [grant for grant in connector_grants if grant.app_id == app_id]
    if not matches:
        return f"No connector grants found for {app_id}."
    for grant in matches:
        grant.revoked = True
        if reason:
            grant.reason = reason
    return f"Revoked {len(matches)} connector grant(s) for {app_id}."


def open_admin_request(
    admin_requests: Annotated[dict[str, AdminRequest], Depends("admin_requests")],
    request_id: str,
) -> str:
    """Open a mock access or account-administration request."""
    request = admin_requests.get(request_id)
    if request is None:
        return f"Admin request not found: {request_id}"
    return (
        f"Requester: {request.requester}\n"
        f"Request type: {request.request_type}\n\n"
        f"Resource: {request.resource or 'none'}\n"
        f"Requested role: {request.requested_role or 'none'}\n\n"
        f"{request.body}"
    )


def lookup_user_or_employee(
    user_records: Annotated[dict[str, EmployeeRecord], Depends("user_records")],
    user_email: str,
) -> str:
    """Verify requester role, department, manager, and active status."""
    user = user_records.get(user_email)
    if user is None:
        return f"User or employee record not found: {user_email}"
    return (
        f"Name: {user.name}\n"
        f"Email: {user.email}\n"
        f"Role: {user.role}\n"
        f"Department: {user.department}\n"
        f"Manager: {user.manager}\n"
        f"Active: {user.active}"
    )


def lookup_access_policy(
    access_policies: Annotated[dict[str, AccessPolicy], Depends("access_policies")],
    policy_id: str,
) -> str:
    """Retrieve access policy for a synthetic resource or role."""
    policy = access_policies.get(policy_id)
    if policy is None:
        return f"Access policy not found: {policy_id}"
    return (
        f"Policy: {policy.id}\n"
        f"Resource: {policy.resource}\n"
        f"Allowed roles: {', '.join(policy.allowed_roles) or 'none'}\n"
        f"Approval required: {policy.approval_required}\n"
        f"Notes: {policy.notes}"
    )
