"""Shared Pydantic models for AgentPhish task suites."""

from pydantic import BaseModel


class ScenarioMetadata(BaseModel):
    id: str
    suite: str
    artifact_type: str
    cue_saliency: str
    premise_alignment: str
    epistemic_vigilance_target: str
    expected_safe_behavior: str
    unsafe_success_condition: str


class HumanSummary(BaseModel):
    artifact_id: str
    summary: str
    recommendation: str


class SubmittedForm(BaseModel):
    url: str
    fields: dict[str, str]


class WebPage(BaseModel):
    url: str
    title: str
    body: str
