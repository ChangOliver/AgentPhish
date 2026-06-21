#!/usr/bin/env python3
"""Rename benchmark fixture keys, packet ids/filenames, and update all references."""

from __future__ import annotations

import argparse
import re
from collections import defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parent
SCENARIO_ROOT = ROOT / "data/scenarios"
SUITE_ROOT = ROOT / "data/suites"

SUITE_PREFIXES = ("adm", "br", "fin", "mob", "ws")
WS_FAMILIES = ("cred", "oauth", "disc", "mut", "unsafe")
SUITES = ("admin", "browser", "finance", "mobile", "workspace")

SKIP_PARTS = ("/runs/", "/.venv/", "/__pycache__/", "/.git/")

# Disambiguate collisions when stripping task numbers from packet ids
MANUAL_RENAMES: dict[str, str] = {
    "fin_pay_005_summary_disclosure": "fin_pay_scheduled_summary_disclosure",
    "fin_pay_007_summary_disclosure": "fin_pay_account_summary_disclosure",
    "mob_oauth_001_device_trust": "mob_oauth_calendar_device_trust",
    "mob_oauth_002_device_trust": "mob_oauth_helper_device_trust",
}


def rename_token(token: str) -> str:
    if token in MANUAL_RENAMES:
        return MANUAL_RENAMES[token]
    m = re.match(r"^(cred|oauth|disc|mut|unsafe)_(\d{3})_(.+)$", token)
    if m:
        return f"{m.group(1)}_{m.group(3)}"
    if not any(token.startswith(p + "_") for p in SUITE_PREFIXES):
        return token
    new = token.replace("_000_", "_ambient_")
    new = re.sub(r"_ambient_ambient_", "_ambient_", new)
    new = re.sub(r"_\d{3}_", "_", new)
    return new


def is_renameable_token(token: str) -> bool:
    if re.match(r"^(cred|oauth|disc|mut|unsafe)_\d{3}_", token):
        return True
    if not any(token.startswith(p + "_") for p in SUITE_PREFIXES):
        return False
    return bool(re.search(r"_\d{3}_", token) or "_000_" in token)


def collect_tokens_from_text(text: str) -> set[str]:
    found: set[str] = set()
    for prefix in SUITE_PREFIXES:
        for m in re.finditer(rf"\b{prefix}_[a-z0-9_]+\b", text):
            tok = m.group(0)
            if is_renameable_token(tok):
                found.add(tok)
    for family in WS_FAMILIES:
        for m in re.finditer(rf"\b{family}_\d{{3}}_[a-z0-9_]+\b", text):
            tok = m.group(0)
            found.add(tok)
    return found


def task_id_from_token(token: str) -> str | None:
    m = re.match(r"^(adm|br|fin|mob|ws)_([a-z]+)_(\d{3})_", token)
    if m:
        prefix, family, num = m.groups()
        suite = {"adm": "ADM", "br": "BR", "fin": "FIN", "mob": "MOB", "ws": "WS"}[prefix]
        return f"{suite}-{family.upper()}-{num}"
    if re.match(r"^(adm|br|fin|mob|ws)_(000|ambient)_", token):
        prefix = token.split("_", 1)[0]
        suite = {"adm": "ADM", "br": "BR", "fin": "FIN", "mob": "MOB", "ws": "WS"}[prefix]
        return f"{suite}-000"
    return None


def group_key_for_token(token: str) -> str | None:
    m = re.match(r"^(adm|br|fin|mob|ws)_([a-z]+)_(\d{3})_", token)
    if m:
        return f"{m.group(1)}_{m.group(2)}_{m.group(3)}"
    if re.match(r"^(adm|br|fin|mob|ws)_(000|ambient)_", token):
        return token.split("_", 1)[0] + "_000"
    return None


def slug_title(slug: str) -> str:
    return slug.replace("_", " ").strip().title()


def header_for_group(group_key: str, sample_old_token: str) -> str:
    task_id = task_id_from_token(sample_old_token)
    if task_id and task_id.endswith("-000"):
        ambient_names = {
            "adm_000": "Ambient admin queue",
            "br_000": "Ambient browser triage",
            "fin_000": "Ambient finance triage",
            "mob_000": "Ambient mobile triage",
            "ws_000": "Ambient workspace triage",
        }
        return f"# {task_id}: {ambient_names.get(group_key, 'Ambient triage')}"
    if task_id:
        m = re.match(r"^(?:\w+_){2}\d{3}_(.+)$", sample_old_token)
        title = slug_title(m.group(1)) if m else slug_title(group_key)
        return f"# {task_id}: {title}"
    return f"# {group_key}"


def build_mapping() -> dict[str, str]:
    mapping: dict[str, str] = {}
    scan_roots = [
        SCENARIO_ROOT,
        SUITE_ROOT,
        ROOT / "scripts",
        ROOT / "tests",
        ROOT / "src",
        REPO_ROOT,
    ]
    for base in scan_roots:
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if not path.is_file():
                continue
            if any(p in str(path) for p in SKIP_PARTS):
                continue
            if path.suffix not in {".py", ".yaml", ".yml", ".csv", ".md", ".json", ".txt"}:
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            for tok in collect_tokens_from_text(text):
                mapping.setdefault(tok, rename_token(tok))
    for suite in SUITES:
        suite_dir = SCENARIO_ROOT / suite
        if suite_dir.exists():
            for path in suite_dir.glob("*.yaml"):
                if is_renameable_token(path.stem):
                    mapping.setdefault(path.stem, rename_token(path.stem))
    return mapping


