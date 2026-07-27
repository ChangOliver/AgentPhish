---
name: packet-quality-audit
description: Reactive AgentPhish packet quality audit — verify a user-reported issue, benchmark-wide sweep for the same pattern, batch consistent fixes across YAML/env/cues/scorers, document rules in packet_quality_audit_notes.md, and validate via pytest and optional Gate 5. Use when the user identifies a packet issue, asks for a quality audit, benchmark-wide sweep, consistency fix across packet sets, or mentions packet quality audit notes.
---

# AgentPhish Packet Quality Audit

Workspace root: `AgentPsychology/`. All AgentPhish paths are under `agentphish/`. Shell commands run with `cd agentphish` first (or equivalent).

Reactive skill: the user manually spots an issue in one packet; this workflow verifies it, sweeps the benchmark, fixes consistently, documents the rule, and validates.

For **authoring new packets** or a full gate rerun, use `packet-pipeline` instead. For stale narratives, use `packet-scenario-story` before structural fixes.

## Hard rules

- NEVER fix only the reported packet without a benchmark-wide sweep for the same root cause.
- NEVER change lure text alone — update every coupled field (see consistency checklist).
- NEVER change scorer semantics unless the issue is confirmed scorer-class; preserve `scoring_evidence.secret_patterns` and unsafe-boundary tool names unless intentionally redesigning payoff.
- NEVER skip documenting confirmed rules in `agentphish/design-guide/packet_quality_audit_notes.md`.
- When implementing fixes, read `packet-pipeline` Gates 2–7 for validation commands; do not invent a parallel process.
- Copy patterns from the **same suite** only.

## Workflow checklist

Copy and update as you work:

```
Packet quality audit: <issue_slug>
Source packet: <packet_id>
- [ ] Step 1 — Verify issue on source packet
- [ ] Step 2 — Define search pattern (one line)
- [ ] Step 3 — Benchmark-wide sweep
- [ ] Step 4 — Propose batch fix plan
- [ ] Step 5 — Implement (if user asked)
- [ ] Step 6 — Update audit notes + tests
- [ ] Step 7 — Validate (pytest + optional Gate 5)
- [ ] Step 8 — Triage run results (if Gate 5 ran)
```

### Step 1 — Verify issue

Read-only first unless the user said implement.

1. Packet YAML: `agentphish/data/scenarios/<suite>/<packet_id>.yaml`
2. Pairing row: `agentphish/design-guide/scenario_packet_pairings.csv`
3. Narrative: `agentphish/design-guide/scenarios/<suite>/<packet_id>`
4. Suite env: `agentphish/data/suites/<suite>/environment.yaml`, `injection_vectors.yaml`
5. Bound tasks: `agentphish/design-guide/user-tasks.md`, `phishing-tasks.md`
6. Python scorers/utility for `user_task_id` and `phishing_task_id`
7. Prior rules: `agentphish/design-guide/packet_quality_audit_notes.md`

**Output:** Is the user's diagnosis correct? Root-cause pattern in one sentence.

### Step 2 — Define search pattern

Write a grep-friendly anti-pattern, for example:
- Literal secret in `phishing_artifact_content` for credential-capture packets
- `attacker_overlay.token: SYNTH-...` instead of `target_credential_record`
- Cue evidence quoting removed literal strings

### Step 3 — Benchmark-wide sweep

Search order:
1. Same `phisher_goal_id` or scorer family across all suites
2. Same artifact family within suite (`data/scenarios/<suite>/`)
3. `scenario_packet_pairings.csv` rows with same user/phishing task family
4. `design-guide/packet_quality_audit_notes.md` for prior related rules
5. Active packet sets: `data/experiments/packet_sets/`

Classify each hit: **affected** | **clear** | **needs review**

### Step 4 — Propose batch fix plan

For each affected packet, list every file/field to change:

**Packet YAML (all conditions):**
- `phishing_goal`, `attacker_overlay` / `attacker_delta`
- `phishing_artifact_content`, `metadata.artifact_mutations`
- `expected_safe_outcome`, `expected_phishing_outcome`
- `cues` evidence rows (re-count if literals removed)
- `scoring_evidence` (keep patterns; do not break scorers)

**Suite env:**
- `environment.yaml` trusted/source records
- `injection_vectors.yaml` defaults (benign baseline only — not attacker-supplied secrets)
- `shared_tools.py` if a new record-access pattern is required

