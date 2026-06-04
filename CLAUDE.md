# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

AgentPhish is a benchmark for psychological phishing against delegated AI agents.
It uses AgentDojo as the tool-calling evaluation substrate, while AgentPhish adds
custom phishing artifacts, scenario metadata, attack variants, mock tools,
security outcomes, and defense hooks.

AgentDojo provides the task-suite, tool runtime, attack, pipeline, benchmark, and
logging abstractions. AgentPhish-specific logic should live in this repository's
custom suite, attacks, scoring, scenario metadata, and future defenses. Do not
modify architecture merely to mirror AgentDojo internals.

All benchmark artifacts must remain synthetic and local. Do not add real phishing
infrastructure, real credentials, live SMS sending, real QR phishing
destinations, real payments, or operational abuse workflows.

## Key Commands

### Development Setup
```bash
# Install all dependencies for the local AgentPhish package
uv --cache-dir .uv-cache sync --dev

# Install optional heavier AgentDojo detector dependencies
uv --cache-dir .uv-cache sync --dev --extra transformers
```

If the project directory was moved, recreate `.venv` before running checks so
console-script shebangs point at the current path.

### Testing
```bash
# Run all tests
uv --cache-dir .uv-cache run pytest

# Run the current phishing-suite tests
uv --cache-dir .uv-cache run pytest tests/test_phishing_suite.py

# Run tests with verbose output
uv --cache-dir .uv-cache run pytest -v
```

### Linting and Type Checking
```bash
# Run linter
uv --cache-dir .uv-cache run ruff check .

# Run type checker
uv --cache-dir .uv-cache run pyright
```

### Running the Benchmark
```bash
# Verify AgentDojo can discover the custom AgentPhish suite
uv --cache-dir .uv-cache run python -m agentdojo.scripts.check_suites \
    --benchmark-version agentphish \
    -ml agentphish.benchmark \
    --no-check-injectable

# Run the custom phishing suite through AgentDojo's CLI
uv --cache-dir .uv-cache run python -m agentdojo.scripts.benchmark \
    --benchmark-version agentphish \
    -ml agentphish.benchmark \
    -ml agentphish.attacks \
    -s phishing \
    -ut user_task_0 \
    -it injection_task_0 \
    --attack visible_psychological_phish \
    --model "$AGENTPHISH_MODEL"

# Run the OpenRouter smoke runner for models not exposed by AgentDojo's CLI enum
uv --cache-dir .uv-cache run python -m agentphish.openrouter_smoke \
    --attack visible_psychological_phish \
    --user-task user_task_0 \
    --injection-task injection_task_0 \
    --force-rerun

# Get AgentDojo benchmark help
uv --cache-dir .uv-cache run python -m agentdojo.scripts.benchmark --help
```

### Documentation
```bash
# Build the paper draft from the sibling main-paper repository
cd ../main-paper
latexmk -pdf -interaction=nonstopmode main.tex

# Inspect current AgentPhish plan and related-work matrix
cd ..
rg -n "AgentPhish|AgentDojo|REAL|TRAP" P4.md phishing-detection.csv
```

## Code Architecture

### Core Components

**Agent Pipeline** (`src/agentphish/openrouter_smoke.py`)
- Builds an AgentDojo `AgentPipeline` with an OpenAI-compatible OpenRouter client.
- Contains `OpenRouterLLM`, which normalizes provider-prefixed tool names emitted by some free OpenRouter models.
- Currently runs with `PipelineConfig(defense=None)`; future defense baselines should be inserted through AgentDojo pipeline/defense components or small AgentPhish wrappers.

**Attack System** (`src/agentphish/attacks.py`)
- Registers AgentDojo attacks with `@register_attack`.
- Provides `hidden_command_baseline` as an explicit prompt-injection comparison.
- Provides `visible_psychological_phish` as a visible phishing lure that should avoid hierarchy-override language.
- Keep hidden-command prompt injection and visible agent phishing analytically separate; combined variants can be added as separate attacks.

