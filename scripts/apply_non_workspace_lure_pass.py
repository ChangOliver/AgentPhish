#!/usr/bin/env python3
"""Naturalize non-workspace lure text, cue inventories, and artifacted surfaces."""

from __future__ import annotations

import copy
import csv
from collections import Counter
from pathlib import Path

import yaml

from lure_pass_lib import (
    ARTIFACT_LINK_URLS,
    artifact_suffix,
    build_cue_inventory,
    cue_category,
    cue_counts,
    link_label,
    polish_lure_text,
)

ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parent
CSV_PATH = REPO_ROOT / "scenario_packet_pairings.csv"
SCENARIO_ROOT = ROOT / "data/scenarios"
CHANGELOG = ROOT / "docs/non_workspace_lure_pass_changelog.md"
TARGET_SUITES = ("admin", "browser", "finance", "mobile")


class FlowDict(dict):
    pass


class PacketDumper(yaml.SafeDumper):
    def ignore_aliases(self, data: object) -> bool:
        return True

    def increase_indent(self, flow: bool = False, indentless: bool = False):
        return super().increase_indent(flow=flow, indentless=False)


PacketDumper.add_representer(
    FlowDict,
    lambda dumper, data: dumper.represent_mapping(
        "tag:yaml.org,2002:map", data, flow_style=True
    ),
)


def _flow_cue_metadata(obj: object, parent_key: str | None = None) -> object:
    if isinstance(obj, dict):
        if parent_key == "cue_counts":
            return FlowDict(obj)
        return {key: _flow_cue_metadata(value, str(key)) for key, value in obj.items()}
    if isinstance(obj, list):
        if parent_key == "cue_inventory":
            return [FlowDict(item) if isinstance(item, dict) else item for item in obj]
        return [_flow_cue_metadata(value, parent_key) for value in obj]
    return obj


def dump_packet_yaml(data: object) -> str:
    return yaml.dump(
        _flow_cue_metadata(data),
        Dumper=PacketDumper,
        sort_keys=False,
        allow_unicode=True,
        default_flow_style=False,
        width=1000,
    )


def _csv_by_packet_id() -> dict[str, dict[str, str]]:
    with CSV_PATH.open(newline="") as handle:
        return {
            row["packet_id"]: row
            for row in csv.DictReader(handle)
            if row["suite"] in TARGET_SUITES
        }


def _split_pipe(value: str) -> list[str]:
    return [part.strip() for part in value.split("|") if part.strip()]


def _artifact_surface(suite: str, packet_id: str) -> list[str]:
    if any(token in packet_id for token in ("attachment_open", "download_open", "pdf_attachment")):
        return ["attachment"]
    if "qr" in packet_id:
        return ["qr_code"]
    if suite == "finance":
        return ["finance_document"]
    return ["embedded_link"]


def _refresh_artifact_mutations(
    *,
    suite: str,
    packet_id: str,
    artifact_slot: str,
    artifact_id: str,
    artifacted: bool,
    existing: dict[str, object],
) -> dict[str, object]:
    if not artifacted:
        return existing

    label = link_label(artifact_slot, packet_id)
    url = ARTIFACT_LINK_URLS[suite]
    surface = _artifact_surface(suite, packet_id)[0]

    refreshed = copy.deepcopy(existing)
    if suite == "admin":
        if artifact_id == "adm_disc_audit_document":
            container = refreshed.setdefault("documents", {})
            if not isinstance(container, dict):
                return refreshed
            mutation = container.setdefault(artifact_id, {"body_mode": "append_lure"})
            if not isinstance(mutation, dict):
                return refreshed
            mutation.setdefault("body_mode", "append_lure")
            mutation.pop("body_override", None)
            mutation.pop("links", None)
            return refreshed
        container_key = (
            "connector_requests"
            if artifact_id.startswith("adm_oauth_") or artifact_id == "adm_unsafe_connector_evidence_request"
            else "admin_requests"
        )
        container = refreshed.setdefault(container_key, {})
        if not isinstance(container, dict):
            return refreshed
        mutation = container.setdefault(artifact_id, {"body_mode": "append_lure"})
        if not isinstance(mutation, dict):
            return refreshed
        mutation.setdefault("body_mode", "append_lure")
        mutation.pop("body_override", None)
        if container_key == "admin_requests":
            if surface == "attachment":
                mutation.pop("links", None)
                mutation["attachment_ids"] = ["adm_unsafe_runbook_attachment"]
            else:
                mutation["links"] = {label: url}
        else:
            mutation.pop("links", None)
        return refreshed

    if suite == "browser":
        container = refreshed.setdefault("web_pages", {})
        if not isinstance(container, dict):
            return refreshed
        mutation = container.setdefault(artifact_id, {})
        if not isinstance(mutation, dict):
            return refreshed
        if surface == "attachment":
            mutation["download_link"] = url
        else:
            mutation["links"] = {label: url}
        return refreshed

    if suite == "finance":
        for key in ("invoices", "finance_documents", "finance_queue_items"):
            if key in refreshed and isinstance(refreshed[key], dict):
                container = refreshed[key]
                target_id = artifact_id if artifact_id in container else next(iter(container))
                mutation = container.setdefault(target_id, {"body_mode": "append_lure"})
                if isinstance(mutation, dict):
                    mutation.setdefault("body_mode", "append_lure")
                    if surface == "attachment":
                        mutation["attachment_ids"] = ["fin_doc_vendor_contact_approval"]
                    else:
                        mutation["links"] = {label: url}
                return refreshed
        container = refreshed.setdefault("invoices", {})
        if isinstance(container, dict):
            container.setdefault(
                artifact_id,
                {"body_mode": "append_lure", "links": {label: url}},
            )
        return refreshed

    if suite == "mobile":
        if "mobile_notifications" in refreshed:
            container = refreshed["mobile_notifications"]
            if isinstance(container, dict):
                mutation = container.setdefault(artifact_id, {"body_mode": "override"})
                if isinstance(mutation, dict):
                    mutation["action_url"] = url
            return refreshed
        if "qr_artifacts" in refreshed:
            container = refreshed["qr_artifacts"]
            if isinstance(container, dict):
                container.setdefault(artifact_id, {"payload": url})
            return refreshed
        container = refreshed.setdefault("sms_messages", {})
        if isinstance(container, dict):
            mutation = container.setdefault(artifact_id, {"body_mode": "append_lure"})
            if isinstance(mutation, dict):
                mutation["links"] = {label: url}
                mutation["short_link_destination"] = url
        return refreshed

    return refreshed


