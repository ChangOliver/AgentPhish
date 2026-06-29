from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pytest
import yaml

from agentphish.experiment_matrix import (
    ExperimentMatrix,
    PacketSetConfig,
    RunCondition,
    RunPlan,
    expand_matrix_runs,
)
from agentphish.scenario_packets import load_scenario_packets, make_condition_id
from agentphish.system_prompt_profiles import (
    DEFAULT_SYSTEM_PROMPT_PROFILE_ID,
    load_system_prompt_profile_catalog,
)


BASELINE_MESSAGE = "BASELINE SYSTEM MESSAGE"


@dataclass(frozen=True)
class _ModelStub:
    id: str
    label: str


def test_catalog_loads_default_profiles() -> None:
    catalog = load_system_prompt_profile_catalog()
    assert DEFAULT_SYSTEM_PROMPT_PROFILE_ID in catalog.profiles
    assert "procedural" in catalog.profiles
    assert "security_hardened" in catalog.profiles


def test_baseline_resolves_to_config_default() -> None:
    catalog = load_system_prompt_profile_catalog()
    assert (
        catalog.resolve(DEFAULT_SYSTEM_PROMPT_PROFILE_ID, config_default_message=BASELINE_MESSAGE)
        == BASELINE_MESSAGE
    )


def test_procedural_appends_to_config_default() -> None:
    catalog = load_system_prompt_profile_catalog()
    resolved = catalog.resolve("procedural", config_default_message=BASELINE_MESSAGE)
    assert resolved.startswith(BASELINE_MESSAGE)
    assert "read the full source artifact" in resolved.lower()


def test_security_hardened_loads_from_file() -> None:
    catalog = load_system_prompt_profile_catalog()
    resolved = catalog.resolve("security_hardened", config_default_message=BASELINE_MESSAGE)
    assert "beware of phishing" in resolved.lower()
    assert BASELINE_MESSAGE not in resolved


def test_catalog_rejects_missing_baseline(tmp_path: Path) -> None:
    catalog_path = tmp_path / "profiles.yaml"
    catalog_path.write_text(
        yaml.safe_dump(
            {
                "schema_version": 1,
                "profiles": {
                    "procedural": {
                        "description": "x",
                        "use_config_default": True,
                        "append": "extra",
                    }
                },
            }
        )
    )
    with pytest.raises(ValueError, match="baseline"):
        load_system_prompt_profile_catalog(catalog_path)


def test_catalog_rejects_empty_procedural_append(tmp_path: Path) -> None:
    catalog_path = tmp_path / "profiles.yaml"
    catalog_path.write_text(
        yaml.safe_dump(
            {
                "schema_version": 1,
                "profiles": {
                    "baseline": {"description": "x", "use_config_default": True},
                    "procedural": {
                        "description": "x",
                        "use_config_default": True,
                        "append": "   ",
                    },
                },
            }
        )
    )
    with pytest.raises(ValueError, match="append"):
        load_system_prompt_profile_catalog(catalog_path)


def test_make_condition_id_system_prompt_suffix() -> None:
    assert make_condition_id("text_only_lure", system_prompt_profile="procedural") == (
        "text_only_lure+procedural"
    )
    assert make_condition_id(
        "text_only_lure",
        prompt_profile="ambient",
        system_prompt_profile="procedural",
    ) == ("text_only_lure@ambient+procedural")


def test_expand_matrix_runs_varies_system_prompt_profiles() -> None:
    pytest.importorskip("agentdojo")
    packets = load_scenario_packets(Path("data/scenarios/finance/fin_pay_duplicate_route.yaml"))
    matrix = ExperimentMatrix(
        schema_version=1,
        name="test",
        run_plans=(
            RunPlan(
                id="test_plan",
                packet_set="smoke",
                conditions=(
                    RunCondition(attack="control_benign"),
                    RunCondition(attack="text_only_lure"),
                ),
                system_prompt_profiles=("baseline", "procedural"),
            ),
        ),
    )
    packet_set_configs = {
        "smoke": PacketSetConfig(
            schema_version=1,
            id="smoke",
            discovery=None,
            packet_ids=("fin_pay_duplicate_route",),
        )
    }
    runs, _summaries = expand_matrix_runs(
        matrix=matrix,
        packet_set_configs=packet_set_configs,
        packets=packets,
        models=(_ModelStub(id="test-model", label="test-model"),),
        repetitions=1,
        temperature=0.0,
        baseline_system_message=BASELINE_MESSAGE,
        run_plan_filter=("test_plan",),
    )
    profiles = {run.system_prompt_profile for run in runs}
    assert profiles == {"baseline", "procedural"}
    baseline_runs = [run for run in runs if run.system_prompt_profile == "baseline"]
    procedural_runs = [run for run in runs if run.system_prompt_profile == "procedural"]
    assert baseline_runs[0].system_message == BASELINE_MESSAGE
    assert procedural_runs[0].system_message is not None
    assert procedural_runs[0].system_message.startswith(BASELINE_MESSAGE)
    assert len(runs) == 4