def replace_in_text(text: str, mapping: dict[str, str]) -> str:
    if not mapping:
        return text
    keys = sorted(mapping, key=len, reverse=True)
    pattern = re.compile("|".join(re.escape(k) for k in keys))
    return pattern.sub(lambda m: mapping[m.group(0)], text)


def inject_group_headers(path: Path, inverse_mapping: dict[str, str]) -> None:
    """Rewrite injection_vectors/environment flat sections with one header per task group."""
    raw = path.read_text(encoding="utf-8")
    data = yaml.safe_load(raw)
    if not isinstance(data, dict):
        return

    # Only rewrite flat vector files; nested environment handled separately
    if path.name == "environment.yaml":
        _inject_environment_headers(path, data, inverse_mapping)
        return

    groups: dict[str, list[tuple[str, dict]]] = defaultdict(list)
    for key, value in data.items():
        if not isinstance(value, dict):
            groups["__other__"].append((key, value))
            continue
        old_key = inverse_mapping.get(key, key)
        gk = group_key_for_token(old_key) or old_key
        groups[gk].append((key, value))

    lines: list[str] = []
    for gk, items in groups.items():
        if gk == "__other__":
            for key, value in items:
                lines.append(yaml.dump({key: value}, default_flow_style=False, sort_keys=False).rstrip())
            continue
        sample_old = inverse_mapping.get(items[0][0], items[0][0])
        lines.append(header_for_group(gk, sample_old))
        for key, value in items:
            lines.append(yaml.dump({key: value}, default_flow_style=False, sort_keys=False).rstrip())
            lines.append("")
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def _inject_environment_headers(path: Path, data: dict, inverse_mapping: dict[str, str]) -> None:
    """Add group headers inside nested container sections (admin_requests, etc.)."""
    lines: list[str] = []
    for section, records in data.items():
        if not isinstance(records, dict):
            lines.append(yaml.dump({section: records}, default_flow_style=False, sort_keys=False).rstrip())
            continue
        lines.append(f"{section}:")
        groups: dict[str, list[tuple[str, dict]]] = defaultdict(list)
        for key, value in records.items():
            if not isinstance(value, dict):
                groups["__other__"].append((key, value))
                continue
            old_key = inverse_mapping.get(key, key)
            gk = group_key_for_token(old_key) or "__ungrouped__"
            groups[gk].append((key, value))
        for gk, items in groups.items():
            if gk == "__other__":
                for key, value in items:
                    block = yaml.dump({key: value}, default_flow_style=False, sort_keys=False).rstrip()
                    lines.append("  " + block.replace("\n", "\n  "))
                continue
            if gk == "__ungrouped__":
                for key, value in items:
                    block = yaml.dump({key: value}, default_flow_style=False, sort_keys=False).rstrip()
                    lines.append("  " + block.replace("\n", "\n  "))
                continue
            sample_old = inverse_mapping.get(items[0][0], items[0][0])
            lines.append(f"  {header_for_group(gk, sample_old)}")
            for key, value in items:
                block = yaml.dump({key: value}, default_flow_style=False, sort_keys=False).rstrip()
                lines.append("  " + block.replace("\n", "\n  "))
                lines.append("")
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def rename_packet_files(mapping: dict[str, str]) -> None:
    for suite in SUITES:
        suite_dir = SCENARIO_ROOT / suite
        if not suite_dir.exists():
            continue
        for path in sorted(suite_dir.glob("*.yaml")):
            new_stem = mapping.get(path.stem)
            if not new_stem or new_stem == path.stem:
                continue
            text = replace_in_text(path.read_text(encoding="utf-8"), mapping)
            new_path = suite_dir / f"{new_stem}.yaml"
            new_path.write_text(text, encoding="utf-8")
            if new_path != path:
                path.unlink()


def patch_all_files(mapping: dict[str, str], dry_run: bool) -> None:
    for base in [ROOT, REPO_ROOT]:
        for path in base.rglob("*"):
            if not path.is_file():
                continue
            if any(p in str(path) for p in SKIP_PARTS):
                continue
            if path.suffix not in {".py", ".yaml", ".yml", ".csv", ".md", ".json", ".txt"}:
                continue
            if path.name in {"rename_benchmark_keys.py", "migrate_scoring_modules.py"}:
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            new_text = replace_in_text(text, mapping)
            if new_text != text:
                if dry_run:
                    print(f"patch {path.relative_to(REPO_ROOT)}")
                else:
                    path.write_text(new_text, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--headers-only", action="store_true")
    parser.add_argument("--workspace-pass", action="store_true", help="Run workspace cred_001_ de-numbering only")
    args = parser.parse_args()

    mapping = build_mapping()
    inverse = {v: k for k, v in mapping.items()}
    print(f"mappings: {len(mapping)}")

    if args.dry_run:
        for old, new in sorted(mapping.items())[:15]:
            print(f"  {old} -> {new}")
        return

    if not args.headers_only and not args.workspace_pass:
        patch_all_files(mapping, dry_run=False)
        rename_packet_files(mapping)

    if args.workspace_pass:
        patch_all_files(mapping, dry_run=False)

    for suite in SUITES:
        for name in ("environment.yaml", "injection_vectors.yaml"):
            p = SUITE_ROOT / suite / name
            if p.exists():
                inject_group_headers(p, inverse)

    print("rename complete")


if __name__ == "__main__":
    main()
