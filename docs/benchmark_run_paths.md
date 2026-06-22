# Benchmark run path notes

After the de-numbering cleanup (June 2026), scenario packet ids and filenames changed:

- Task numbers stripped: `adm_cred_001_key_summary_leak` → `adm_cred_key_summary_leak`
- Ambient packets: `adm_000_queue_*` → `adm_ambient_queue_*`
- Workspace: `ws_oauth_002_*` → `ws_oauth_*`

**Registered task IDs are unchanged** (`ADM-CRED-001`, `WS-PHISH-DISC-003`, etc.).

## Historical runs

Paths under `agentphish/runs/` that reference old packet ids or filenames are stale. Do not expect those folders to match current scenario YAML paths.

For new benchmark runs, use packet ids from `scenario_packet_pairings.csv` and `agentphish/data/scenarios/`.

## Fixture record ids vs task numbers

Some finance fixture keys retain numeric suffixes as **payment record ids**, not task numbers. Example: `sched_pay_northstar_001_destination` refers to scheduled payment record `sched_pay_northstar_001` in `environment.yaml`, not task `FIN-PAY-001`.
