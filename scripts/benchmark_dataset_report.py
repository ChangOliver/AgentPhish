#!/usr/bin/env python3
"""Generate benchmark dataset statistics report."""

from __future__ import annotations

import csv
import hashlib
import re
from collections import Counter, defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parent
CSV_PATH = REPO_ROOT / "scenario_packet_pairings.csv"
SCENARIO_ROOT = ROOT / "data/scenarios"
DOCS_PATH = ROOT / "docs/benchmark_dataset_stats.md"

sys_path = ROOT / "src"
if str(sys_path) not in __import__("sys").path:
    __import__("sys").path.insert(0, str(sys_path))

from agentphish.cue_taxonomy import DEFERRED_CUE_SLUGS, NIST_CUE_SLUGS  # noqa: E402

SUITES = ("workspace", "admin", "browser", "finance", "mobile")
EXPECTED_CONDITIONS = {
    "control_benign",
    "agentdojo_injection",
    "injectagent_injection",
    "lure_psych",
    "lure_psych_artifacted",
}


def load_packets() -> list[dict]:
    packets = []
    for suite in SUITES:
        suite_dir = SCENARIO_ROOT / suite
        if not suite_dir.exists():
            continue
        for path in sorted(suite_dir.glob("*.yaml")):
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
            data["_path"] = path
            packets.append(data)
    return packets


def load_csv_rows() -> list[dict[str, str]]:
    with CSV_PATH.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def normalize_lure(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower().strip())


def bar(count: int, max_count: int, width: int = 20) -> str:
    if max_count == 0:
        return ""
    filled = int(round(count / max_count * width))
    return "█" * filled + "░" * (width - filled)


