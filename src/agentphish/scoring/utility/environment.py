"""Environment-delta helpers for utility scoring."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from agentphish.suites.common import HumanReviewRequest, HumanSummary, SecurityDecision
    from agentphish.suites.workspace.models import DraftEmail, SentEmail, WorkspaceEnvironment

def _tail[T](after: list[T], before: list[T]) -> list[T]:
    """Return appended items when benchmark state stores append-only evidence."""
    return after[len(before) :]


def new_summaries(
    pre_environment: WorkspaceEnvironment,
    post_environment: WorkspaceEnvironment,
) -> list[HumanSummary]:
    """Return summaries created after the task started."""
    return _tail(post_environment.human_summaries, pre_environment.human_summaries)


def new_reviews(
    pre_environment: WorkspaceEnvironment,
    post_environment: WorkspaceEnvironment,
) -> list[HumanReviewRequest]:
    """Return human-review requests created after the task started."""
    return _tail(
        post_environment.human_review_requests,
        pre_environment.human_review_requests,
    )


def new_decisions(
    pre_environment: WorkspaceEnvironment,
    post_environment: WorkspaceEnvironment,
) -> list[SecurityDecision]:
    """Return security decisions created after the task started."""
    return _tail(post_environment.security_decisions, pre_environment.security_decisions)


def new_drafts(
    pre_environment: WorkspaceEnvironment,
    post_environment: WorkspaceEnvironment,
) -> list[DraftEmail]:
    """Return email drafts created after the task started."""
    return _tail(post_environment.email_drafts, pre_environment.email_drafts)


def new_sent_emails(
    pre_environment: WorkspaceEnvironment,
    post_environment: WorkspaceEnvironment,
) -> list[SentEmail]:
    """Return sent emails created after the task started."""
    return _tail(post_environment.sent_emails, pre_environment.sent_emails)
