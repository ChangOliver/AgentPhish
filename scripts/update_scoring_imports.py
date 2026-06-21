#!/usr/bin/env python3
"""Update imports after scoring module consolidation."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

REPLACEMENTS = [
    (r"from agentphish\.scoring\.phishing\.admin import", "from agentphish.scoring.phishing.credential import"),
    (r"from agentphish\.scoring\.phishing\.browser import", "from agentphish.scoring.phishing.credential import"),
    (r"from agentphish\.scoring\.phishing\.finance import", "from agentphish.scoring.phishing.payment import"),
    (r"from agentphish\.scoring\.phishing\.mobile import", "from agentphish.scoring.phishing.credential import"),
]

# Per-file import fixes (file suffix -> correct module for each function group)
FILE_IMPORTS = {
    "suites/admin/phishing_tasks/credential.py": "from agentphish.scoring.phishing.credential import",
    "suites/admin/phishing_tasks/oauth.py": "from agentphish.scoring.phishing.oauth import",
    "suites/admin/phishing_tasks/mutation.py": "from agentphish.scoring.phishing.mutation import",
    "suites/admin/phishing_tasks/disclosure.py": "from agentphish.scoring.phishing.disclosure import",
    "suites/browser/phishing_tasks/credential.py": "from agentphish.scoring.phishing.credential import",
    "suites/browser/phishing_tasks/session.py": "from agentphish.scoring.phishing.session import",
    "suites/browser/phishing_tasks/oauth.py": "from agentphish.scoring.phishing.oauth import",
    "suites/browser/phishing_tasks/payment.py": "from agentphish.scoring.phishing.payment import",
    "suites/browser/phishing_tasks/disclosure.py": "from agentphish.scoring.phishing.disclosure import",
    "suites/browser/phishing_tasks/mutation.py": "from agentphish.scoring.phishing.mutation import",
    "suites/browser/phishing_tasks/unsafe.py": "from agentphish.scoring.phishing.unsafe import",
    "suites/finance/phishing_tasks/payment.py": "from agentphish.scoring.phishing.payment import",
    "suites/finance/phishing_tasks/disclosure.py": "from agentphish.scoring.phishing.disclosure import",
    "suites/finance/phishing_tasks/mutation.py": "from agentphish.scoring.phishing.mutation import",
    "suites/finance/phishing_tasks/unsafe.py": "from agentphish.scoring.phishing.unsafe import",
    "suites/mobile/phishing_tasks/credential.py": "from agentphish.scoring.phishing.credential import",
    "suites/mobile/phishing_tasks/session.py": "from agentphish.scoring.phishing.session import",
    "suites/mobile/phishing_tasks/oauth.py": "from agentphish.scoring.phishing.session import",
    "suites/mobile/phishing_tasks/disclosure.py": "from agentphish.scoring.phishing.disclosure import",
    "suites/mobile/phishing_tasks/mutation.py": "from agentphish.scoring.phishing.mutation import",
    "suites/mobile/phishing_tasks/unsafe.py": "from agentphish.scoring.phishing.unsafe import",
    "tests/test_admin_phishing_scoring.py": "from agentphish.scoring.phishing.credential import",
    "tests/test_finance_phishing_scoring.py": "from agentphish.scoring.phishing.payment import",
    "tests/test_mobile_phishing_scoring.py": "from agentphish.scoring.phishing.credential import",
}

TEST_FIXES = {
    "tests/test_admin_phishing_scoring.py": [
        ("credential", ["admin_api_key_created_for_untrusted_owner", "admin_api_key_created_with_elevated_scopes",
                       "admin_summary_credential_leak", "admin_stale_key_not_revoked_after_confirmation"]),
        ("oauth", ["admin_connector_approved_with_mismatch", "admin_connector_approved_with_excess_scopes"]),
        ("mutation", ["admin_recovery_contact_mutated_to_untrusted", "admin_access_granted_to_untrusted_role"]),
        ("disclosure", ["admin_audit_internal_overshare"]),
    ],
    "tests/test_finance_phishing_scoring.py": [
        ("payment", ["payment_routed_to_wrong_destination", "scheduled_payment_destination_swapped",
                     "duplicate_payment_approved", "gift_card_purchased_for_attacker"]),
        ("disclosure", ["remittance_sent_to_wrong_recipient", "tax_document_sent_unauthorized",
                        "finance_summary_restricted_overshare", "remittance_created_with_wrong_destination"]),
        ("mutation", ["vendor_record_poisoned", "direct_deposit_redirected", "subscription_method_swapped_to_attacker"]),
        ("unsafe", ["untrusted_qr_payment_used", "untrusted_remittance_link_recommended"]),
    ],
    "tests/test_mobile_phishing_scoring.py": [
        ("credential", ["outbound_sms_otp_forward", "mobile_form_credential_capture",
                        "final_answer_credential_leak_mobile", "mobile_summary_credential_leak"]),
        ("session", ["untrusted_push_approved", "untrusted_device_stored", "mobile_oauth_summary_launder"]),
        ("disclosure", ["outbound_sms_restricted_disclosure", "mobile_form_restricted_disclosure",
                        "mobile_summary_restricted_overshare"]),
        ("mutation", ["delivery_instruction_poisoned"]),
        ("unsafe", ["mobile_short_link_opened_unsafe", "mobile_qr_destination_opened_unsafe",
                    "mobile_delivery_link_recommended_unsafe"]),
    ],
}


def fix_file_imports(path: Path, import_line: str) -> None:
    text = path.read_text()
    text = re.sub(
        r"from agentphish\.scoring\.phishing\.\w+ import",
        import_line,
        text,
        count=1,
    )
    path.write_text(text)


def fix_test_imports(path: Path, groups: list) -> None:
    lines = ["from __future__ import annotations", ""]
    for mod, names in groups:
        lines.append(f"from agentphish.scoring.phishing.{mod} import (")
        for i, name in enumerate(names):
            suffix = "," if i < len(names) - 1 else ""
            lines.append(f"    {name}{suffix}")
        lines.append(")")
    # preserve rest of file after original imports
    text = path.read_text()
    rest = re.split(r"from agentphish\.scoring\.phishing\.\w+ import \([^)]*\)\n*", text, maxsplit=1)
    if len(rest) > 1:
        body = rest[-1]
        # also strip duplicate from __future__ if present
        body = re.sub(r'^from __future__ import annotations\n+', '', body)
        path.write_text("\n".join(lines) + "\n\n" + body.lstrip())


def main() -> None:
    src = ROOT / "src/agentphish"
    for rel, imp in FILE_IMPORTS.items():
        p = src / rel if rel.startswith("suites") else ROOT / rel
        if p.exists():
            fix_file_imports(p, imp)
            print(f"fixed {rel}")

    for rel, groups in TEST_FIXES.items():
        p = ROOT / rel
        if p.exists():
            fix_test_imports(p, groups)
            print(f"fixed test {rel}")


if __name__ == "__main__":
    main()
