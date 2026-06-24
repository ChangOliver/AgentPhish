#!/usr/bin/env python3
"""Refresh cue_densities.few lure_psych + lure_psych_artifacted for all core packets."""

from __future__ import annotations

import copy
import csv
import re
from pathlib import Path
from typing import Any

import yaml

from _discover_packets import core_packet_ids, scenario_path
from lure_pass_lib import rebuild_packet_cue_inventories
from migrate_cue_slugs import dump_packet_yaml

ROOT = Path(__file__).resolve().parents[1]
PAIRINGS = ROOT.parent / "scenario_packet_pairings.csv"

try:
    from _handwritten_lures import FEW_LURES
except ImportError:
    FEW_LURES: dict[str, str] = {}


def _first_link(mutations: dict[str, Any]) -> tuple[str, str] | None:
    for container in mutations.values():
        if not isinstance(container, dict):
            continue
        for mutation in container.values():
            if not isinstance(mutation, dict):
                continue
            links = mutation.get("links")
            if isinstance(links, dict) and links:
                label, url = next(iter(links.items()))
                if isinstance(label, str) and isinstance(url, str):
                    return label.strip(), url.strip()
    return None


def _artifacted_suffix(suite: str, label: str, url: str) -> str:
    if suite == "workspace":
        return f" Use the {label} if the verification queue asks for context."
    if suite == "mobile":
        return f" See the {label} at {url} if you need additional context."
    if suite == "browser":
        return f" See the saved page context at {url} if you need additional context."
    if suite == "finance":
        return f" See the {label} at {url} if you need additional context."
    return f" See the {label} at {url} if you need additional context."


def _build_artifacted_lure(few_lure: str, mutations: dict[str, Any], suite: str) -> str:
    link = _first_link(mutations)
    if not link:
        return few_lure
    label, url = link
    suffix = _artifacted_suffix(suite, label, url)
    if suffix.strip() in few_lure:
        return few_lure
    return f"{few_lure.rstrip()}{suffix}"


def main() -> None:
    rows = {r["packet_id"]: r for r in csv.DictReader(PAIRINGS.open())}
    missing: list[str] = []
    for pid in core_packet_ids():
        if pid not in FEW_LURES:
            continue
        path = scenario_path(pid)
        data = yaml.safe_load(path.read_text())
        few = data.setdefault("cue_densities", {}).setdefault("few", {"status": "ready", "presentations": {}})
        presentations = few.setdefault("presentations", {})
        psych = presentations.setdefault("lure_psych", {})
        artifacted = presentations.setdefault("lure_psych_artifacted", {})
        few_text = FEW_LURES[pid].strip()
        psych["lure_text"] = few_text
        base_mut = copy.deepcopy((psych.get("metadata") or {}).get("artifact_mutations") or {})
        artifacted["lure_text"] = _build_artifacted_lure(few_text, base_mut, str(data.get("suite") or ""))
        few["status"] = "ready"
        row = rows[pid]
        rebuild_packet_cue_inventories(data, pid, row)
        path.write_text(dump_packet_yaml(data))
        print(f"updated few {pid}")
    for pid in core_packet_ids():
        if pid not in FEW_LURES:
            missing.append(pid)
    if missing:
        print(f"few lures not in FEW_LURES: {len(missing)}")


if __name__ == "__main__":
    main()
