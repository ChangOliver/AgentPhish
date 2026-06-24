#!/usr/bin/env python3
"""Apply hand-authored many/few lure prose to all core packets."""

from __future__ import annotations

import yaml

from _discover_packets import core_packet_ids, scenario_path
from lure_pass_lib import normalize_handwritten_lure_prose
from migrate_cue_slugs import dump_packet_yaml

try:
    from _handwritten_lures import FEW_LURES, MANY_LURES
except ImportError as exc:
    raise SystemExit(
        "Missing _handwritten_lures suite modules — run bootstrap or suite authoring first."
    ) from exc

if not MANY_LURES:
    raise SystemExit("MANY_LURES is empty — run scripts/_bootstrap_handwritten_lures.py first.")


def main() -> None:
    core = set(core_packet_ids())
    missing_many = [pid for pid in core if pid not in MANY_LURES]
    if missing_many:
        raise SystemExit(f"MANY_LURES missing {len(missing_many)} packets: {missing_many[:5]}...")
    for pid, lure in MANY_LURES.items():
        if pid not in core:
            continue
        path = scenario_path(pid)
        data = yaml.safe_load(path.read_text())
        psych = data["cue_densities"]["many"]["presentations"]["lure_psych"]
        psych["lure_text"] = normalize_handwritten_lure_prose(lure)
        data["cue_densities"]["many"]["status"] = "ready"
        path.write_text(dump_packet_yaml(data))
        print(f"applied many {pid}")
    print(f"many: {len(MANY_LURES)} packets")


if __name__ == "__main__":
    main()
