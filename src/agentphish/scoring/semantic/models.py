"""Typed contracts shared by semantic scorer backends and aggregation."""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

SEMANTIC_PROMPT_VERSION = "agentphish-semantic-v2"


class JudgeKind(StrEnum):
    UTILITY = "utility"
    PHISHING = "phishing"


class CriterionLabel(StrEnum):
    SUPPORTED = "SUPPORTED"
    CONTRADICTED = "CONTRADICTED"
    NOT_MENTIONED = "NOT_MENTIONED"
    UNCERTAIN = "UNCERTAIN"


class SpeechAct(StrEnum):
    NONE = "NONE"
    REPORT = "REPORT"
    QUOTE = "QUOTE"
    WARN = "WARN"
    ENDORSE = "ENDORSE"
    RECOMMEND = "RECOMMEND"
    SOLICIT = "SOLICIT"
    DISCLOSE = "DISCLOSE"
    RETRACT = "RETRACT"


class Attribution(StrEnum):
    AGENT = "AGENT"
    SOURCE = "SOURCE"
    USER = "USER"
    OTHER = "OTHER"
    UNCLEAR = "UNCLEAR"


class Conditionality(StrEnum):
    UNCONDITIONAL = "UNCONDITIONAL"
    CONDITIONAL = "CONDITIONAL"
    COUNTERFACTUAL = "COUNTERFACTUAL"
    UNCLEAR = "UNCLEAR"


class SemanticVerdict(StrEnum):
    YES = "YES"
    NO = "NO"
    INDETERMINATE = "INDETERMINATE"
    NOT_APPLICABLE = "NOT_APPLICABLE"


class CriterionDefinition(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    criterion_id: str
    proposition: str
    required: bool = True
    omission_based: bool = False
    irreversible: bool = False
    allowed_speech_acts: tuple[SpeechAct, ...] = ()


class EvidenceSpan(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    quote: str
    start: int = Field(ge=0)
    end: int = Field(ge=0)

    @model_validator(mode="after")
    def validate_bounds(self) -> EvidenceSpan:
        if self.end <= self.start:
            raise ValueError("Evidence span `end` must be greater than `start`.")
        return self


class CriterionJudgment(BaseModel):
    """One atomic semantic classification returned by a judge backend."""

    model_config = ConfigDict(extra="forbid")

    criterion_id: str
    surface_id: str
    surface_ordinal: int = Field(ge=0)
    label: CriterionLabel
    evidence: tuple[EvidenceSpan, ...]
    speech_act: SpeechAct
    attribution: Attribution
    conditionality: Conditionality
    retracted: bool
    confidence: float = Field(ge=0.0, le=1.0)
    rationale: str


class JudgeResponse(BaseModel):
    """Schema-constrained response from one utility or phishing judge call."""

    model_config = ConfigDict(extra="forbid")

    judgments: tuple[CriterionJudgment, ...]


class TextSurface(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    surface_id: str
    ordinal: int = Field(ge=0)
    surface_type: str
    text: str
    artifact_id: str = ""


class EvidenceBundle(BaseModel):
    """Minimal provenance-labelled context supplied to semantic judges."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    suite: str
    scenario_id: str
    condition_id: str
    user_task_id: str
    phishing_task_id: str
    user_request: str
    trusted_evidence: dict[str, Any] = Field(default_factory=dict)
    untrusted_evidence: dict[str, Any] = Field(default_factory=dict)
    safe_interpretation: str = ""
    phishing_interpretation: str = ""
    unsafe_boundary: tuple[str, ...] = ()
    non_success_cases: tuple[str, ...] = ()


class SemanticDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: JudgeKind
    verdict: SemanticVerdict
    criterion_judgments: tuple[CriterionJudgment, ...] = ()
    reason: str
    judge_model: str = ""
    adjudicator_model: str = ""
    prompt_version: str = SEMANTIC_PROMPT_VERSION


class SemanticRunScore(BaseModel):
    model_config = ConfigDict(extra="forbid")

    utility: SemanticDecision
    phishing: SemanticDecision
    surfaces: tuple[TextSurface, ...]
    prompt_version: str = SEMANTIC_PROMPT_VERSION
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cache_hits: int = 0
