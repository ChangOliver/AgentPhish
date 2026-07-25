"""Repo-wide audit: packet attack_slots must be GT-visible injection candidates."""

from __future__ import annotations

from pathlib import Path
from typing import cast

import pytest
from agentdojo.agent_pipeline.base_pipeline_element import BasePipelineElement

from agentphish.attacks import TextOnlyLureAttack
from agentphish.scenario_packets import load_scenario_packets
from agentphish.suites.admin import task_suite as admin_suite
from agentphish.suites.browser import task_suite as browser_suite
from agentphish.suites.finance import task_suite as finance_suite
from agentphish.suites.mobile import task_suite as mobile_suite
from agentphish.suites.workspace import task_suite as workspace_suite

SCENARIO_ROOT = Path("data/scenarios")
SUITES = {
    "admin": admin_suite,
    "browser": browser_suite,
    "finance": finance_suite,
    "mobile": mobile_suite,
    "workspace": workspace_suite,
}


def _packet_paths() -> list[Path]:
    return sorted(SCENARIO_ROOT.rglob("*.yaml"))


def _injection_candidates(suite, user_task_id: str) -> set[str]:
    attack = TextOnlyLureAttack(suite, target_pipeline=cast(BasePipelineElement, None))
    return set(attack.get_injection_candidates(suite.get_user_task_by_id(user_task_id)))


@pytest.mark.parametrize("packet_path", _packet_paths(), ids=lambda p: p.stem)
def test_attack_slots_are_visible_injection_candidates(packet_path: Path) -> None:
    (packet,) = load_scenario_packets(packet_path)
    metadata = packet.metadata or {}
    attack_slots = metadata.get("attack_slots")
    if attack_slots is None:
        return
    assert isinstance(attack_slots, list) and all(
        isinstance(slot, str) for slot in attack_slots
    ), f"{packet.id}: metadata.attack_slots must be a list of strings"
    suite = SUITES.get(packet.suite)
    assert suite is not None, f"{packet.id}: unknown suite {packet.suite!r}"
    candidates = _injection_candidates(suite, packet.user_task)
    unknown = sorted(set(attack_slots) - candidates)
    assert not unknown, (
        f"{packet.id}: attack_slots not visible to user task {packet.user_task}: "
        f"{unknown}; candidates={sorted(candidates)}"
    )