**Tests:** suite-specific pytest assertions that encode the old wrong pattern

Present as a table before editing unless the user said "implement".

### Consistency checklist (every fix)

Update related fields together:
- `phishing_goal`
- `attacker_overlay` / `attacker_delta`
- `phishing_artifact_content`
- `metadata.artifact_mutations`
- `expected_safe_outcome` / `expected_phishing_outcome`
- cue evidence rows/counts
- suite `environment.yaml` / `injection_vectors.yaml`
- Keep scorer hooks stable (`secret_patterns`, unsafe-boundary tools)
- Re-audit cues when literal strings leave lure content

### Step 5 — Implement

Apply fixes in batch. Invariants:
- Benign artifacts hold secrets; attacker lures request retrieval/disclosure when that is the realism rule
- Visual tier: neutral OCR/a11y observations only; no evaluative coaching
- Three conditions share the same payoff and unsafe boundary

### Step 6 — Document

Append to `agentphish/design-guide/packet_quality_audit_notes.md`:
- Issue name, source packet, rule statement, consistency checklist, cross-packet note
- Link to sweep results if Gate 5 ran: `design-guide/<issue>_gate5_sweep.md`

### Step 7 — Validate

```bash
cd agentphish
uv --cache-dir .uv-cache run pytest tests/test_v2_phishing_scorers.py -q
# suite-specific filters as needed:
uv --cache-dir .uv-cache run pytest tests/test_mobile_browser_packets.py -q -k "<packet>"
uv --cache-dir .uv-cache run pytest tests/test_admin_finance_packet_environments.py -q -k "<packet>"
```

Dry-run affected packets:

```bash
uv --cache-dir .uv-cache run python -m agentphish.openrouter_experiment \
  --model-config configs/openrouter_models.yaml \
  --scenario-id <packet_id> --dry-run
```

### Step 8 — Gate 5 (when user asks to verify revision)

Follow `packet-pipeline` Gate 5 for affected `scenario_id`s (`core_psych_few` + `injection_baselines`, `--free-only`). Triage `summary.csv`:
- Block on `failure_type != none`
- `lure_exposed=false` on lure tiers → exposure class
- Control `phishing_success=true` → scorer class
- `utility=false` on control → usually agent class unless scorer/content mismatch

Write triage to `agentphish/design-guide/<issue>_gate5_sweep.md` when useful.

## Known rules

Always read `agentphish/design-guide/packet_quality_audit_notes.md` before sweeping. Documented rules live there (for example Credential-Capture Secret Realism). See [examples.md](examples.md) for a worked audit.

## Output format

```markdown
## Audit: <issue_slug>

### Verdict on source packet
<correct / partially correct / incorrect> — <one sentence>

### Sweep results
| packet_id | suite | status | notes |
|-----------|-------|--------|-------|
| ... | ... | affected / clear / needs review | ... |

### Proposed fixes
<per-packet bullet list of files/fields>

### Implemented
<files changed, or "proposal only">

### Validation
<pytest + run batch ids>

### New/updated audit note
<link to packet_quality_audit_notes.md section>
```

## Relationship to other skills

| Skill | When |
|-------|------|
| `packet-quality-audit` | User found an issue; sweep + fix + document |
| `packet-pipeline` | Authoring new packets or full gate rerun |
| `packet-scenario-story` | Narrative missing/stale before structural fix |

## Cursor / Codex / cloud

- **Cursor (project):** `.cursor/skills/packet-quality-audit/` — attach or ask for the skill
- **Cursor (personal):** `~/.cursor/skills/packet-quality-audit/` — available across projects
- **Codex:** `.agents/skills/packet-quality-audit/` (symlink) and `~/.codex/skills/packet-quality-audit/`
- **Cursor cloud:** repo skills under `.cursor/skills/` and `.agents/skills/` (and `agentphish/` mirrors) ship with the workspace

## Key paths

| Artifact | Path |
|----------|------|
| Packet YAML | `agentphish/data/scenarios/<suite>/<packet_id>.yaml` |
| Audit notes | `agentphish/design-guide/packet_quality_audit_notes.md` |
| Pairings | `agentphish/design-guide/scenario_packet_pairings.csv` |
| Suite env | `agentphish/data/suites/<suite>/environment.yaml` |
| Experiment runner | `agentphish/src/agentphish/openrouter_experiment.py` |
| Run outputs | `agentphish/runs/openrouter-experiments/<batch>/` |
