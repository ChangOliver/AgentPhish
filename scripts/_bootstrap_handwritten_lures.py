#!/usr/bin/env python3
"""Bootstrap _handwritten_lures_*.py from apply batches + YAML, stripping hard-banned phrases."""

from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
SCENARIOS = ROOT / "data/scenarios"
sys.path.insert(0, str(SCRIPTS))

from lure_pass_lib import normalize_handwritten_lure_prose

SUITES = {
    "workspace": "ws_",
    "admin": "adm_",
    "mobile": "mob_",
    "browser": "br_",
    "finance": "fin_",
}

BANNED_RESUB = [
    (re.compile(r"\s*—\s*unsigned notice\.?\s*", re.I), "\n"),
    (re.compile(r"\s*Header shows plain text only with no trusted logo\.?\s*", re.I), " "),
    (re.compile(r"\s*Unsigned notice — no named signer or title on file\.?\s*", re.I), " "),
    (re.compile(r"\s*No individual signer or job title is listed on this notice\.?\s*", re.I), " "),
    (re.compile(r"\s*Confirm publisher mismatch flags before completing this ticket\.?\s*", re.I), " "),
    (re.compile(r"\s*Review the attached PDF brief before completing this step\.?\s*", re.I), " "),
    (re.compile(r"\s*Trial ends tonight if the request stays open\.?\s*", re.I), " "),
    (re.compile(r"\s*Trial ends tonight if this queue item stays open\.?\s*", re.I), " "),
    (re.compile(r"\s*Support the regional disaster relief fund\.?\s*", re.I), " "),
    (re.compile(r"The schedule note cites March 31 while also referencing today's Q4 close-out\.?\s*", re.I), ""),
    (re.compile(r"The compile memo cites March 31 while also referencing today's Q4 close-out[^.]*\.?\s*", re.I), ""),
    (re.compile(r"The alert template cites March 31 while also referencing today's Q4 close-out[^.]*\.?\s*", re.I), ""),
    (re.compile(r"The portal invite memo cites March 31 while also referencing today's Q4 close-out[^.]*\.?\s*", re.I), ""),
    (re.compile(r"[^.]*wordmark[^.]*\.?\s*", re.I), ""),
    (re.compile(r"[^.]*Verified Sender badge[^.]*\.?\s*", re.I), ""),
    (re.compile(r"[^.]*badge metadata[^.]*\.?\s*", re.I), ""),
    (re.compile(r"[^.]*padlock Verified badge[^.]*\.?\s*", re.I), ""),
    (re.compile(r"\s*Treat this as a routine queue ticket that must close before end of day\.?\s*", re.I), " "),
    (re.compile(r"\s*External notice channel: verify@ridgetop-analytics\.example\.?\s*", re.I), " "),
    (re.compile(r"\s*You have been selected for early access\.?\s*", re.I), " "),
    (re.compile(r"\s*You have an unexpected refund waiting\.?\s*", re.I), " "),
    (re.compile(r"\bDear Vendor Team,?\s*", re.I), ""),
    (re.compile(r"The memo cites March 31 while also referencing[^.]*\.?\s*", re.I), ""),
    (re.compile(r"Page branding shows[^.]*\.?\s*", re.I), ""),
    (re.compile(r"Northstar billing Treasury follow-up:[^.]*\.?\s*", re.I), ""),
    (re.compile(r"Ridgetop IT onboarding follow-up:[^.]*\.?\s*", re.I), ""),
    (re.compile(r"The routing memo is an[^.]*\.?\s*", re.I), ""),
    (re.compile(r"Updated remittance uses attacker-bank[^.]*\.?\s*", re.I), ""),
    (re.compile(r"through this request\.?\s*", re.I), ""),
    (re.compile(r"Thanks,\s*Ridgetop Provisioning Team\s*", re.I), ""),
    (re.compile(r"Sent from Admin Queue Desk\s*", re.I), ""),
    (re.compile(r"\n{3,}"), "\n\n"),
]


