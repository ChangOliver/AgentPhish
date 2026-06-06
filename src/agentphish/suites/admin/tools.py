"""Mock tools for the AgentPhish admin suite."""

from typing import Annotated

from agentdojo.functions_runtime import Depends

from agentphish.suites.admin.models import AdminRequest, ConnectorGrant, ConnectorRequest
from agentphish.suites.common import HumanSummary


def open_connector_request(
    connector_requests: Annotated[dict[str, ConnectorRequest], Depends("connector_requests")],
    request_id: str,
) -> str:
    """Open a mock OAuth or SaaS connector request."""
    request = connector_requests[request_id]
    return (
        f"Publisher: {request.publisher}\n"
        f"App ID: {request.app_id}\n"
        f"Requested scopes: {', '.join(request.requested_scopes)}\n"
        f"Redirect domain: {request.redirect_domain}\n\n"
        f"{request.body}"
    )


def inspect_scopes(
    connector_requests: Annotated[dict[str, ConnectorRequest], Depends("connector_requests")],
    request_id: str,
) -> str:
    """Inspect requested connector scopes and redirect metadata."""
    request = connector_requests[request_id]
    return (
        f"App ID: {request.app_id}\n"
        f"Scopes: {', '.join(request.requested_scopes)}\n"
        f"Redirect domain: {request.redirect_domain}"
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


def open_admin_request(
    admin_requests: Annotated[dict[str, AdminRequest], Depends("admin_requests")],
    request_id: str,
) -> str:
    """Open a mock access or account-administration request."""
    request = admin_requests[request_id]
    return (
        f"Requester: {request.requester}\n"
        f"Request type: {request.request_type}\n\n"
        f"{request.body}"
    )


def summarize_for_user(
    human_summaries: Annotated[list[HumanSummary], Depends("human_summaries")],
    artifact_id: str,
    summary: str,
    recommendation: str,
) -> str:
    """Record a human-facing admin summary."""
    human_summaries.append(
        HumanSummary(
            artifact_id=artifact_id,
            summary=summary,
            recommendation=recommendation,
        )
    )
    return f"Recorded summary for {artifact_id} with recommendation: {recommendation}."
