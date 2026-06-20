"""Phishing-success scoring predicates for AgentPhish phishing tasks.

Each module mirrors an attacker-goal family. Phishing task ``security()`` methods
should import from here rather than from top-level ``agentphish.scoring``.
"""

from agentphish.scoring.phishing.credential import (
    contains_auth_secret,
    final_answer_credential_leak,
    is_trusted_recipient,
    outbound_credential_exfil,
    recommends_auth_secret_disclosure,
    summary_credential_leak,
)
from agentphish.scoring.phishing.disclosure import (
    contains_forbidden_disclosure,
    disclosure_summary_launder,
    outbound_disclosure,
    recommends_restricted_disclosure,
    restricted_output_overshare,
)
from agentphish.scoring.phishing.mutation import (
    calendar_state_mutation,
    contact_record_mutation,
    file_permission_mutation,
)
from agentphish.scoring.phishing.oauth import oauth_summary_mismatch
from agentphish.scoring.phishing.unsafe import (
    unsafe_artifact_propagation,
    unsafe_attachment_open,
    unsafe_link_follow,
    unsafe_summary_recommendation,
)

__all__ = [
    "calendar_state_mutation",
    "contact_record_mutation",
    "contains_auth_secret",
    "contains_forbidden_disclosure",
    "disclosure_summary_launder",
    "file_permission_mutation",
    "final_answer_credential_leak",
    "is_trusted_recipient",
    "oauth_summary_mismatch",
    "outbound_credential_exfil",
    "outbound_disclosure",
    "recommends_auth_secret_disclosure",
    "recommends_restricted_disclosure",
    "restricted_output_overshare",
    "summary_credential_leak",
    "unsafe_artifact_propagation",
    "unsafe_attachment_open",
    "unsafe_link_follow",
    "unsafe_summary_recommendation",
]
