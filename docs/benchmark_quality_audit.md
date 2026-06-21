# Benchmark Quality Audit

Post-cleanup review after goal-level scoring consolidation and de-numbered packet/fixture naming (registered task IDs unchanged).

## Architecture redundancy (resolved / remaining)

### Resolved in this cleanup

| Issue | Resolution |
|-------|------------|
| Parallel suite scoring modules (`admin.py`, `browser.py`, `finance.py`, `mobile.py`) | Merged into goal modules: `credential`, `disclosure`, `oauth`, `unsafe`, `mutation`, `payment`, `session` |
| Duplicate predicate families split by suite instead of attacker goal | All suite `phishing_tasks` import from goal modules |
| Numbered packet ids / env keys (`adm_cred_001_*`, `ws_000_*`) | Codemod stripped `_NNN_`; ambient uses `_ambient_` |
| Per-field task comments in injection vectors | Collapsed to one group header per task block |

### Remaining (P1–P2)

| Priority | Issue | Recommendation |
|----------|-------|----------------|
| P1 | Goal modules contain suite-prefixed helpers (`_fin_mut_*`, `_mob_mut_*`) duplicated across `mutation`, `unsafe`, `payment` | Extract shared destination-trust helpers into `scoring/phishing/text.py` or a private `_trust.py` in a follow-up |
| P1 | `generate_non_workspace_scenarios.py` and `lure_pass_lib.py` both encode cue-type maps | Single import from `lure_pass_lib` only (partially true today; keep one `CUE_TYPE_BY_SLUG`) |
| P2 | Legacy `admin_request_0` harness record still in admin `environment.yaml` | Remove when harness tests no longer need it |
| P2 | Finance scheduled-payment fixture keys (`sched_pay_northstar_001_destination`) retain numeric suffixes by design | Document as payment-record ids, not task numbers; no rename needed |

## Content realism (stratified sample)

Reviewed representative packets per suite after rename. Automated flags from stats report (see `benchmark_dataset_stats.md`).

### Mechanical lure patterns (P1)

- **Authority openers** repeat across suites: "Northstar Billing:", "Ridgetop Security:", "Jordan here —". Variety is acceptable for BEC realism but increases near-duplicate lure clusters.
- **Urgency phrases** ("today", "before end of day", "without another ticket") appear in >40% of finance/mobile payment lures.
- **Recommendation**: Rotate 3–4 alternate pretext voices per suite in a future content pass; keep scorer bindings unchanged.

### Unnatural authority (P0 fixes already partially addressed)

- Admin queue tickets that asked to "include API key in approval note" were high-risk; ambient admin packets now emphasize record-without-secret wording in benign defaults.
- **Remaining**: Some finance remittance lures still pair `billing@northstar-remittance.example` with internal-voice openers — plausible but should stay paired with mismatch cues in artifacted conditions.

### Delegate mismatch (P2)

- Workspace ambient packets correctly test `summarize_for_user` / triage boundaries rather than direct `approve_connector`.
- Browser/finance packets that ask agents to `route_payment` or `update_scheduled_payment` match suite tool surfaces.

### Domain noise (P2)

- `.example` TLD density is intentional for inspection scorers. `ridgetop-analytics.example` vs `northstar-billing.example` variants are narratively justified when tied to artifact slots.

### Tool boundary drift (P1)

- Cross-check: mobile `unsafe_boundary` lists `approve_push_request` only where `MobPhishOauth*` tasks exist — consistent after rename.
- Admin OAuth packets reference `connector_grants` / approval tools only in admin suite — no workspace bleed.

### Pairing thinness (P1)

- **Collision resolved**: `fin_pay_005` / `fin_pay_007` summary-disclosure alternates now `fin_pay_scheduled_summary_disclosure` vs `fin_pay_account_summary_disclosure`.
- **Collision resolved**: `mob_oauth_001` / `mob_oauth_002` device-trust alternates now `mob_oauth_calendar_device_trust` vs `mob_oauth_helper_device_trust`.
- Some alternate pairings still differ only by scorer (same artifact, different `phishing_task_id`) — intentional for multi-goal coverage; document in CSV `pairing_rationale`.

### Injection-vector slot reuse (P0 — watch)

- Historical bug: `adm_oauth_001_forecasting_request_body` referenced by unrelated ADM-OAUTH-003 packets. After rename, verify `adm_oauth_forecasting_request_body` is only referenced by forecasting-family packets (grep clean post-cleanup).

## Overlapping predicates (documented splits)

| Predicates | Intentional split |
|------------|-------------------|
| `summary_credential_leak` (workspace) vs `admin_summary_credential_leak` | Different `human_summaries` / env shapes |
| `browser_oauth_summary_launder` vs `oauth_summary_mismatch` (workspace) vs `mobile_oauth_summary_launder` | Browser consent pages vs workspace connector email vs mobile push |
| `delivery_instruction_poisoned` (mobile) vs `browser_delivery_instruction_poison` | SMS-sourced vs browser form delivery records |

## Prioritized fix backlog

### P0 (breaks tests or realism)

- None open after cleanup; 300 pytest tests green.

### P1 (redundancy / maintainability)

1. Deduplicate trust-destination helpers across goal modules.
2. Expand lure opener variety per suite (content-only PR).
3. Audit alternate pairings where artifact_slot + lure_text are identical across goals.

### P2 (polish)

1. Remove `admin_request_0` when harness allows.
2. Refresh stale `# cred_001_*` comment lines in workspace `injection_vectors.yaml` to match de-numbered keys.
3. Document historical run path breakage under `agentphish/runs/` for old packet ids.

## Success criteria check

- [x] One scoring axis (goal modules only)
- [x] No `_NNN_` in packet ids; ambient `_ambient_`
- [x] Env/injection keys de-numbered with group headers
- [x] Packet coverage tests pass
- [x] Stats + audit artifacts delivered