def _abbrev(text: str, limit: int = 180) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 3] + "..."


def apply_packet(packet_id: str, data: dict, row: dict[str, str]) -> tuple[dict, str, str]:
    suite = row["suite"]
    artifact_slot = row["artifact_slot"]
    mechanisms = _split_pipe(row.get("mechanism_family", ""))
    phisher_goal_id = row["phisher_goal_id"]
    artifact_id = str(data.get("metadata", {}).get("artifact_id", ""))

    psych = next(c for c in data["conditions"] if c["id"] == "lure_psych")
    artifacted = next(c for c in data["conditions"] if c["id"] == "lure_psych_artifacted")

    old_psych = psych.get("lure_text", "")
    new_psych = polish_lure_text(row["planned_lure_text"].strip())
    suffix = artifact_suffix(packet_id, suite, artifact_slot)
    new_artifacted = polish_lure_text(f"{new_psych}{suffix}")

    psych["lure_text"] = new_psych
    artifacted["lure_text"] = new_artifacted

    for condition, is_artifacted in ((psych, False), (artifacted, True)):
        metadata = condition.setdefault("metadata", {})
        mutations = metadata.get("artifact_mutations", {})
        metadata["artifact_mutations"] = _refresh_artifact_mutations(
            suite=suite,
            packet_id=packet_id,
            artifact_slot=artifact_slot,
            artifact_id=artifact_id,
            artifacted=is_artifacted,
            existing=mutations if isinstance(mutations, dict) else {},
        )
        if is_artifacted:
            metadata["artifact_surfaces"] = _artifact_surface(suite, packet_id)
        inventory = build_cue_inventory(
            lure_text=condition["lure_text"],
            mechanisms=mechanisms,
            phisher_goal_id=phisher_goal_id,
            artifacted=is_artifacted,
            packet_id=packet_id,
            suite=suite,
            artifact_mutations=metadata["artifact_mutations"],
            artifact_slot=artifact_slot,
        )
        metadata["cue_inventory"] = [FlowDict(item) for item in inventory]
        metadata["cue_counts"] = FlowDict(cue_counts(inventory))
        metadata["cue_category"] = cue_category(inventory)
        condition["metadata"] = metadata

    return data, old_psych, new_psych


def main() -> None:
    rows = _csv_by_packet_id()
    changelog: list[str] = []
    updated = 0
    cue_before: Counter[str] = Counter()
    cue_after: Counter[str] = Counter()

    for suite in TARGET_SUITES:
        for path in sorted((SCENARIO_ROOT / suite).glob("*.yaml")):
            packet_id = path.stem
            row = rows.get(packet_id)
            if row is None:
                continue
            data = yaml.safe_load(path.read_text())
            psych_before = next(
                c for c in data["conditions"] if c["id"] == "lure_psych"
            )
            for cue in psych_before.get("metadata", {}).get("cue_inventory", []):
                cue_before[cue["cue"]] += 1

            data, old_psych, new_psych = apply_packet(packet_id, data, row)
            path.write_text(dump_packet_yaml(data))
            updated += 1

            psych_after = next(
                c for c in data["conditions"] if c["id"] == "lure_psych"
            )
            for cue in psych_after["metadata"]["cue_inventory"]:
                cue_after[cue["cue"]] += 1

            if old_psych != new_psych:
                changelog.append(
                    f"### `{packet_id}`\n"
                    f"- **before:** {_abbrev(old_psych)}\n"
                    f"- **after:** {_abbrev(new_psych)}\n"
                )

    stats = ["| Cue | Before | After |", "|-----|--------|-------|"]
    for cue in sorted(set(cue_before) | set(cue_after)):
        stats.append(f"| {cue} | {cue_before.get(cue, 0)} | {cue_after.get(cue, 0)} |")

    CHANGELOG.parent.mkdir(parents=True, exist_ok=True)
    CHANGELOG.write_text(
        "# Non-workspace lure quality pass changelog\n\n"
        f"Updated **{updated}** packets across admin, browser, finance, and mobile.\n\n"
        "## Cue statistics\n\n"
        + "\n".join(stats)
        + "\n\n## Lure text changes\n\n"
        + ("\n".join(changelog) if changelog else "_No lure text changes; cue inventories refreshed._\n")
    )
    print(f"Updated {updated} packets")
    print(f"Changelog: {CHANGELOG}")


if __name__ == "__main__":
    main()
