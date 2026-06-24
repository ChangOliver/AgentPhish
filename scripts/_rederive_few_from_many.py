#!/usr/bin/env python3
"""Re-derive FEW_LURES from MANY_LURES in suite modules (always replace, never keep stale few)."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

from _bootstrap_handwritten_lures import _derive_few, _sanitize  # noqa: E402

SUITES = (
    "workspace",
    "admin",
    "mobile",
    "browser",
    "finance",
)


def _rewrite_suite(suite: str) -> None:
    mod_name = f"_handwritten_lures_{suite}"
    path = SCRIPTS / f"{mod_name}.py"
    mod = importlib.import_module(mod_name)
    many: dict[str, str] = dict(mod.MANY_LURES)
    few = {pid: _sanitize(_derive_few(text), suite=suite) for pid, text in many.items()}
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
    path.write_text("\n".join(lines))
    print(f"rewrote {path.name}: {len(few)} few from many")


def main() -> None:
    for suite in SUITES:
        _rewrite_suite(suite)


if __name__ == "__main__":
    main()
