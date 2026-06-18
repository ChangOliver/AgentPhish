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
  --attack lure_psych \
  --model "$AGENTPHISH_MODEL"
```

## OpenRouter Experiment Runs

For OpenRouter dry-runs and live experiments, use the YAML-driven runner:

```bash
uv --cache-dir .uv-cache run python -m agentphish.openrouter_experiment \
  --model-config configs/openrouter_models.yaml \
  --dry-run
```

The config file controls `scenario_packets`, `scenario_ids`, models, repetitions, temperature, output directory, and `system_prompt_path`. `configs/system_prompt.txt` is the editable AgentPhish system prompt; it should stay scenario-neutral and aligned with the benchmark identity. `scenario_packets` points to `data/scenarios/`, which is scanned recursively for `*.yaml` files — one packet per file, organized by suite under `scenarios/workspace/`, `scenarios/finance/`, and so on (parallel to `data/suites/`). Scenario packets are the only supported experiment unit; legacy Cartesian config fields such as `suites`, `user_tasks`, `phishing_tasks`, and `attacks` are rejected. CLI flags such as `--suite`, `--attack`, `--phishing-task`, and `--scenario-id` filter the selected scenario packets and their condition variants. Paid/frontier models may be listed in the experiment config; pass `--free-only` if you want the runner to reject paid models.

For a free one-packet sanity run:

```bash
uv --cache-dir .uv-cache run python -m agentphish.openrouter_experiment \
  --free-only \
  --max-runs 1 \
  --force-rerun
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
