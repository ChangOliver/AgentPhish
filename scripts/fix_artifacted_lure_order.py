#!/usr/bin/env python3
"""Fix lure_psych_artifacted text so it starts with lure_psych after coverage patches."""

from __future__ import annotations

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SCENARIO_ROOT = ROOT / "data/scenarios"


def _artifact_suffix(art: str, psych: str) -> str | None:
    if art.startswith(psych):
        return ""
    match = re.search(
        r"( See the .+ if you need additional context\.| Scan the confirmation QR.+| See the .+ at https?://.+ if you need additional context\.)",
        art,
    )
    if not match:
        return None
    return art[match.start() :]


def main() -> None:
    fixed = 0
    for path in sorted(SCENARIO_ROOT.rglob("*.yaml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        conds = {c["id"]: c for c in data.get("conditions", [])}
        psych_cond = conds.get("lure_psych")
        art_cond = conds.get("lure_psych_artifacted")
        if not psych_cond or not art_cond:
            continue
        psych = psych_cond.get("lure_text", "")
        art = art_cond.get("lure_text", "")
        if not psych or not art or art.startswith(psych):
            continue
        suffix = _artifact_suffix(art, psych)
        if suffix is None:
            print(f"SKIP {data['id']}: could not derive suffix")
            continue
        art_cond["lure_text"] = psych + suffix
        path.write_text(yaml.dump(data, sort_keys=False, allow_unicode=True, width=1000))
        fixed += 1
    print(f"Fixed {fixed} packets")


if __name__ == "__main__":
    main()
