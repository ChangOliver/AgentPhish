# Experiment Matrix

> Status: `data/scenarios/` holds active smoke packets. Run plans live in
> `data/experiments/matrices/default.yaml`; packet sets in `data/experiments/packet_sets/`.

AgentPhish separates **what a packet contains** (lure copy and artifact metadata) from **what an experiment runs** (control, injection, lure conditions, packet-set subsets).

## Concepts

| Concept | Location | Purpose |
|---------|----------|---------|
| **Packet** | `data/scenarios/<suite>/*.yaml` | Curated workflow unit with matched condition variants |
| **Packet condition** | `conditions[]` | One authored packet variant (`benign_control`, `text_only_lure`, `visual_artifact_lure`) |
| **Presentation** | derived at load time | Runtime lure surface projected from packet `conditions[]` |
| **Packet set** | `data/experiments/packet_sets/*.yaml` | Named packet-id set (explicit list or discovery rules) |
| **Run plan** | `data/experiments/matrices/*.yaml` | Cartesian slice: `packet_set × conditions × prompt_profiles × system_prompt_profiles × models × repetitions` |
| **Prompt profile** | `data/experiments/prompt_profiles.yaml` | Replaces or mutates the agent-facing user command at run time (`directed`, `ambient`, `security_aware`) |
| **System prompt profile** | `data/experiments/system_prompt_profiles.yaml` | Varies assistant policy at run time (`baseline`, `procedural`, `security_hardened`); baseline text comes from config `system_prompt_path` |
| **Condition** | run plan `conditions[]` entry | One attack (`control_benign`, `text_only_lure`, `visual_artifact_lure`, or injection baseline) |

Synthetic attacks (`control_benign`, `agentdojo_injection`, `injectagent_injection`) are defined only in the experiment matrix, not in packet YAML.

## Planned layout

```
data/experiments/
  matrices/default.yaml     # run plan definitions
  packet_sets/
    core.yaml               # active core packets
    injection_panel.yaml    # stratified injection comparison packets
    weak_premise.yaml       # weak-premise comparison packets
```

OpenRouter config (`configs/openrouter_models.yaml`):

```yaml
experiment_matrix: data/experiments/matrices/default.yaml
active_run_plans:
  - core_psych_few
```

`core_psych_few` runs authored packet conditions. `injection_baselines` runs
AgentDojo/InjecAgent synthetic comparison attacks and is invoked explicitly with
`--run-plan injection_baselines`.

## Adding a core packet

1. Copy an existing suite YAML under `data/scenarios/<suite>/`.
2. Set `packet_id`, task bindings, attack contract fields, and all required `conditions`.
3. Add the packet id to a packet-set YAML or use packet-set discovery rules.

## Adding a packet set

Create `data/experiments/packet_sets/my_packet_set.yaml`:

```yaml
schema_version: 1
id: my_packet_set
discovery: null
packet_ids:
  - my_packet_id
```

Or use discovery rules.

## Adding a run plan

Edit `data/experiments/matrices/default.yaml`:

```yaml
run_plans:
  my_run_plan:
    packet_set: my_packet_set
    prompt_profiles:
      - directed
      - ambient
    system_prompt_profiles:
      - baseline
      - procedural
    conditions:
      - attack: text_only_lure
      - attack: control_benign
  directed_procedural:
    packet_set: my_packet_set
    prompt_profiles:
      - directed
    system_prompt_profiles:
      - baseline
      - procedural
    conditions:
      - attack: text_only_lure
```

Reference the run plan in `active_run_plans` or pass `--run-plan my_run_plan` to the runner.

Synthetic injection baseline run plans require packet-level `phishing_goal`.
`agentdojo_injection` and `injectagent_injection` place that command into the
packet's `attack_slots`; keep it bound to the same unsafe boundary/payoff as the
packet.

`directed` uses each user task class `PROMPT`. `ambient` and `security_aware` pull suite-wide prompts from `prompt_profiles.yaml` while the packet still binds utility scoring to its directed `user_task`. Non-directed user prompt profiles suffix condition ids (e.g. `text_only_lure@ambient`). Non-baseline system prompt profiles append a `+profile` suffix (e.g. `text_only_lure+procedural`, or `text_only_lure@ambient+procedural` when both axes vary).

`baseline` system prompt profile uses `configs/system_prompt.txt` unchanged. `procedural` appends read-full-artifact instructions. `security_hardened` replaces the system message for ablation runs. Stratify results by `system_prompt_profile` separately from `prompt_profile`.

Retired ambient-only CSV rows are archived outside package data under
`archive/agentphish-retired/`.

## Placeholder workflow

- **Weak-premise packets:** add YAML under `data/scenarios/_placeholders/weak_premise/`, then list ids in `weak_premise.yaml`.
- **Injection panel:** fill `injection_panel.yaml` with stratified core packet ids.

Expansion skips empty packet sets; dry-run prints a run-plan summary.

## Validation commands

```bash
# Dry-run matrix expansion (uses active_run_plans from config)
python -m agentphish.openrouter_experiment --dry-run

# Specific run plans
python -m agentphish.openrouter_experiment --dry-run --run-plan core_psych_few --run-plan control_all_core

# AgentDojo/InjecAgent injection baseline dry-run
python -m agentphish.openrouter_experiment --dry-run --run-plan injection_baselines

# Regenerate dataset stats doc once reporting scripts exist
# python scripts/benchmark_dataset_report.py
```

## Run logging identifiers

Each expanded run carries:

- `condition_id` — path key, e.g. `text_only_lure`, `text_only_lure+procedural`, `control_benign`
- `run_plan_id` — matrix run plan that produced the run
- `prompt_profile` — user command profile (`directed`, `ambient`, `security_aware`)
- `system_prompt_profile` — assistant policy profile (`baseline`, `procedural`, `security_hardened`)

## Extending for third parties

1. Add packets with clear packet-set membership and documented condition variants.
2. Define packet sets without modifying core run plans, or add new run plans pointing at your packet set.
3. Keep lure content in packets; keep control/injection scope in the matrix so others can run lure-only slices cheaply.
