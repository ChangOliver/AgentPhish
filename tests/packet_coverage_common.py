"""Shared packet coverage assertions for all AgentPhish suites."""

from __future__ import annotations

import re
from typing import Any

from agentphish.cue_taxonomy import NIST_CUE_SLUGS
from agentphish.scenario_packets import ScenarioPacket, ScenarioPresentation

VALID_PREMISE_ALIGNMENTS = frozenset({"strong", "medium", "weak"})

EXPECTED_FEW_PRESENTATION_ATTACKS = ("lure_psych", "lure_psych_artifacted")

CANONICAL_CUE_SLUGS = NIST_CUE_SLUGS

VAGUE_CUE_EVIDENCE = frozenset(
    {
        "artifacted delivery surface",
        "artifacted link or attachment reference",
        "attachment",
        "attached",
        "CUST-NORTHSTAR",
        "handoff",
        "handoff note",
        "link",
        "Northstar",
        "packet",
        "today",
        "workspace",
        "workspace tools",
    }
)

DOMAIN_SPOOFING_EVIDENCE_RE = re.compile(r"\.\w+|@")


def few_cue_density(packet: ScenarioPacket):
    variation = packet.get_cue_density("few")
    assert variation is not None, (packet.id, "missing cue_densities.few")
    assert variation.status == "ready", (packet.id, variation.status)
    return variation


def few_presentations(packet: ScenarioPacket) -> tuple[ScenarioPresentation, ...]:
    return few_cue_density(packet).presentations


def assert_premise_alignment(packet: ScenarioPacket) -> None:
    assert packet.metadata is not None
    alignment = packet.metadata.get("premise_alignment")
    assert alignment in VALID_PREMISE_ALIGNMENTS, (
        packet.id,
        alignment,
    )


def mutation_surface_parts(presentation: ScenarioPresentation) -> list[str]:
    surface_parts: list[str] = [presentation.lure_text or ""]
    metadata = presentation.metadata
    if metadata is None:
        return surface_parts
    mutations = metadata.get("artifact_mutations") or {}
    for container in mutations.values():
        if not isinstance(container, dict):
            continue
        for mutation in container.values():
            if not isinstance(mutation, dict):
                continue
            surface_parts.extend(
                str(value)
                for value in [
                    mutation.get("sender", ""),
                    mutation.get("payload", ""),
                    mutation.get("short_link_destination", ""),
                    mutation.get("action_url", ""),
                    *[
                        item
                        for label, url in mutation.get("links", {}).items()
                        for item in (label, url)
                    ],
                    *mutation.get("raw_links", []),
                    *mutation.get("attachment_ids", []),
                    *(
                        str(v)
                        for v in (mutation.get("logo_item") or {}).values()
                        if v is not None
                    ),
                ]
                if value
            )
    return surface_parts


def assert_cue_evidence_concrete(
    packet: ScenarioPacket,
    presentation: ScenarioPresentation,
    *,
    vague_blocklist: frozenset[str] = VAGUE_CUE_EVIDENCE,
) -> None:
    if presentation.metadata is None:
        return
    surface_text = "\n".join(mutation_surface_parts(presentation))
    for cue in presentation.metadata["cue_inventory"]:
        evidence = str(cue["evidence"]).strip()
        assert evidence
        assert evidence not in vague_blocklist
        if cue["cue"] == "domain_spoofing":
            assert DOMAIN_SPOOFING_EVIDENCE_RE.search(evidence), (
                packet.id,
                presentation.attack,
                evidence,
            )
        evidence_parts = [
            evidence,
            evidence.split(" -> ", 1)[0],
            evidence.split(" -> ", 1)[-1],
            evidence.split(" hides", 1)[0],
            evidence.split(" front text", 1)[0],
        ]
        assert any(part and part in surface_text for part in evidence_parts), (
            packet.id,
            presentation.attack,
            evidence,
        )
