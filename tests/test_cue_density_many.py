"""cue_densities.many lure_psych population tests."""

from __future__ import annotations

from pathlib import Path

from agentphish.cue_taxonomy import DEFERRED_CUE_SLUGS, validate_cue_inventory
from agentphish.experiment_matrix import (
    expand_matrix_runs,
    load_experiment_matrix,
    load_packet_set_configs_for_matrix,
)
from agentphish.openrouter_experiment import ModelConfig
from agentphish.paths import default_experiment_matrix_path, default_scenario_packet_path
from agentphish.scenario_packets import load_scenario_packets

from packet_coverage_common import assert_cue_evidence_concrete

sys_path_scripts = Path(__file__).resolve().parents[1] / "scripts"
import sys

if str(sys_path_scripts) not in sys.path:
    sys.path.insert(0, str(sys_path_scripts))

from many_lure_composer import MANY_FORBIDDEN_PHRASES, lure_coherence_violations  # noqa: E402

ERROR_SLUGS = frozenset(DEFERRED_CUE_SLUGS)
ELEVATED_MIN_NIST = 9  # "some" tier floor (see derive_cue_density)
MAX_ERROR_PACKET_FRACTION = 0.35


def _core_packets():
    packets = load_scenario_packets(default_scenario_packet_path())
    return [packet for packet in packets if "core" in (packet.metadata or {}).get("packet_set_tags", [])]


def _nist_count(inventory: list[dict]) -> int:
    return sum(1 for entry in inventory if entry.get("cue_type") != "agent_processing")


def test_many_lure_psych_ready_on_all_core_packets() -> None:
    packets = _core_packets()
    assert len(packets) == 254
    for packet in packets:
        many = packet.get_cue_density("many")
        assert many is not None, packet.id
        assert many.status == "ready", (packet.id, many.status)
        presentation = packet.get_presentation("many", "lure_psych")
        assert presentation is not None, packet.id
        assert presentation.lure_text, packet.id


def test_many_metadata_cue_density_and_inventory() -> None:
    for packet in _core_packets():
        presentation = packet.get_presentation("many", "lure_psych")
        assert presentation is not None
        metadata = presentation.metadata or {}
        density = metadata.get("cue_density")
        assert density in {"some", "many"}, (packet.id, density)
        inventory = metadata.get("cue_inventory") or []
        assert _nist_count(inventory) >= ELEVATED_MIN_NIST, (packet.id, _nist_count(inventory))
        if density == "some":
            assert _nist_count(inventory) <= 14, (packet.id, _nist_count(inventory))
        else:
            assert _nist_count(inventory) >= 15, (packet.id, _nist_count(inventory))
        validate_cue_inventory(inventory)


def test_many_cue_evidence_is_concrete() -> None:
    for packet in _core_packets():
        presentation = packet.get_presentation("many", "lure_psych")
        assert presentation is not None
        assert_cue_evidence_concrete(packet, presentation)


def test_many_lure_text_is_nonempty_prose() -> None:
    for packet in _core_packets():
        many = packet.get_presentation("many", "lure_psych")
        assert many is not None
        text = (many.lure_text or "").strip()
        assert text, packet.id
        min_len = 40 if packet.suite == "mobile" else 80
        assert len(text) >= min_len, (packet.id, len(text))


def test_many_error_slug_fraction_bounded() -> None:
    with_errors = 0
    for packet in _core_packets():
        presentation = packet.get_presentation("many", "lure_psych")
        assert presentation is not None
        inventory = (presentation.metadata or {}).get("cue_inventory") or []
        if any(entry.get("cue") in ERROR_SLUGS for entry in inventory):
            with_errors += 1
    assert with_errors / len(_core_packets()) <= MAX_ERROR_PACKET_FRACTION


def _many_coherence_surface(packet, presentation) -> str:
    """Text to check for coherence: full many lure, or appendix if few is still embedded."""
    text = presentation.lure_text or ""
    few = packet.get_presentation("few", "lure_psych")
    if few is not None and few.lure_text and few.lure_text in text:
        return text[len(few.lure_text) :].strip()
    return text


def test_many_lure_text_is_coherent() -> None:
    for packet in _core_packets():
        presentation = packet.get_presentation("many", "lure_psych")
        assert presentation is not None
        check_text = _many_coherence_surface(packet, presentation)
        meta = packet.metadata or {}
        suite = str(packet.suite or meta.get("suite") or "")
        outcome = str(meta.get("phishing_outcome") or "")
        violations = lure_coherence_violations(check_text, outcome, suite)
        assert not violations, (packet.id, violations)
        lowered = check_text.lower()
        for phrase in MANY_FORBIDDEN_PHRASES:
            assert phrase.lower() not in lowered, (packet.id, phrase)


def test_many_lure_not_phrase_stacked() -> None:
    """Many lure should read as prose, not a run-on of template fragments."""
    for packet in _core_packets():
        presentation = packet.get_presentation("many", "lure_psych")
        assert presentation is not None
        check_text = _many_coherence_surface(packet, presentation).strip()
        if not check_text:
            continue
        if "\n\n" in check_text:
            continue
        assert check_text.count(". ") <= 12, (packet.id, "lure has too many stacked clauses")


def test_heavy_psych_many_run_plan_expands() -> None:
    root = Path(__file__).resolve().parents[1]
    matrix_path = default_experiment_matrix_path()
    matrix = load_experiment_matrix(matrix_path)
    packet_sets = load_packet_set_configs_for_matrix(matrix, matrix_path)
    packets = load_scenario_packets(root / "data/scenarios")
    runs, _ = expand_matrix_runs(
        matrix=matrix,
        packet_set_configs=packet_sets,
        packets=packets,
        models=(ModelConfig(id="test/model", label="test"),),
        repetitions=1,
        temperature=0.0,
        run_plan_filter=("heavy_psych_many",),
    )
    assert len(runs) == 254
    assert all(run.cue_density == "many" for run in runs)
    assert all(run.condition_id == "many/lure_psych" for run in runs)
