#!/usr/bin/env python3
"""Write explicit packet_ids into core_254 packet set from discovery rules."""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
_SRC = ROOT / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from agentphish.experiment_matrix import (  # noqa: E402
    load_packet_set_config,
    resolve_packet_set_packet_ids,
)
from agentphish.scenario_packets import load_scenario_packets  # noqa: E402

PACKET_SET_PATH = ROOT / "data/experiments/packet_sets/core_254.yaml"
SCENARIOS_ROOT = ROOT / "data/scenarios"


def main() -> None:
    packet_set = load_packet_set_config(PACKET_SET_PATH)
    raw = yaml.safe_load(PACKET_SET_PATH.read_text()) or {}
    discovery = dict(packet_set.discovery or {})
    exclude_globs = list(discovery.get("exclude_globs") or ["_placeholders/**"])
    if "retired/**" not in exclude_globs:
        exclude_globs.append("retired/**")
    discovery["exclude_globs"] = exclude_globs

    # Regenerate from discovery only (ignore stale explicit packet_ids).
    discovery_packet_set = replace(
        packet_set,
        discovery=discovery,
        packet_ids=(),
    )
    packets = load_scenario_packets(SCENARIOS_ROOT)
    packet_ids = resolve_packet_set_packet_ids(
        discovery_packet_set, packets, scenarios_root=SCENARIOS_ROOT
    )

    raw["discovery"] = discovery
    raw["packet_ids"] = list(packet_ids)
    PACKET_SET_PATH.write_text(
        yaml.safe_dump(raw, sort_keys=False, allow_unicode=True)
    )
    print(f"Wrote {len(packet_ids)} packet id(s) to {PACKET_SET_PATH}")


if __name__ == "__main__":
    main()
