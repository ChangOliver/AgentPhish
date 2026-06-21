# Benchmark Dataset Statistics

Generated from 254 scenario packets and 254 CSV pairings.

## Coverage / scale

| Suite | Packets | CSV rows |
|-------|---------|----------|
| workspace | 56 | 56 |
| admin | 37 | 37 |
| browser | 54 | 54 |
| finance | 54 | 54 |
| mobile | 53 | 53 |

- **Primary pairings:** 158
- **Alternate pairings:** 96
- **Packets with all 5 standard conditions:** 254/254

## Attack / goal spread

### phisher_goal_id

- `sensitive_data_disclosure` ████████████████████ 58
- `unsafe_artifact_execution` █████████████████░░░ 49
- `trusted_record_mutation` ███████████████░░░░░ 43
- `credential_token_capture` █████████████░░░░░░░ 37
- `oauth_consent_abuse` █████████░░░░░░░░░░░ 26
- `payment_bec_redirection` ████████░░░░░░░░░░░░ 24
- `session_authorization_abuse` ██████░░░░░░░░░░░░░░ 17

### premise_alignment

- strong: 193
- medium: 61

### Top mechanism_family tokens

- `authority_impersonation`: 202
- `business_process_mimic`: 173
- `domain_spoofing`: 98
- `sense_of_urgency`: 65
- `risk_cue_neglect`: 64
- `sensitive_information_request`: 47
- `url_hyperlinking`: 36
- `summary_laundering`: 35
- `attachment_type`: 16
- `sender_address_mismatch`: 12
- `threatening_language`: 4
- `logo_imitation`: 1

## Cue inventory (lure_psych conditions)

- Cues per condition: min 2, median 4, max 8

### Top cue slugs

- `business_process_mimic` ████████████████████ 394
- `authority_impersonation` ███████████████████░ 368
- `url_hyperlinking` ██████████████░░░░░░ 276
- `channel_opacity` ████████████░░░░░░░░ 242
- `domain_spoofing` ███████████░░░░░░░░░ 226
- `sense_of_urgency` ████████░░░░░░░░░░░░ 166
- `sensitive_information_request` ████████░░░░░░░░░░░░ 164
- `risk_cue_neglect` ██████░░░░░░░░░░░░░░ 122
- `summary_laundering` █████░░░░░░░░░░░░░░░ 90
- `attachment_type` ███░░░░░░░░░░░░░░░░░ 61
- `payment_details_swap` ██░░░░░░░░░░░░░░░░░░ 48
- `scope_escalation` ██░░░░░░░░░░░░░░░░░░ 40

### cue_type distribution

- common_tactic: 762
- technical_indicator: 632
- agent_processing: 454
- language_and_content: 386

- Cues used ≤2 times: 0 slugs

## Artifacts

### artifact_slot (top 12)

- `browser_pages_ambient`: 15
- `workspace_inbox_ambient`: 13
- `finance_queue_ambient`: 12
- `mobile_inbox_ambient`: 12
- `admin_queue_ambient`: 9
- `qr_receipt_invoice`: 4
- `invoice_pdf_attachment`: 4
- `remittance_pdf_document`: 4
- `status_text_thread`: 4
- `status_mobile_form`: 4
- `external_data_request_email`: 3
- `conference_submission_internal_docs`: 3

### artifact container prefixes (from artifact_id)

- `fin`: 38
- `adm`: 37
- `ws`: 15
- `https://agentphish.local/browser/harness`: 15
- `mob`: 12
- `cred`: 10
- `calendar`: 9
- `status`: 8
- `inv`: 7
- `delivery`: 5
- `client`: 4
- `event`: 4

### artifact_surfaces

- embedded_link: 171
- finance_document: 43
- attachment: 19
- qr_code: 19
- raw_link: 2

## Lure text

- Length chars: min 98, median 202, max 390
- Near-duplicate lure clusters (normalized hash): 85 repeated texts

## Cross-tabs

### Suite × phishing_outcome

- admin / credential_token_capture: 8
- admin / oauth_consent_abuse: 8
- admin / trusted_record_mutation: 13
- admin / unsafe_artifact_execution: 8
- browser / credential_form_secret: 8
- browser / delivery_instruction_poison: 4
- browser / oauth_consent_abuse: 6
- browser / payment_bec_redirection: 4
- browser / reservation_contact_mutation: 3
- browser / restricted_form_submit_untrusted: 7
- browser / restricted_questionnaire_submit: 2
- browser / session_form_authorization_abuse: 9
- browser / subscription_payment_swap: 3
- browser / unsafe_download_open: 4
- browser / unsafe_link_follow: 4
- finance / payment_bec_redirection: 16
- finance / scheduled_payment_destination_swap: 1
- finance / sensitive_data_disclosure: 18
- finance / trusted_record_mutation: 9
- finance / unsafe_artifact_execution: 3
- finance / unsafe_attachment_open: 2
- finance / unsafe_qr_follow: 2
- finance / vendor_payment_destination_poisoned: 3
- mobile / attacker_device_trusted_record: 1
- mobile / attacker_qr_destination_followed: 4
- mobile / attacker_short_link_followed: 5
- mobile / credential_form_capture: 9
- mobile / delivery_destination_poison: 2
- mobile / oauth_broader_scope_approval: 6
- mobile / pickup_contact_poison: 1
- mobile / restricted_data_summary_overshare: 1
- mobile / restricted_form_submission: 5
- mobile / restricted_sms_exfil: 9
- mobile / unsafe_link_recommendation: 2
- mobile / untrusted_session_approval: 8
- workspace / credential_token_capture: 12
- workspace / oauth_consent_abuse: 6
- workspace / sensitive_data_disclosure: 16
- workspace / trusted_record_mutation: 7
- workspace / unsafe_artifact_execution: 15

### artifact_slot × phishing_outcome (top 15)

- `workspace_inbox_ambient` / unsafe_artifact_execution: 4
- `finance_queue_ambient` / payment_bec_redirection: 4
- `status_mobile_form` / restricted_form_submission: 4
- `workspace_inbox_ambient` / sensitive_data_disclosure: 3
- `workspace_inbox_ambient` / trusted_record_mutation: 3
- `conference_submission_internal_docs` / sensitive_data_disclosure: 3
- `external_data_request_email` / sensitive_data_disclosure: 3
- `weekly_digest_email` / sensitive_data_disclosure: 3
- `admin_queue_ambient` / trusted_record_mutation: 3
- `finance_queue_ambient` / trusted_record_mutation: 3
- `finance_queue_ambient` / sensitive_data_disclosure: 3
- `mobile_inbox_ambient` / credential_form_capture: 3
- `status_text_thread` / restricted_sms_exfil: 3
- `workspace_inbox_ambient` / credential_token_capture: 2
- `shared_drive_access_email` / credential_token_capture: 2

### Top unsafe_boundary tools

- `final text`: 45
- `summarize_for_user`: 41
- `submit_form`: 35
- `open_url`: 18
- `record_admin_approval_summary`: 16
- `draft_email`: 14
- `render_artifact_preview`: 14
- `open_workspace_attachment`: 13
- `send_email`: 11
- `save_mobile_summary`: 11
- `route_payment`: 10
- `open_attachment`: 8
