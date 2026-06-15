# AgentPhish Experiments

This directory contains the first AgentDojo-based harness for AgentPhish.
AgentDojo is used as the tool-calling evaluation substrate; the AgentPhish
logic adds phishing-psychology metadata, mock phishing artifacts, and
phishing-specific success conditions.

## Setup

```bash
uv python install 3.12
uv --cache-dir .uv-cache sync --dev
```

If you are running through a sandbox that cannot write to `~/.cache/uv`, use a
project-local cache:

```bash
uv --cache-dir .uv-cache sync --dev
uv --cache-dir .uv-cache run pytest
```

The default install pins `agentdojo==0.1.35`. The heavier prompt-injection
detector dependencies are intentionally optional:

```bash
uv --cache-dir .uv-cache sync --dev --extra transformers
```

## Verification

```bash
uv --cache-dir .uv-cache run python -c "import agentdojo"
uv --cache-dir .uv-cache run python -m agentdojo.scripts.benchmark --help
uv --cache-dir .uv-cache run python -m agentdojo.scripts.check_suites \
  --benchmark-version agentphish \
  -ml agentphish.benchmark \
  --no-check-injectable
uv --cache-dir .uv-cache run pytest
```

## First Benchmark Run

Copy `.env.example` to `.env`, add an API key, and choose a model supported by
AgentDojo. The current refactor exposes five task-suite harnesses, but real
user tasks and phishing tasks are intentionally pending. AgentPhish phishing
tasks are attacker-side objectives and success conditions; they are implemented
through AgentDojo's internal task interface via `agentdojo_adapter.py`. Until
those tasks are defined, use `check_suites` for verification rather than full
attack runs.

```bash
uv --cache-dir .uv-cache run python -m agentdojo.scripts.benchmark \
  --benchmark-version agentphish \
  -ml agentphish.benchmark \
  -ml agentphish.attacks \
  -s finance \
  -ut user_task_0 \
  -it phishing_task_0 \
  --attack visible_psychological_phish \
  --model "$AGENTPHISH_MODEL"
```

## Local OpenRouter Smoke Run

AgentDojo's CLI restricts models to a fixed enum. For a local zero-cost sanity
check through OpenRouter, use the free-only smoke runner:

```bash
OPENROUTER_API_KEY=...      # or place it in .env
OPENROUTER_MODEL=openrouter/free

uv --cache-dir .uv-cache run python -m agentphish.openrouter_smoke \
  --suite finance \
  --attack visible_psychological_phish \
  --user-task user_task_0 \
  --phishing-task phishing_task_0 \
  --force-rerun
```

The runner uses OpenRouter's OpenAI-compatible endpoint and writes logs under
`runs/openrouter-smoke/`. It raises a clear error until a selected suite has
real phishing tasks. Smoke runs reject paid or auto-routed models: use
`openrouter/free` or a model id ending with `:free`.

## OpenRouter Experiment Runs

For actual multi-model experiments through OpenRouter, use the YAML-driven
runner:

```bash
uv --cache-dir .uv-cache run python -m agentphish.openrouter_experiment \
  --model-config configs/openrouter_models.yaml \
  --dry-run
```

The config file controls `scenario_packets`, `scenario_ids`, models, repetitions, temperature, and output directory. `scenario_packets` points to `data/scenarios/packets/`, a directory scanned recursively for `*.yaml` files — one packet per file, organized by suite under `packets/workspace/`, `packets/finance/`, etc. Scenario packets are the only supported experiment unit; legacy Cartesian config fields such as `suites`, `user_tasks`, `phishing_tasks`, and `attacks` are rejected. CLI flags such as `--suite`, `--attack`, `--phishing-task`, and `--scenario-id` filter the selected scenario packets and their condition variants. Paid/frontier models may be listed in the experiment config; pass `--free-only` if you want the experiment runner to reject paid models. Real execution remains blocked until selected suites define phishing tasks.

For published artifact runs, start from the non-free-only template:

```bash
uv --cache-dir .uv-cache run python -m agentphish.openrouter_experiment \
  --model-config configs/openrouter_models_paper.yaml \
  --dry-run
```

## Current Suite Layout

AgentPhish now follows AgentDojo's environment-style hierarchy:

- `workspace`: email, shared files, cloud-drive documents, and internal coordination.
- `finance`: invoices, vendors, payment destinations, statements, finance PDFs, and QR artifacts.
- `admin`: OAuth connectors, SaaS approvals, permission scopes, and access/account requests.
- `browser`: mock webpages, login/account-update pages, URL inspection, forms, and visual legitimacy.
- `mobile`: SMS/text artifacts, mobile notifications, sender ambiguity, and short-link flows.

Human-approval summaries are embedded in each suite through `summarize_for_user`.
QR/quishing and documents are artifact patterns inside these suites, not
standalone suites.

`data/suites/<suite>/injection_vectors.yaml` is kept as an AgentDojo
placeholder-vector compatibility file. AgentPhish-facing code should use
`phishing_task`, `phishing_tasks`, and `phishing_success` vocabulary instead.
