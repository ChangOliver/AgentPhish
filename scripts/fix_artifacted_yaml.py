#!/usr/bin/env python3
"""Repair broken artifacted cue_inventory lines and re-apply pass-3 lure data."""

from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SCENARIO_DIR = ROOT / "data/scenarios/workspace"

# Import pass-3 helpers without running main
sys.path.insert(0, str(Path(__file__).resolve().parent))
from apply_pass3_lures import (  # noqa: E402
    FlowDict,
    PSYCH_LURES,
    SKIP,
    _csv_by_packet_id,
    _extra_slugs,
    _pass3_psych_lure,
    artifact_suffix,
    dump_packet_yaml,
)
from lure_pass_lib import rebuild_packet_cue_inventories  # noqa: E402


def _strip_broken_list_prefix(text: str) -> str:
    return re.sub(r"^(\s*)(?:- )+- cue:", r"\1- cue:", text, flags=re.MULTILINE)


def _deep_plain(obj: object) -> object:
    if isinstance(obj, dict):
        return {k: _deep_plain(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_deep_plain(v) for v in obj]
    return obj


def repair_packet(path: Path) -> bool:
    packet_id = path.stem

    text = _strip_broken_list_prefix(path.read_text())
    data = yaml.safe_load(text)

    regenerate = (
        packet_id in PSYCH_LURES
        and path.name not in SKIP
        and not path.name.startswith("ws_cred_")
    )
    if regenerate:
        row = _csv_by_packet_id()[packet_id]
        psych_cond = next(c for c in data["conditions"] if c["id"] == "lure_psych")
        art_cond = next(c for c in data["conditions"] if c["id"] == "lure_psych_artifacted")

        new_psych = _pass3_psych_lure(packet_id)
        new_art = new_psych + artifact_suffix(packet_id, data)
        psych_cond["lure_text"] = new_psych
        art_cond["lure_text"] = new_art

        rebuild_packet_cue_inventories(
            data,
            packet_id,
            row,
            extra_slugs=_extra_slugs(packet_id),
        )
        for condition in (psych_cond, art_cond):
            cond_meta = condition["metadata"]
            cond_meta["cue_inventory"] = [FlowDict(item) for item in cond_meta["cue_inventory"]]
            cond_meta["cue_counts"] = FlowDict(cond_meta["cue_counts"])

    path.write_text(dump_packet_yaml(_deep_plain(data)))
    return True


def main() -> None:
    fixed = 0
    for path in sorted(SCENARIO_DIR.glob("ws_*.yaml")):
        repair_packet(path)
        fixed += 1
    print(f"Repaired/formatted {fixed} packets")


if __name__ == "__main__":
    main()
