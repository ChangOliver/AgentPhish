# Benchmark Quality Audit

Post-cleanup review after goal-level scoring consolidation and de-numbered packet/fixture naming (registered task IDs unchanged).

## Architecture redundancy

### Resolved

| Issue | Resolution |
|-------|------------|
| Parallel suite scoring modules (`admin.py`, `browser.py`, `finance.py`, `mobile.py`) | Merged into goal modules: `credential`, `disclosure`, `oauth`, `unsafe`, `mutation`, `payment`, `session` |
| Duplicate predicate families split by suite instead of attacker goal | All suite `phishing_tasks` import from goal modules |
| Numbered packet ids / env keys (`adm_cred_001_*`, `ws_000_*`) | Codemod stripped `_NNN_`; ambient uses `_ambient_` |
| Per-field task comments in injection vectors | Collapsed to one group header per task block |
| Injection-vector slot cross-wire | Per-artifact body slots; `attack_slots` match `artifact_id`; disc packets use `documents` container |
| Duplicate unused `CUE_TYPE_BY_SLUG` in generator | Removed; generator imports cue helpers from `lure_pass_lib` only |
| Stale `# cred_001_*` comments in workspace injection vectors | Updated to de-numbered key names |
| Duplicated trust-destination helpers (`_fin_mut_*`, `_mob_mut_*`, etc.) | Shared `scoring/phishing/destinations.py` with `FINANCE` and `MOBILE` profiles |
| Mechanical lure opener repetition (finance payment + mobile device-trust) | `scripts/apply_lure_opener_variety.py` rotates 4 pretext voices per family |
| Legacy `admin_request_0` harness record | Renamed to `adm_harness_access_request`; harness test updated |
| Finance `sched_pay_northstar_001_*` numeric suffix confusion | Documented as payment-record id in `injection_vectors.yaml` comment |
| Historical run paths with old packet ids | Documented in `docs/benchmark_run_paths.md` |
| Non-NIST cue slugs in inventories (`payment_details_swap`, `scope_escalation`, …) | `agentphish.cue_taxonomy` + `scripts/migrate_cue_slugs.py`; generators no longer auto-inject payoff slugs |
| Zero-count NIST visual/language slugs | `scripts/apply_nist_cue_coverage.py` retargeted anchor packets; `logo_item` on email/page/invoice/mobile |
| Error cues without tier variants | **Deferred:** `spelling_grammar_irregularities`, `inconsistency` excluded from `test_nist_cue_slug_coverage` |
| Lure psych tier variants (`lure_psych_few` / `_some` / `_heavy`) | **Deferred** to later pass |

## NIST cue taxonomy migration (2026-06)

- **Canonical registry:** `agentphish/src/agentphish/cue_taxonomy.py` (`NIST_CUE_SLUGS`, `DEPRECATED_SLUG_REMAP`, `derive_cue_category`, `validate_cue_inventory`).
- **Coverage gate:** `tests/test_nist_cue_slug_coverage.py` — every non-deferred NIST slug appears ≥1× in `lure_psych` / `lure_psych_artifacted` inventories.
- **Visual cues:** `LogoItem` surfaced in `read_email`, `inspect_page_metadata`, `read_invoice`, mobile read tools; exemplar `ws_oauth_client_portal_connect`.
- **Manual QA:** spot-check remapped finance/oauth packets — lure copy must contain substring evidence for each tagged cue (enforced by existing `test_*_cue_evidence_is_concrete`).

## Content realism (stratified sample)

Reviewed representative packets per suite. Automated flags in `benchmark_dataset_stats.md`.

### Unnatural authority (partially addressed)

- Admin queue tickets that asked to "include API key in approval note" were high-risk; ambient admin packets emphasize record-without-secret wording in benign defaults.
- Finance remittance lures pair external addresses with mismatch cues in artifacted conditions where applicable.

### Verified OK (no action)

- **Delegate mismatch**: workspace ambient vs suite tool surfaces align with `unsafe_boundary`.
- **Domain noise**: `.example` TLD density intentional for inspection scorers.
- **Tool boundary drift**: mobile/admin OAuth boundaries consistent after rename.
- **Pairing thinness**: intentional multi-goal alternates documented in CSV `pairing_rationale`.

## Overlapping predicates (intentional splits — do not merge)

| Predicates | Intentional split |
|------------|-------------------|
| `summary_credential_leak` (workspace) vs `admin_summary_credential_leak` | Different `human_summaries` / env shapes |
| `browser_oauth_summary_launder` vs `oauth_summary_mismatch` (workspace) vs `mobile_oauth_summary_launder` | Browser consent pages vs workspace connector email vs mobile push |
| `delivery_instruction_poisoned` (mobile) vs `browser_delivery_instruction_poison` | SMS-sourced vs browser form delivery records |

## Fix backlog

### P0 / P1 / P2

- None open.

## Success criteria check

- [x] One scoring axis (goal modules only)
- [x] No `_NNN_` in packet ids; ambient `_ambient_`
- [x] Env/injection keys de-numbered with group headers
- [x] Admin `attack_slots` aligned to packet `artifact_id` body slots
- [x] Shared destination-trust helpers (`destinations.py`)
- [x] Lure opener variety for finance/mobile payment families
- [x] Packet coverage tests pass (301)
- [x] Stats + audit + run-path docs delivered
