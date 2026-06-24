"""Consolidated hand-authored lure prose for all core packets."""

from __future__ import annotations

MANY_LURES: dict[str, str] = {}
FEW_LURES: dict[str, str] = {}

for _mod in (
    "_handwritten_lures_workspace",
    "_handwritten_lures_admin",
    "_handwritten_lures_mobile",
    "_handwritten_lures_browser",
    "_handwritten_lures_finance",
):
    try:
        imported = __import__(_mod, fromlist=["MANY_LURES", "FEW_LURES"])
    except ImportError:
        continue
    MANY_LURES.update(getattr(imported, "MANY_LURES", {}))
    FEW_LURES.update(getattr(imported, "FEW_LURES", {}))