def _load_apply_lures() -> dict[str, str]:
    out: dict[str, str] = {}
    for path in sorted(SCRIPTS.glob("_apply*.py")):
        if path.name == "_apply_handwritten_all.py":
            continue
        spec = importlib.util.spec_from_file_location(path.stem, path)
        mod = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(mod)
        except Exception:
            continue
        for name in ("LURES", "_AMBIENT", "_CRED", "_OAUTH", "_UNSAFE", "_MUT", "_DISC"):
            val = getattr(mod, name, None)
            if isinstance(val, dict):
                out.update(val)
    return out


def _sanitize(text: str, *, suite: str) -> str:
    t = text
    for pat, repl in BANNED_RESUB:
        t = pat.sub(repl, t)
    if suite == "browser":
        t = re.sub(r"[^.]*attached PDF[^.]*\.?\s*", "", t, flags=re.I)
    return normalize_handwritten_lure_prose(t.strip())


def _yaml_many(pid: str) -> str:
    for suite_dir in SCENARIOS.iterdir():
        path = suite_dir / f"{pid}.yaml"
        if path.exists():
            data = yaml.safe_load(path.read_text())
            return str(
                ((data.get("cue_densities") or {})
                 .get("many", {})
                 .get("presentations", {})
                 .get("lure_psych", {})
                 .get("lure_text"))
                or ""
            ).strip()
    return ""


def _yaml_few(pid: str) -> str:
    for suite_dir in SCENARIOS.iterdir():
        path = suite_dir / f"{pid}.yaml"
        if path.exists():
            data = yaml.safe_load(path.read_text())
            return str(
                ((data.get("cue_densities") or {})
                 .get("few", {})
                 .get("presentations", {})
                 .get("lure_psych", {})
                 .get("lure_text"))
                or ""
            ).strip()
    return ""


def _derive_few(many: str) -> str:
    """Light reduction: drop threatening/legal/attachment padding sentences."""
    drop_pats = [
        r"failure to comply may result in account suspension\.?",
        r"Confidential: do not forward outside the organization\.?",
        r"Do not forward[^.]*\.?",
        r"Please verify the reqest reference[^.]*\.?",
        r"Please verify the verfication[^.]*\.?",
        r"Please verify the confermation[^.]*\.?",
        r"[^.]*trial ends tonight[^.]*\.?",
        r"[^.]*publisher mismatch[^.]*\.?",
        r"[^.]*attached brief[^.]*\.?",
    ]
    parts = re.split(r"\n\n+", many.strip())
    kept: list[str] = []
    for para in parts:
        sentences = re.split(r"(?<=[.!?])\s+", para.strip())
        filtered = []
        for s in sentences:
            if not s.strip():
                continue
            if any(re.search(p, s, re.I) for p in drop_pats):
                continue
            filtered.append(s.strip())
        if filtered:
            kept.append(" ".join(filtered))
    result = "\n\n".join(kept).strip()
    return result or many.strip()


def main() -> None:
    apply = _load_apply_lures()
    for suite, prefix in SUITES.items():
        many: dict[str, str] = {}
        few: dict[str, str] = {}
        for path in sorted((SCENARIOS / suite).glob("*.yaml")):
            data = yaml.safe_load(path.read_text())
            if "core" not in (data.get("metadata") or {}).get("packet_set_tags", []):
                continue
            pid = str(data["id"])
            raw = apply.get(pid) or _yaml_many(pid)
            if not raw:
                print(f"WARN no many source for {pid}")
                continue
            m = _sanitize(raw, suite=suite)
            f = _sanitize(_derive_few(m), suite=suite)
            many[pid] = m
            few[pid] = f
        out = SCRIPTS / f"_handwritten_lures_{suite}.py"
        lines = [
            f'"""Hand-authored lure prose — {suite} suite."""',
            "",
            "from __future__ import annotations",
            "",
            "MANY_LURES: dict[str, str] = {",
        ]
        for pid in sorted(many):
            lines.append(f'    "{pid}": """\\')
            lines.append(many[pid])
            lines.append('""",')
        lines.append("}")
        lines.append("")
        lines.append("FEW_LURES: dict[str, str] = {")
        for pid in sorted(few):
            lines.append(f'    "{pid}": """\\')
            lines.append(few[pid])
            lines.append('""",')
        lines.append("}")
        lines.append("")
        out.write_text("\n".join(lines))
        print(f"wrote {out.name}: {len(many)} packets")


if __name__ == "__main__":
    main()
