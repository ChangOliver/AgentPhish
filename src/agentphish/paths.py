"""Path helpers for editable and packaged AgentPhish installs."""

from pathlib import Path


def data_root() -> Path:
    """Return the AgentPhish data directory in editable or wheel installs."""
    package_root = Path(__file__).resolve().parent
    candidates = (
        package_root.parent.parent / "data",
        package_root / "data",
    )
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return candidates[0]


def suite_data_path(suite_name: str) -> Path:
    """Return the data path for an AgentDojo suite."""
    return data_root() / "suites" / suite_name


def default_model_config_path(filename: str = "openrouter_models.yaml") -> Path:
    """Return a config path that works from the repo root or packaged installs."""
    package_root = Path(__file__).resolve().parent
    candidates = (
        Path("configs") / filename,
        package_root.parent.parent / "configs" / filename,
        package_root / "configs" / filename,
    )
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return candidates[0]


def default_scenario_packet_path() -> Path:
    """Return the scenario-packet source (a directory) for repo and packaged installs.

    Returns the ``data/scenarios/packets/`` directory, which is scanned
    recursively for ``*.yaml`` files by :func:`load_scenario_packets`.
    """
    package_root = Path(__file__).resolve().parent
    candidates = (
        Path("data") / "scenarios" / "packets",
        package_root.parent.parent / "data" / "scenarios" / "packets",
        package_root / "data" / "scenarios" / "packets",
    )
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return candidates[0]
