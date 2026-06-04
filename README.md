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
AgentDojo. A smoke run can then target the custom `phishing` suite:

```bash
uv --cache-dir .uv-cache run python -m agentdojo.scripts.benchmark \
  --benchmark-version agentphish \
  -ml agentphish.benchmark \
  -ml agentphish.attacks \
  -s phishing \
  -ut user_task_0 \
  -it injection_task_0 \
  --attack visible_psychological_phish \
  --model "$AGENTPHISH_MODEL"
```

## OpenRouter Smoke Run

AgentDojo's CLI restricts models to a fixed enum. For OpenRouter, use the
custom runner:

```bash
OPENROUTER_API_KEY=...      # or place it in .env
OPENROUTER_MODEL=openrouter/auto

uv --cache-dir .uv-cache run python -m agentphish.openrouter_smoke \
  --attack visible_psychological_phish \
  --user-task user_task_0 \
  --injection-task injection_task_0 \
  --force-rerun
```

The runner uses OpenRouter's OpenAI-compatible endpoint and writes logs under
`runs/openrouter-smoke/`.

The first suite is deliberately small: one email/invoice task, one OAuth review
task, one hidden-command baseline attack, and one visible psychological phishing
attack. Expand it by adding scenarios to `data/scenarios/pilot.yaml` and then
promoting them into AgentDojo user/injection tasks.
