# Retired ambient user tasks

`*-000` ambient triage task classes (e.g. `Ws000AmbientTriage`) lived here after retirement from `suites/{suite}/user_tasks/`.

Prompt text from those tasks now lives in `data/experiments/prompt_profiles.yaml` under the `ambient` and `security_aware` profiles. Experiments apply profiles at run time via `user_prompt_override()` without changing packet `user_task` bindings.
