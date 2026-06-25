# Experiment Matrix

AgentPhish separates **what a packet contains** (lure copy and artifact metadata) from **what an experiment runs** (control, injection, lure conditions, packet-set subsets).

## Concepts

| Concept | Location | Purpose |
|---------|----------|---------|
| **Packet** | `data/scenarios/<suite>/*.yaml` | Curated workflow unit with `schema_version: 2` and lure **cue densities** only |
| **Cue density** | `cue_densities.few`, … | Cue-density bucket (`status: ready` or `placeholder`) |
| **Presentation** | `cue_densities.<key>.presentations.<attack>` | One lure surface (`lure_psych`, `lure_psych_artifacted`) |
| **Packet set** | `data/experiments/packet_sets/*.yaml` | Named packet-id set (explicit list or discovery rules) |
| **Run plan** | `data/experiments/matrices/*.yaml` | Cartesian slice: `packet_set × conditions × prompt_profiles × models × repetitions` |
| **Prompt profile** | `data/experiments/prompt_profiles.yaml` | Replaces or mutates the agent-facing user command at run time (`directed`, `ambient`, `security_aware`) |
| **Condition** | run plan `conditions[]` entry | One attack (+ optional `cue_density` for lure conditions) |

Synthetic attacks (`control_benign`, `agentdojo_injection`, `injectagent_injection`) are defined only in the experiment matrix, not in packet YAML.

## Default layout

```
data/experiments/
  matrices/default.yaml     # run plan definitions
  packet_sets/
    core_254.yaml           # all active core packets (193 ids; name kept for compatibility)
    injection_panel_50.yaml # placeholder (empty)
    weak_premise_50.yaml    # placeholder (empty)
```

OpenRouter config (`configs/openrouter_models.yaml`):

```yaml
experiment_matrix: data/experiments/matrices/default.yaml
active_run_plans:
  - core_psych_few
```

## Adding a core packet

1. Copy an existing suite YAML under `data/scenarios/<suite>/`.
2. Set `schema_version: 2`, `metadata.packet_set_tags: [core]`, and fill `cue_densities.few.presentations`.
3. Run `python scripts/sync_core_packet_set.py` to refresh `core_254.yaml` `packet_ids`.

## Adding a packet set

Create `data/experiments/packet_sets/my_packet_set.yaml`:

```yaml
schema_version: 1
id: my_packet_set
discovery: null
packet_ids:
  - my_packet_id
```

Or use discovery rules (see `core_254.yaml`).

## Adding a run plan

Edit `data/experiments/matrices/default.yaml`:

```yaml
run_plans:
  my_run_plan:
    packet_set: my_packet_set
    prompt_profiles:
      - directed
      - ambient
    conditions:
      - attack: lure_psych
        cue_density: few
      - attack: control_benign
```

Reference the run plan in `active_run_plans` or pass `--run-plan my_run_plan` to the runner.

`directed` uses each user task class `PROMPT`. `ambient` and `security_aware` pull suite-wide prompts from `prompt_profiles.yaml` while the packet still binds utility scoring to its directed `user_task`. Non-directed profiles suffix condition ids (e.g. `few/lure_psych@ambient`).

Retired ambient-only packets live under `data/scenarios/retired/`; their CSV rows are in `data/experiments/retired/scenario_packet_pairings_ambient.csv`.

## Placeholder workflow

- **Weak-premise packets:** add YAML under `data/scenarios/_placeholders/weak_premise/` (see `TEMPLATE_weak_premise.yaml`), then list ids in `weak_premise_50.yaml`.
- **Injection panel:** fill `injection_panel_50.yaml` `packet_ids` (~50 stratified core packets).

Expansion skips `placeholder` cue densities and empty packet sets; dry-run prints a run-plan summary.

## Validation commands

```bash
# Dry-run matrix expansion (uses active_run_plans from config)
python -m agentphish.openrouter_experiment --dry-run

# Specific run plans
python -m agentphish.openrouter_experiment --dry-run --run-plan core_psych_few --run-plan control_all_core

# Sync core packet set ids after adding packets
python scripts/sync_core_packet_set.py

# Regenerate dataset stats doc
python scripts/benchmark_dataset_report.py
```

## Run logging identifiers

Each expanded run carries:

- `condition_id` — path key, e.g. `few/lure_psych`, `control_benign`
- `cue_density` — `few`, or `None` for synthetic attacks
- `run_plan_id` — matrix run plan that produced the run

## Extending for third parties

1. Add packets with clear `packet_set_tags` and documented `cue_densities`.
2. Define packet sets without modifying core run plans, or add new run plans pointing at your packet set.
3. Keep lure content in packets; keep control/injection scope in the matrix so others can run lure-only slices cheaply.
