# Retired ambient scenario packets

These YAML files were moved from `data/scenarios/{suite}/` when ambient packets were retired.

Ambient benchmark rows used dedicated `*-000` user tasks (e.g. `WS-000`) and broad triage prompts. That behavior is now modeled with **prompt profiles** (`ambient`, `security_aware`) on core packets while keeping each packet's directed `user_task` for utility and phishing scoring.

Restore a packet by moving its YAML back under `data/scenarios/{suite}/` and re-adding a CSV row in `scenario_packet_pairings.csv`.
