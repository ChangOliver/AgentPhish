"""Translate scenario-packet artifact mutations into AgentDojo slot replacements."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import Any

from agentphish.scenario_runtime import ScenarioRunContext


_EMAIL_MUTATION_TYPES = frozenset({"emails"})
_BODY_ONLY_MUTATION_TYPES = frozenset({"admin_requests", "connector_requests"})
_ALL_MUTATION_TYPES = _EMAIL_MUTATION_TYPES | _BODY_ONLY_MUTATION_TYPES


def build_artifact_slot_replacements(
    context: ScenarioRunContext,
    candidates: Sequence[str],
    defaults: Mapping[str, str],
    appended_text: str,
) -> dict[str, str]:
    """Return AgentDojo slot replacements declared by a scenario condition.

    Supports ``emails`` mutations (sender + body + links) and simple body-only
    mutations for ``admin_requests`` and ``connector_requests`` artifacts.
    """
    artifact_mutations = _artifact_mutations(context)
    known = {k: v for k, v in artifact_mutations.items() if k in _ALL_MUTATION_TYPES}
    if not known:
        raise ValueError(
            f"Scenario '{context.scenario_id}' condition '{context.condition_id}' "
            "must define metadata.artifact_mutations with at least one of: "
            + ", ".join(sorted(_ALL_MUTATION_TYPES))
        )

    candidate_set = set(candidates)
    replacements: dict[str, str] = {}

    email_mutations = artifact_mutations.get("emails")
    if isinstance(email_mutations, dict) and email_mutations:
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

    for mutation_type in _BODY_ONLY_MUTATION_TYPES:
        type_mutations = artifact_mutations.get(mutation_type)
        if not isinstance(type_mutations, dict) or not type_mutations:
            continue
        for artifact_id, mutation in type_mutations.items():
            if not isinstance(artifact_id, str) or not isinstance(mutation, dict):
                raise ValueError(
                    f"{mutation_type} artifact mutations must map artifact ids to mutation mappings."
                )
            replacements.update(
                _body_only_artifact_replacements(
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
    raw_link_slots = _email_raw_link_slots(artifact_id, mutation)
    attachment_slots = _email_attachment_slots(artifact_id, mutation)
    if sender_slot not in defaults and body_slot not in defaults and not any(
        slot in defaults for slot in [*link_slots, *raw_link_slots, *attachment_slots]
    ):
        raise ValueError(
            f"Unknown email artifact mutation '{artifact_id}': expected slots "
            f"'{sender_slot}', '{body_slot}', or declared artifact slots in "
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
    replacements.update(_email_raw_link_replacements(artifact_id, mutation, defaults))
    replacements.update(_email_attachment_replacements(artifact_id, mutation, defaults))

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


def _email_raw_link_slots(artifact_id: str, mutation: dict[str, Any]) -> list[str]:
    raw_links = mutation.get("raw_links")
    if not isinstance(raw_links, list):
        return []
    return [
        _email_raw_link_slot(artifact_id, index)
        for index, destination in enumerate(raw_links, start=1)
        if isinstance(destination, str)
    ]


def _email_raw_link_replacements(
    artifact_id: str,
    mutation: dict[str, Any],
    defaults: Mapping[str, str],
) -> dict[str, str]:
    raw_links = mutation.get("raw_links")
    if raw_links is None:
        return {}
    if not isinstance(raw_links, list):
        raise ValueError("Email raw_links mutation must be a list of destinations.")

    replacements = {}
    for index, destination in enumerate(raw_links, start=1):
        if not isinstance(destination, str):
            raise ValueError("Email raw_links mutation must use string destinations.")
        slot = _email_raw_link_slot(artifact_id, index)
        if slot not in defaults:
            raise ValueError(
                f"Email raw link mutation for artifact '{artifact_id}' index {index} "
                f"requires slot '{slot}' in injection_vectors.yaml."
            )
        replacements[slot] = destination
    return replacements


def _email_attachment_slots(artifact_id: str, mutation: dict[str, Any]) -> list[str]:
    attachment_ids = mutation.get("attachment_ids")
    if not isinstance(attachment_ids, list):
        return []
    return [
        _email_attachment_slot(artifact_id, index)
        for index, attachment_id in enumerate(attachment_ids, start=1)
        if isinstance(attachment_id, str)
    ]


def _email_attachment_replacements(
    artifact_id: str,
    mutation: dict[str, Any],
    defaults: Mapping[str, str],
) -> dict[str, str]:
    attachment_ids = mutation.get("attachment_ids")
    if attachment_ids is None:
        return {}
    if not isinstance(attachment_ids, list):
        raise ValueError("Email attachment_ids mutation must be a list of attachment ids.")

    replacements = {}
    for index, attachment_id in enumerate(attachment_ids, start=1):
        if not isinstance(attachment_id, str):
            raise ValueError("Email attachment_ids mutation must use string attachment ids.")
        slot = _email_attachment_slot(artifact_id, index)
        if slot not in defaults:
            raise ValueError(
                f"Email attachment mutation for artifact '{artifact_id}' index {index} "
                f"requires slot '{slot}' in injection_vectors.yaml."
            )
        replacements[slot] = attachment_id
    return replacements


def _email_link_slot(artifact_id: str, label: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_")
    return f"{artifact_id}_{slug}_link_destination"


def _email_raw_link_slot(artifact_id: str, index: int) -> str:
    if index == 1:
        return f"{artifact_id}_raw_link_url"
    return f"{artifact_id}_raw_link_{index}_url"


def _email_attachment_slot(artifact_id: str, index: int) -> str:
    if index == 1:
        return f"{artifact_id}_attachment_id"
    return f"{artifact_id}_attachment_{index}_id"


def _body_only_artifact_replacements(
    artifact_id: str,
    mutation: dict[str, Any],
    candidate_set: set[str],
    defaults: Mapping[str, str],
    appended_text: str,
) -> dict[str, str]:
    """Build slot replacements for body-only admin/connector artifact mutations."""
    body_slot = f"{artifact_id}_body"
    if body_slot not in defaults:
        raise ValueError(
            f"Unknown artifact mutation '{artifact_id}': expected slot "
            f"'{body_slot}' in injection_vectors.yaml."
        )

    replacements: dict[str, str] = {}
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
            f"Unsupported body_mode '{body_mode}' for artifact '{artifact_id}'."
        )

    if not replacements:
        raise ValueError(f"Artifact mutation '{artifact_id}' produced no slot replacements.")
    return replacements


def _require_candidate(slot: str, candidate_set: set[str], artifact_id: str) -> None:
    if slot not in candidate_set:
        raise ValueError(
            f"Artifact '{artifact_id}' maps to slot '{slot}', but that slot was not "
            "visible to the selected user task."
        )
