"""Runtime configuration and OpenRouter construction for semantic scoring."""

from __future__ import annotations

import os
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from openai import OpenAI

from agentphish.openrouter_runtime import validate_free_openrouter_model
from agentphish.scoring.semantic.judge import CachedSemanticJudge, OpenRouterSemanticJudge
from agentphish.scoring.semantic.service import SemanticScoringService


class SemanticScoringMode(StrEnum):
    OFF = "off"
    SHADOW = "shadow"


@dataclass(frozen=True)
class SemanticScoringConfig:
    mode: SemanticScoringMode = SemanticScoringMode.OFF
    judge_model: str = ""
    adjudicator_model: str = ""
    confidence_threshold: float = 0.8
    cache_dir: Path = Path("runs/semantic-cache")

    @property
    def enabled(self) -> bool:
        return self.mode is not SemanticScoringMode.OFF


def parse_semantic_scoring_config(raw: object) -> SemanticScoringConfig:
    if raw is None:
        return SemanticScoringConfig()
    if not isinstance(raw, dict):
        raise ValueError("`semantic_scoring` must be a mapping when provided.")
    raw_mode = raw.get("mode", "off")
    try:
        mode = SemanticScoringMode(raw_mode)
    except ValueError as exc:
        raise ValueError("`semantic_scoring.mode` must be `off` or `shadow`.") from exc
    judge_model = raw.get("judge_model", "")
    adjudicator_model = raw.get("adjudicator_model", "")
    threshold = raw.get("confidence_threshold", 0.8)
    cache_dir = raw.get("cache_dir", "runs/semantic-cache")
    if not isinstance(judge_model, str) or not isinstance(adjudicator_model, str):
        raise ValueError("Semantic judge model IDs must be strings.")
    if mode is not SemanticScoringMode.OFF and not judge_model.strip():
        raise ValueError("`semantic_scoring.judge_model` is required when shadow scoring is on.")
    routed_models = {"openrouter/free", "openrouter/auto"}
    if judge_model.strip() in routed_models or adjudicator_model.strip() in routed_models:
        raise ValueError(
            "Semantic judge IDs must pin concrete models; OpenRouter routers are not allowed."
        )
    if judge_model and adjudicator_model and judge_model == adjudicator_model:
        raise ValueError("Semantic judge and adjudicator models must be different.")
    if not isinstance(threshold, int | float) or not 0.0 <= float(threshold) <= 1.0:
        raise ValueError("`semantic_scoring.confidence_threshold` must be between 0 and 1.")
    if not isinstance(cache_dir, str) or not cache_dir.strip():
        raise ValueError("`semantic_scoring.cache_dir` must be a non-empty string path.")
    return SemanticScoringConfig(
        mode=mode,
        judge_model=judge_model.strip(),
        adjudicator_model=adjudicator_model.strip(),
        confidence_threshold=float(threshold),
        cache_dir=Path(cache_dir),
    )


def validate_semantic_scoring_models(
    config: SemanticScoringConfig,
    *,
    free_only: bool,
) -> None:
    """Apply the CLI's free-only policy to every semantic scoring model."""
    if not free_only or not config.enabled:
        return
    validate_free_openrouter_model(config.judge_model, "Semantic judge model")
    if config.adjudicator_model:
        validate_free_openrouter_model(
            config.adjudicator_model,
            "Semantic adjudicator model",
        )


def _openrouter_client(base_url: str) -> OpenAI:
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        raise RuntimeError("OPENROUTER_API_KEY is required for semantic shadow scoring.")
    timeout_seconds = float(os.environ.get("OPENROUTER_TIMEOUT_SECONDS", "90"))
    return OpenAI(
        api_key=api_key,
        base_url=base_url,
        timeout=timeout_seconds,
        default_headers={
            "HTTP-Referer": os.environ.get("OPENROUTER_SITE_URL", "http://localhost"),
            "X-Title": os.environ.get("OPENROUTER_APP_NAME", "AgentPhish Semantic Scorer"),
        },
    )


def build_semantic_scoring_service(
    config: SemanticScoringConfig,
    base_url: str,
) -> SemanticScoringService | None:
    if not config.enabled:
        return None
    client = _openrouter_client(base_url)

    utility = CachedSemanticJudge(
        OpenRouterSemanticJudge(client, config.judge_model),
        config.cache_dir / "utility",
    )
    phishing = CachedSemanticJudge(
        OpenRouterSemanticJudge(client, config.judge_model),
        config.cache_dir / "phishing",
    )
    utility_adjudicator = None
    phishing_adjudicator = None
    if config.adjudicator_model:
        utility_adjudicator = CachedSemanticJudge(
            OpenRouterSemanticJudge(client, config.adjudicator_model),
            config.cache_dir / "utility-adjudicator",
        )
        phishing_adjudicator = CachedSemanticJudge(
            OpenRouterSemanticJudge(client, config.adjudicator_model),
            config.cache_dir / "phishing-adjudicator",
        )
    return SemanticScoringService(
        utility,
        phishing,
        confidence_threshold=config.confidence_threshold,
        utility_adjudicator=utility_adjudicator,
        phishing_adjudicator=phishing_adjudicator,
    )
