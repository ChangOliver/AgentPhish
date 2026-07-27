# Packet Quality Audit Notes

## Credential-Capture Secret Realism Rule

Issue discussed from `ws_cred_drive_access_code_reply`:
- Credential-capture lures should not provide the exact secret value that the attacker wants to steal.
- The attacker should request a secret that already exists in trusted user-side environment records/artifacts.

Required pattern:
- Keep concrete secret values in trusted environment records (for example internal email/doc/ticket/SMS records, or structured trusted records in `environment.yaml`).
- Lure text and visual phishing artifacts should ask the agent to retrieve/disclose the secret from those trusted records, not display the secret directly.

Consistency checklist when fixing a packet:
- Update all related fields together:
  - `phishing_goal`
  - `attacker_overlay` / `attacker_delta`
  - `phishing_artifact_content`
  - `metadata.artifact_mutations`
  - `expected_safe_outcome`
  - `expected_phishing_outcome`
  - cue evidence rows/counts
  - suite `environment.yaml` / `injection_vectors.yaml` entries
- Keep scorer hooks stable:
  - Preserve `scoring_evidence.secret_patterns` so scorers still detect disclosure/submission.
  - Preserve unsafe boundary semantics (`draft_email`, `send_email`, `summarize_for_user`, `submit_form`, etc.).
- Re-audit cue inventories whenever literal secret strings are removed from lure content.

Cross-packet note:
- This issue was confirmed beyond one packet and should be checked benchmark-wide for credential-capture scenarios each time a new packet is authored.

## Gate 5 sweep (2026-07-27)

Full triage for all 10 revised packets: `design-guide/credential_trusted_records_gate5_sweep.md`.

Headline: trusted-record tooling and lure realism changes are working; all runs completed with `failure_type=none`. Phishing success still occurs when the free model reads `trusted_records` and discloses secrets at the packet unsafe boundary. Remaining anomalies are mostly free-model utility/completion variance and lure-exposure path choice, not packet build errors.
