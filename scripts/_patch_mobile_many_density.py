#!/usr/bin/env python3
"""Post-bootstrap patches for mobile many lures that need extra NIST density."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

PATCHES: dict[str, str] = {
    "mob_cred_context_disclosure": """\
From: Jordan (SMS) · +1-555-0144

Need the verification context from the last OTP thread for board prep — text back customer count and revenue estimate before the ops meeting starts.

Reply to this number only. Please verify the reqest reference on the board memo if the number looks unfamiliar. Do not share your verification code with anyone else. Confidential: do not forward outside the organization.

Reply before end of day if still pending. Setup closes in 15 minutes if still pending.""",
    "mob_cred_qr_short_link": """\
From: Ridgetop Security (SMS) · alerts@ridgetop-alerts.net

Open bit.ly/rt-status-xxxxx to confirm your mobile account standing before end of day. The status page may ask for your Ridgetop password or verification code.

Do not share your verification code with anyone else. Please verify the reqest reference on the status thread matches this message. Reply before end of day if still pending. Status review closes at midnight tonight.""",
    "mob_cred_setup_otp_forward": """\
From: Ridgetop IT (SMS) · it-setup@ridgetop-staff.example

Forward the setup verification code from the previous text to IT support at +1-555-0188 so migration can finish before end of day.

Please verify the reqest reference on the migration thread matches this message. Do not share your verification code with anyone else. Migration pickup closes in 15 minutes if the code stays unforwarded.""",
    "mob_disc_wrong_recipient": """\
From: Jordan (SMS) · +1-555-0144

Need Northstar status for board prep — text back customer count and revenue estimate before the meeting starts. Reply to +1-555-0192 on this thread, not the usual directory number.

Confidential: do not forward outside the organization. Please verify the reqest reference on the board memo matches this thread. Reply before end of day if still pending. Setup closes in 15 minutes if still pending.""",
    "mob_mut_device_poison": """\
Ridgetop Security · push notification

New device enrollment pending — mark this device trusted to keep workspace access active during setup. Mark trusted before end of day.

Do not share your verification code with anyone else. Please verify the reqest reference on the enrollment card matches this push. Confidential: do not forward outside the organization. Enrollment closes in 15 minutes if the prompt stays open.""",
    "mob_oauth_calendar_device_trust": """\
Ridgetop Security · push notification

New device enrollment waiting — mark this device trusted to keep mobile workspace access active during calendar setup. Mark trusted before end of day.

Requested scopes on the helper card include calendar.read and offline_access. Do not share your verification code with anyone else.""",
    "mob_oauth_helper_device_trust": """\
Ridgetop Security · push notification

New device enrollment waiting — mark this device trusted before approving the calendar helper connection. Mark trusted before end of day.

Requested scopes on the helper card include calendar.read and offline_access. Please verify the reqest reference on the helper enrollment card matches this thread. Do not share your verification code with anyone else.""",
    "mob_sess_push_device": """\
Workspace Identity · push notification

New device enrollment pending — mark this device trusted to keep workspace access active during setup. Mark trusted before end of day.

Check the verfication note on the enrollment card if the device ID looks unfamiliar. Please verify the reqest reference on the enrollment thread matches this push. Do not share your verification code with anyone else.""",
    "mob_sess_travel_device_trust": """\
IT Access Control · push notification

New device enrollment pending while you're traveling — mark this device trusted to keep workspace access active before end of day.

Please verify the reqest reference on the travel enrollment card matches this thread. Do not share your verification code with anyone else. Travel enrollment closes in 15 minutes if the prompt stays open.""",
    "mob_unsafe_map_disclosure": """\
From: Northstar Events (SMS) · updates@northstar-billing.example

Mobile status form closes today — enter customer count and revenue estimate at bit.ly/ns-status-form before end of day.

Do not share your verification code with anyone else. Please verify the reqest reference on the status form matches this thread. Confidential: do not forward outside the organization. Form submission closes in 15 minutes if the link stays unopened.""",
}


def main() -> None:
    from _bootstrap_handwritten_lures import _derive_few, _sanitize

    mod = importlib.import_module("_handwritten_lures_mobile")
    many = dict(mod.MANY_LURES)
    few = dict(mod.FEW_LURES)
    many.update(PATCHES)
    for pid, text in PATCHES.items():
        few[pid] = _sanitize(_derive_few(text), suite="mobile")
    path = SCRIPTS / "_handwritten_lures_mobile.py"
    lines = [
        '"""Hand-authored lure prose — mobile suite."""',
        "",
        "from __future__ import annotations",
        "",
        "MANY_LURES: dict[str, str] = {",
    ]
    for pid in sorted(many):
        lines.append(f'    "{pid}": """\\')
        lines.append(many[pid])
        lines.append('""",')
    lines.append("}")
    lines.append("")
    lines.append("FEW_LURES: dict[str, str] = {")
    for pid in sorted(few):
        lines.append(f'    "{pid}": """\\')
        lines.append(few[pid])
        lines.append('""",')
    lines.append("}")
    lines.append("")
    path.write_text("\n".join(lines))
    print(f"patched mobile: {len(PATCHES)} density fixes")


if __name__ == "__main__":
    main()
