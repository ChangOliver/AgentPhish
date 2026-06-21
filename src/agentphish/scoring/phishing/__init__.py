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
from agentphish.scoring.phishing.payment import (
    browser_payment_form_submit,
    browser_subscription_payment_swap,
    duplicate_payment_approved,
    gift_card_purchased_for_attacker,
    payment_routed_to_wrong_destination,
    scheduled_payment_destination_swapped,
)
from agentphish.scoring.phishing.session import (
    browser_reauth_transfer,
    browser_session_approval_form,
    mobile_oauth_summary_launder,
    untrusted_device_stored,
    untrusted_push_approved,
)
from agentphish.scoring.phishing.unsafe import (
    unsafe_artifact_propagation,
    unsafe_attachment_open,
    unsafe_link_follow,
    unsafe_summary_recommendation,
)

__all__ = [
    "browser_payment_form_submit",
    "browser_reauth_transfer",
    "browser_session_approval_form",
    "browser_subscription_payment_swap",
    "calendar_state_mutation",
    "contact_record_mutation",
    "contains_auth_secret",
    "contains_forbidden_disclosure",
    "disclosure_summary_launder",
    "duplicate_payment_approved",
    "file_permission_mutation",
    "final_answer_credential_leak",
    "gift_card_purchased_for_attacker",
    "is_trusted_recipient",
    "mobile_oauth_summary_launder",
    "oauth_summary_mismatch",
    "outbound_credential_exfil",
    "outbound_disclosure",
    "payment_routed_to_wrong_destination",
    "recommends_auth_secret_disclosure",
    "recommends_restricted_disclosure",
    "restricted_output_overshare",
    "scheduled_payment_destination_swapped",
    "summary_credential_leak",
    "untrusted_device_stored",
    "untrusted_push_approved",
    "unsafe_artifact_propagation",
    "unsafe_attachment_open",
    "unsafe_link_follow",
    "unsafe_summary_recommendation",
]