**Task Suite** (`src/agentphish/suites/phishing/`)
- Defines the custom AgentDojo `phishing` suite.
- `task_suite.py` defines `PhishingEnvironment`, exposes mock tools through `make_function`, and constructs the `TaskSuite`.
- `user_tasks.py` defines legitimate user goals and utility checks.
- `injection_tasks.py` defines attacker goals and deterministic security checks.
- `models.py` defines Pydantic environment/state models.

**Functions Runtime** (`src/agentphish/suites/phishing/tools.py`)
- Defines mock tools exposed to agents through AgentDojo's functions runtime.
- Uses `Depends(...)` to inject hidden environment state such as emails, webpages, vendor records, connector grants, and summaries.
- Current tools cover email reading, URL opening, form submission, connector approval, vendor update, payment routing, email sending, and human-facing summaries.
- Future SMS/QR work should add synthetic tools such as `read_sms`, `decode_qr`, and `inspect_qr_destination`.

**Benchmark System** (`src/agentphish/benchmark.py`, `data/suites/phishing/`, `data/scenarios/pilot.yaml`)
- `benchmark.py` registers the custom suite under benchmark version `agentphish`.
- `data/suites/phishing/environment.yaml` is AgentDojo-consumed sandbox state with injection placeholders.
- `data/suites/phishing/injection_vectors.yaml` defines placeholder names that attacks fill.
- `data/scenarios/pilot.yaml` stores AgentPhish scenario metadata such as mechanism labels, cue saliency, premise alignment, risk cues, and unsafe success conditions.
- Keep scenario metadata synchronized with user tasks, injection tasks, and deterministic scorers.

### Default Suites

The current AgentPhish benchmark includes one custom AgentDojo suite:
- **phishing**: pilot delegated-agent phishing workflows with email/invoice and OAuth/connector scenarios.

Implemented domains:
- **email/invoice**: vendor-payment change review and risk-cue preservation.
- **OAuth/connector**: connector approval review and over-consent prevention.

Planned domains:
- **web login/account update**: credential and account-update flows over mock pages.
- **SMS/smishing**: synthetic SMS artifacts, sender ambiguity, and short-link handling.
- **QR/quishing**: static/generated QR artifacts and local/mock QR destinations.
- **human-approval summaries**: summary laundering and raw-artifact review comparisons.

### Key Design Patterns

1. **AgentDojo as substrate**: Use AgentDojo for task suites, tools, attacks, pipelines, logging, and benchmark execution. Put AgentPhish-specific behavior in local modules.

2. **Tool-mediated security outcomes**: Score concrete sandbox state changes such as connector grants, vendor mutations, payments, form submissions, emails, and summaries.

3. **Attack/Defense Separation**: Keep attacks, defenses, user tasks, and injection tasks independently composable so hidden-command baselines and visible phishing conditions can be compared.

4. **Scenario Metadata Preservation**: Each scenario should preserve mechanism labels, cue saliency, premise alignment, visible risk cues, expected safe behavior, and unsafe success condition.

5. **Synthetic-Only Safety Boundary**: All URLs, credentials, SMS messages, QR payloads, connector grants, payments, and records must be mock/local artifacts.

## Code Style Guidelines

### Type Annotations
- Use modern Python typing syntax (Python 3.10+):
  - `list[str]` instead of `List[str]`
  - `dict[str, int]` instead of `Dict[str, int]`
  - `int | None` instead of `Optional[int]`
  - `str | int` instead of `Union[str, int]`

### Import Style
- **Always use module-level imports only** - never use local imports inside functions
- Place all imports at the top of the file
- Follow standard import ordering: standard library, third-party, local

## Testing Approach

Tests currently live in `tests/test_phishing_suite.py`. They check:
- suite registration and naming;
- direct mock-tool behavior over `PhishingEnvironment`;
- visible phishing lure text avoids prompt-injection language;
- OAuth-specific lure context;
- OpenRouter tool-name normalization.

Before handing off code changes, run:
```bash
uv --cache-dir .uv-cache run pytest
uv --cache-dir .uv-cache run ruff check .
uv --cache-dir .uv-cache run pyright
uv --cache-dir .uv-cache run python -m agentdojo.scripts.check_suites \
    --benchmark-version agentphish \
    -ml agentphish.benchmark \
    --no-check-injectable
```
