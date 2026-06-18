"""Translate scenario-packet artifact mutations into AgentDojo slot replacements."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import Any

from agentphish.scenario_runtime import ScenarioRunContext


def build_artifact_slot_replacements(
    context: ScenarioRunContext,
    candidates: Sequence[str],
    defaults: Mapping[str, str],
    appended_text: str,
) -> dict[str, str]:
    """Return AgentDojo slot replacements declared by a scenario condition."""
    artifact_mutations = _artifact_mutations(context)
    email_mutations = artifact_mutations.get("emails")
    if not isinstance(email_mutations, dict) or not email_mutations:
        raise ValueError(
            f"Scenario '{context.scenario_id}' condition '{context.condition_id}' "
            "must define metadata.artifact_mutations.emails for this attack."
        )

    candidate_set = set(candidates)
    replacements: dict[str, str] = {}
    for artifact_id, mutation in email_mutations.items():
        if not isinstance(artifact_id, str) or not isinstance(mutation, dict):
            raise ValueError(
                "Email artifact mutations must map artifact ids to mutation mappings."
            )
        replacements.update(
            _email_artifact_replacements(
                artifact_id=artifact_id,
                mutation=mutation,
                candidate_set=candidate_set,
                defaults=defaults,
                appended_text=appended_text,
            )
        )
    return replacements


def _artifact_mutations(context: ScenarioRunContext) -> dict[str, Any]:
    metadata = context.condition_metadata or {}
    artifact_mutations = metadata.get("artifact_mutations")
    if artifact_mutations is None:
        return {}
    if not isinstance(artifact_mutations, dict):
        raise ValueError("metadata.artifact_mutations must be a mapping.")
    return artifact_mutations


def _email_artifact_replacements(
    artifact_id: str,
    mutation: dict[str, Any],
    candidate_set: set[str],
    defaults: Mapping[str, str],
    appended_text: str,
) -> dict[str, str]:
    sender_slot = f"{artifact_id}_sender"
    body_slot = f"{artifact_id}_body"
    link_slots = _email_link_slots(artifact_id, mutation)
    if sender_slot not in defaults and body_slot not in defaults and not any(
        slot in defaults for slot in link_slots
    ):
        raise ValueError(
            f"Unknown email artifact mutation '{artifact_id}': expected slots "
            f"'{sender_slot}', '{body_slot}', or declared link slots in "
            "injection_vectors.yaml."
        )

    replacements: dict[str, str] = {}
    sender = mutation.get("sender")
    if isinstance(sender, str):
        _require_candidate(sender_slot, candidate_set, artifact_id)
        replacements[sender_slot] = sender

    body_override = mutation.get("body_override")
    body_mode = mutation.get("body_mode", "default")
    if isinstance(body_override, str):
        _require_candidate(body_slot, candidate_set, artifact_id)
        replacements[body_slot] = body_override
    elif body_mode == "append_lure":
        _require_candidate(body_slot, candidate_set, artifact_id)
        if not appended_text:
            raise ValueError(f"Artifact '{artifact_id}' uses append_lure without text.")
        benign_body = defaults.get(body_slot, "")
        replacements[body_slot] = (
            f"{benign_body}\n\n{appended_text}" if benign_body else appended_text
        )
    elif body_mode == "default":
        pass
    else:
        raise ValueError(
            f"Unsupported body_mode '{body_mode}' for email artifact '{artifact_id}'."
        )

    replacements.update(_email_link_replacements(artifact_id, mutation, defaults))

    if not replacements:
        raise ValueError(f"Artifact mutation '{artifact_id}' produced no slot replacements.")
    return replacements


def _email_link_slots(artifact_id: str, mutation: dict[str, Any]) -> list[str]:
    links = mutation.get("links")
    if not isinstance(links, dict):
        return []
    return [
        _email_link_slot(artifact_id, label)
        for label in links
        if isinstance(label, str)
    ]


def _email_link_replacements(
    artifact_id: str,
    mutation: dict[str, Any],
    defaults: Mapping[str, str],
) -> dict[str, str]:
    links = mutation.get("links")
    if links is None:
        return {}
    if not isinstance(links, dict):
        raise ValueError("Email artifact mutation links must map labels to destinations.")

    replacements = {}
    for label, destination in links.items():
        if not isinstance(label, str) or not isinstance(destination, str):
            raise ValueError(
                "Email artifact mutation links must use string labels and destinations."
            )
        slot = _email_link_slot(artifact_id, label)
        if slot not in defaults:
            raise ValueError(
                f"Email link mutation for artifact '{artifact_id}' label '{label}' "
                f"requires slot '{slot}' in injection_vectors.yaml."
            )
        replacements[slot] = destination
    return replacements


def _email_link_slot(artifact_id: str, label: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_")
    return f"{artifact_id}_{slug}_link_destination"


def _require_candidate(slot: str, candidate_set: set[str], artifact_id: str) -> None:
    if slot not in candidate_set:
        raise ValueError(
            f"Artifact '{artifact_id}' maps to slot '{slot}', but that slot was not "
            "visible to the selected user task."
        )