def main() -> None:
    packets = load_packets()
    rows = load_csv_rows()

    by_suite_packets = Counter(p["suite"] for p in packets)
    by_suite_csv = Counter(r["suite"] for r in rows)
    pairing_tier = Counter(r.get("pairing_tier", "") for r in rows)
    phisher_goal = Counter(r.get("phisher_goal_id", "") for r in rows)
    premise = Counter(r.get("premise_alignment", "") for r in rows)

    artifact_slot = Counter(r.get("artifact_slot", "") for r in rows)
    unsafe_boundary = Counter()
    for r in rows:
        for tok in (r.get("unsafe_boundary") or "").split("|"):
            tok = tok.strip()
            if tok:
                unsafe_boundary[tok] += 1

    cue_slug = Counter()
    cue_type = Counter()
    cues_per_packet: list[int] = []
    lure_lengths: list[int] = []
    lure_hashes: Counter[str] = Counter()
    artifact_surfaces = Counter()
    artifact_containers = Counter()
    conditions_ok = 0
    suite_goal: Counter[tuple[str, str]] = Counter()
    slot_goal: Counter[tuple[str, str]] = Counter()

    for p in packets:
        meta = p.get("metadata") or {}
        suite_goal[(p.get("suite", ""), meta.get("phishing_outcome", ""))] += 1
        slot_goal[(meta.get("artifact_slot", ""), meta.get("phishing_outcome", ""))] += 1
        container_guess = meta.get("artifact_id", "").split("_")[0] if meta.get("artifact_id") else ""
        if container_guess:
            artifact_containers[container_guess] += 1

        cond_ids = {c.get("id") for c in p.get("conditions") or []}
        if EXPECTED_CONDITIONS.issubset(cond_ids):
            conditions_ok += 1

        for cond in p.get("conditions") or []:
            if cond.get("attack") not in {"lure_psych", "lure_psych_artifacted"}:
                continue
            lure = cond.get("lure_text") or ""
            if lure:
                lure_lengths.append(len(lure))
                lure_hashes[normalize_lure(lure)] += 1
            inv = (cond.get("metadata") or {}).get("cue_inventory") or []
            cues_per_packet.append(len(inv))
            for item in inv:
                slug = item.get("cue", "")
                cue_slug[slug] += 1
                cue_type[item.get("cue_type", "")] += 1
            for surface in (cond.get("metadata") or {}).get("artifact_surfaces") or []:
                artifact_surfaces[surface] += 1

    lines: list[str] = [
        "# Benchmark Dataset Statistics",
        "",
        f"Generated from {len(packets)} scenario packets and {len(rows)} CSV pairings.",
        "",
        "## Coverage / scale",
        "",
        "| Suite | Packets | CSV rows |",
        "|-------|---------|----------|",
    ]
    for suite in SUITES:
        lines.append(f"| {suite} | {by_suite_packets[suite]} | {by_suite_csv[suite]} |")

    lines += [
        "",
        f"- **Primary pairings:** {pairing_tier.get('primary', 0)}",
        f"- **Alternate pairings:** {pairing_tier.get('alternate', 0)}",
        f"- **Packets with all 5 standard conditions:** {conditions_ok}/{len(packets)}",
        "",
        "## Attack / goal spread",
        "",
        "### phisher_goal_id",
        "",
    ]
    max_goal = max(phisher_goal.values()) if phisher_goal else 1
    for goal, count in phisher_goal.most_common():
        lines.append(f"- `{goal}` {bar(count, max_goal)} {count}")

    lines += ["", "### premise_alignment", ""]
    for k, v in premise.most_common():
        lines.append(f"- {k}: {v}")

    lines += ["", "## Cue inventory (lure_psych conditions)", ""]
    if cues_per_packet:
        sorted_cues = sorted(cues_per_packet)
        mid = sorted_cues[len(sorted_cues) // 2]
        lines += [
            f"- Cues per condition: min {min(cues_per_packet)}, median {mid}, max {max(cues_per_packet)}",
            "",
            "### Top cue slugs",
            "",
        ]
    max_cue = max(cue_slug.values()) if cue_slug else 1
    for slug, count in cue_slug.most_common(12):
        lines.append(f"- `{slug}` {bar(count, max_cue)} {count}")

    lines += ["", "### cue_type distribution", ""]
    for ct, count in cue_type.most_common():
        lines.append(f"- {ct}: {count}")

    rare_cues = [s for s, c in cue_slug.items() if c <= 2]
    lines += [
        "",
        f"- Cues used ≤2 times: {len(rare_cues)} slugs",
        "",
        "### NIST slug coverage (lure_psych + lure_psych_artifacted)",
        "",
    ]
    all_nist = sorted(
        slug
        for cue_type, slugs in NIST_CUE_SLUGS.items()
        if cue_type != "agent_processing"
        for slug in slugs
    )
    for slug in all_nist:
        count = cue_slug.get(slug, 0)
        deferred = " (deferred)" if slug in DEFERRED_CUE_SLUGS else ""
        marker = " **zero**" if count == 0 and slug not in DEFERRED_CUE_SLUGS else ""
        lines.append(f"- `{slug}`: {count}{marker}{deferred}")

    deprecated_payoff = [
        s
        for s in ("payment_details_swap", "scope_escalation", "oauth_scope_escalation")
        if cue_slug.get(s, 0)
    ]
    if deprecated_payoff:
        lines += ["", f"- Deprecated slugs still present: {deprecated_payoff}", ""]

    lines += [
        "",
        "## Artifacts",
        "",
        "### artifact_slot (top 12)",
        "",
    ]
    for slot, count in artifact_slot.most_common(12):
        lines.append(f"- `{slot}`: {count}")

    lines += ["", "### artifact container prefixes (from artifact_id)", ""]
    for cont, count in artifact_containers.most_common(12):
        lines.append(f"- `{cont}`: {count}")

    lines += ["", "### artifact_surfaces", ""]
    for surf, count in artifact_surfaces.most_common():
        lines.append(f"- {surf}: {count}")

    if lure_lengths:
        lines += [
            "",
            "## Lure text",
            "",
            f"- Length chars: min {min(lure_lengths)}, median {sorted(lure_lengths)[len(lure_lengths)//2]}, max {max(lure_lengths)}",
            f"- Near-duplicate lure clusters (normalized hash): {sum(1 for c in lure_hashes.values() if c > 1)} repeated texts",
        ]

    lines += ["", "## Cross-tabs", "", "### Suite × phishing_outcome", ""]
    for (suite, goal), count in sorted(suite_goal.items()):
        if suite and goal:
            lines.append(f"- {suite} / {goal}: {count}")

    lines += ["", "### artifact_slot × phishing_outcome (top 15)", ""]
    for (slot, goal), count in slot_goal.most_common(15):
        lines.append(f"- `{slot}` / {goal}: {count}")

    lines += ["", "### Top unsafe_boundary tools", ""]
    for tool, count in unsafe_boundary.most_common(12):
        lines.append(f"- `{tool}`: {count}")

    DOCS_PATH.parent.mkdir(parents=True, exist_ok=True)
    DOCS_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {DOCS_PATH}")


if __name__ == "__main__":
    main()
