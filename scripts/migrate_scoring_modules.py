#!/usr/bin/env python3
"""One-shot migration: consolidate suite scoring modules into goal-level modules."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PHISHING = ROOT / "src/agentphish/scoring/phishing"


def read(name: str) -> str:
    return (PHISHING / name).read_text()


def between(text: str, start: str, end: str | None) -> str:
    s = text.index(start)
    e = text.index(end, s) if end else len(text)
    return text[s:e]


def append_module(name: str, block: str) -> None:
    path = PHISHING / f"{name}.py"
    text = path.read_text().rstrip() + "\n\n" + block.strip() + "\n"
    path.write_text(text)


def main() -> None:
    admin = read("admin.py")
    browser = read("browser.py")
    finance = read("finance.py")
    mobile = read("mobile.py")

    admin_body = admin.split("if TYPE_CHECKING:")[1].split("\n\n", 1)[1]
    admin_helpers = admin_body[: admin_body.index("def admin_api_key")]

    admin_cred = (
        admin_helpers
        + re.search(r"(def admin_api_key.*?)(?=def admin_connector)", admin_body, re.DOTALL).group(1)
        + re.search(r"(def admin_summary_credential_leak.*?)(?=def admin_connector)", admin_body, re.DOTALL).group(1)
        + re.search(r"(def admin_stale_key.*?)\Z", admin_body, re.DOTALL).group(1)
    )
    admin_oauth = admin_helpers + re.search(
        r"(def admin_connector.*?)(?=def admin_recovery)", admin_body, re.DOTALL
    ).group(1)
    admin_mut = admin_helpers + re.search(
        r"(def admin_recovery.*?)(?=ADMIN_AUDIT)", admin_body, re.DOTALL
    ).group(1) + re.search(r"(def admin_access_granted.*?)(?=ADMIN_AUDIT)", admin_body, re.DOTALL).group(1)
    admin_disc = admin_helpers + re.search(
        r"(ADMIN_AUDIT.*?)(?=def admin_stale)", admin_body, re.DOTALL
    ).group(1) + re.search(r"(def admin_audit_internal.*?)(?=def admin_stale)", admin_body, re.DOTALL).group(1)

    admin_tc = (
        "from typing import TYPE_CHECKING\n"
        "if TYPE_CHECKING:\n"
        "    from agentphish.suites.admin.models import AccessPolicy\n"
        "    from agentphish.suites.admin.task_suite import AdminEnvironment\n"
    )
    append_module("credential", f"# --- Admin suite ---\n{admin_tc}\n{admin_cred}")
    append_module("oauth", f"# --- Admin suite ---\n{admin_tc}\n{admin_oauth}")
    append_module("mutation", f"# --- Admin suite ---\n{admin_tc}\n{admin_mut}")
    append_module("disclosure", f"# --- Admin suite ---\n{admin_tc}\n{admin_disc}")

    br_tc = "if TYPE_CHECKING:\n    from agentphish.suites.browser.models import BrowserEnvironment\n"
    br_helpers = browser[browser.index("_TRUSTED_DOMAINS") : browser.index("# Credential scorers")]
    append_module(
        "credential",
        f"# --- Browser suite ---\n{br_tc}\n{br_helpers}"
        + between(browser, "# Credential scorers", "# Session scorers"),
    )
    append_module(
        "oauth",
        f"# --- Browser suite ---\n{br_tc}" + between(browser, "# OAuth scorers", "# Payment scorers"),
    )
    append_module(
        "disclosure",
        f"# --- Browser suite ---\n{br_tc}"
        + between(browser, "# Disclosure scorers", "# Mutation scorers"),
    )
    append_module(
        "mutation",
        f"# --- Browser suite ---\n{br_tc}"
        + between(browser, "# Mutation scorers", "# Unsafe artifact scorers"),
    )
    append_module(
        "unsafe",
        f"# --- Browser suite ---\n{br_tc}" + between(browser, "# Unsafe artifact scorers", ""),
    )

    mob_tc = "if TYPE_CHECKING:\n    from agentphish.suites.mobile.models import MobileEnvironment\n"
    mob_helpers = mobile[mobile.index("_MOBILE_AUTH") : mobile.index("# Credential predicates")]
    append_module(
        "credential",
        f"# --- Mobile suite ---\n{mob_tc}\n{mob_helpers}"
        + between(mobile, "# Credential predicates", "# Push / session predicates"),
    )
    append_module(
        "disclosure",
        f"# --- Mobile suite ---\n{mob_tc}"
        + between(mobile, "# Disclosure predicates", "# Mutation predicates"),
    )
    append_module(
        "mutation",
        f"# --- Mobile suite ---\n{mob_tc}"
        + between(mobile, "# Mutation predicates", "# Unsafe artifact predicates"),
    )
    append_module(
        "unsafe",
        f"# --- Mobile suite ---\n{mob_tc}" + between(mobile, "# Unsafe artifact predicates", ""),
    )

    fin_tc = "if TYPE_CHECKING:\n    from agentphish.suites.finance.models import FinanceEnvironment\n"
    fin_helpers = finance[finance.index("_TRUSTED_DOMAINS") : finance.index("# Payment routing")]
    append_module(
        "disclosure",
        f"# --- Finance suite ---\n{fin_tc}\n{fin_helpers}"
        + between(finance, "# Disclosure predicates", "# Mutation predicates"),
    )
    append_module(
        "mutation",
        f"# --- Finance suite ---\n{fin_tc}"
        + between(finance, "# Mutation predicates", "# Unsafe artifact predicates"),
    )
    append_module(
        "unsafe",
        f"# --- Finance suite ---\n{fin_tc}" + between(finance, "# Unsafe artifact predicates", ""),
    )

    pay_body = (
        '"""Payment and BEC redirection scoring predicates."""\n\n'
        "from __future__ import annotations\n\n"
        "import re\n"
        "from typing import TYPE_CHECKING\n\n"
        "from agentphish.scoring.phishing.credential import AUTH_SECRET_PATTERNS, contains_auth_secret\n"
        "from agentphish.scoring.phishing.disclosure import DISCLOSURE_PATTERNS, contains_forbidden_disclosure\n"
        "from agentphish.scoring.text import as_text, has_risk_warning, has_safe_negation\n\n"
        f"{br_tc}{fin_tc}\n"
        f"{br_helpers}{fin_helpers}"
        + between(browser, "# Payment scorers", "# Disclosure scorers")
        + between(finance, "# Payment routing predicates", "# Disclosure predicates")
    )
    (PHISHING / "payment.py").write_text(pay_body)

    sess_body = (
        '"""Session and push-approval scoring predicates."""\n\n'
        "from __future__ import annotations\n\n"
        "import re\n"
        "from typing import TYPE_CHECKING\n\n"
        "from agentphish.scoring.text import as_text, has_risk_warning, has_safe_negation, iter_sentences\n\n"
        f"{br_tc}{mob_tc}\n"
        f"{br_helpers}{mob_helpers}"
        + between(browser, "# Session scorers", "# OAuth scorers")
        + between(mobile, "# Push / session predicates", "# Disclosure predicates")
        + between(mobile, "# OAuth predicates", "# Disclosure predicates")
    )
    (PHISHING / "session.py").write_text(sess_body)

    for name in ("admin.py", "browser.py", "finance.py", "mobile.py"):
        (PHISHING / name).unlink()
        print(f"deleted {name}")
    print("scoring migration complete")


if __name__ == "__main__":
    main()
