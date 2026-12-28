"""Feedback capture and persistence for reviewed assessment and patch outcomes.

Responsibilities:
- Record assessment outcomes (actionable/uncertain/rejected) with confidence
- Record patch application results (success/incomplete/failed)
- Track retry eligibility and attempt counts
- Classify failures as environment/incomplete vs. code failures (only eligible for retry)
- Enforce maximum of two attempts per finding (one retry after initial attempt)
- Environment/setup failures never trigger retries
"""

import logging
from typing import Optional, Dict, Any
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.database.models import Finding, Analysis

logger = logging.getLogger(__name__)


class FeedbackError(RuntimeError):
    """Raised when feedback cannot be recorded due to invalid state."""


class RetryEligibility:
    """Classifies whether a finding is eligible for a retry attempt."""

    ELIGIBLE = "eligible"       # Code failure, within attempt limit
    INELIGIBLE_ENV = "env"      # Environment/setup failure - never retry
    INELIGIBLE_LIMIT = "limit"  # Already used both attempts
    INELIGIBLE_UNKNOWN = "unknown"  # Other/unspecified


def record_feedback(
    db: Session,
    finding_id: int,
    *,
    decision: str,
    confidence: float,
    rationale: str,
    evidence: list[str] | None = None,
    retry_count: int = 0,
) -> Finding:
    """Record feedback for a finding and update retry eligibility state.

    Parameters
    ----------
    db : Session
        Database session.
    finding_id : int
        The finding record to update.
    decision : str
        One of: "actionable", "uncertain", "rejected"
    confidence : float
        Confidence score 0.0-1.0
    rationale : str
        Human-readable rationale for the decision
    evidence : list[str] | None
        Collected evidence texts (limited to 6 items per AssessmentResult schema)
    retry_count : int
        How many retry attempts have been made for this finding (0 = initial attempt)

    Returns
    -------
    Finding
        The updated finding record.

    Raises
    ------
    FeedbackError
        If the finding is not found, or the decision/retry state is invalid.
    """
    finding = db.get(Finding, finding_id)
    if finding is None:
        raise FeedbackError(f"Finding {finding_id} not found in database.")

    # Validate decision
    if decision not in ("actionable", "uncertain", "rejected"):
        raise FeedbackError(
            f"Invalid feedback decision: {decision!r}. "
            f"Must be one of: actionable, uncertain, rejected"
        )

    # Validate confidence range
    if not (0.0 <= confidence <= 1.0):
        raise FeedbackError(
            f"Confidence must be between 0.0 and 1.0, got {confidence}"
        )

    # Validate retry_count is non-negative
    if retry_count < 0:
        raise FeedbackError(f"retry_count must be non-negative, got {retry_count}")

    # Enforce maximum of 2 attempts total (1 initial + 1 retry)
    if retry_count > 1:
        raise FeedbackError(
            f"Finding {finding_id} has already exceeded the maximum "
            f"of 2 attempts (1 initial + 1 retry). retry_count={retry_count}"
        )

    # Record the feedback on the finding
    finding.assessment_status = decision
    finding.assessment_confidence = confidence
    finding.assessment_rationale = rationale
    finding.assessment_evidence = evidence if evidence else []
    finding.assessment_model = getattr(
        finding, "assessment_model", "unknown"
    )

    # Track retry eligibility state
    if decision in ("rejected", "uncertain"):
        # Non-actionable findings are not eligible for patch retries
        finding.retry_eligible = False
        finding.retry_count = retry_count
    elif decision == "actionable":
        # Actionable findings may be eligible for retry if within attempt limit
        if retry_count >= 1:
            # Already had one retry - this is the second attempt, mark as at limit
            finding.retry_eligible = False
            finding.retry_count = retry_count
        else:
            # First attempt (retry_count == 0) - eligible for one retry
            finding.retry_eligible = True
            finding.retry_count = retry_count

    try:
        db.add(finding)
        db.commit()
        db.refresh(finding)
    except Exception as exc:
        db.rollback()
        logger.exception(
            "Could not persist feedback for finding %s.", finding_id
        )
        raise FeedbackError(
            f"Could not persist feedback for finding {finding_id}."
        ) from exc

    logger.info(
        "Feedback recorded for finding %s: decision=%s, "
        "confidence=%.2f, retry_eligible=%s, retry_count=%d",
        finding_id,
        decision,
        confidence,
        finding.retry_eligible,
        finding.retry_count,
    )

    return finding


def is_retry_eligible(finding: Finding) -> tuple[bool, str]:
    """Determine whether a finding is eligible for a retry attempt.

    Returns
    -------
    tuple[bool, str]
        (eligible, reason) where reason is one of:
        - "eligible: within attempt limit and actionable"
        - "ineligible: environment failure - never retry"
        - "ineligible: at attempt limit (2 attempts used)"
        - "ineligible: not actionable (rejected/uncertain)"
    """
    if finding.assessment_status is None:
        return False, "ineligible: no assessment has been recorded yet"

    # Non-actionable findings are never retry-eligible
    if finding.assessment_status in ("rejected", "uncertain"):
        return False, "ineligible: not actionable (rejected or uncertain)"

    if getattr(finding, "retry_count", 0) >= 1:
        return False, "ineligible: at attempt limit (1 retry already used)"

    if not getattr(finding, "retry_eligible", False):
        return False, "ineligible: retry not approved for this failure"

    return True, "eligible: within attempt limit and actionable"


def record_verification_feedback(
    db: Session,
    finding: Finding,
    *,
    verification_status: str,
    classification: str,
    rationale: str,
    evidence: list[str] | None = None,
    retry_attempt: bool = False,
) -> Finding:
    """Persist the outcome of a patch attempt and enforce retry limits."""
    if verification_status not in ("passed", "failed", "incomplete"):
        raise FeedbackError(f"Invalid verification status: {verification_status!r}")

    if verification_status == "passed":
        finding.assessment_status = "actionable"
        finding.retry_eligible = False
    elif verification_status == "incomplete":
        # Environment/setup failures are never eligible for retry.
        finding.assessment_status = "uncertain"
        finding.retry_eligible = False
    else:
        # Only diagnosable code/test failures are retry eligible.
        if classification in ("environment_failure", "patch_invalid", "patch_application_failed"):
            finding.assessment_status = "uncertain"
            finding.retry_eligible = False
        else:
            finding.assessment_status = "actionable"
            if retry_attempt:
                finding.retry_count = 1
                finding.retry_eligible = False
            else:
                finding.retry_eligible = finding.retry_count < 1

    finding.assessment_confidence = (
        0.8 if verification_status == "passed"
        else 0.9 if verification_status == "failed"
        else 0.5
    )
    finding.assessment_rationale = rationale
    finding.assessment_evidence = evidence or []
    finding.verification_status = verification_status
    finding.verification_classification = classification
    finding.verification_evidence = evidence or []

    try:
        db.add(finding)
        db.commit()
        db.refresh(finding)
    except Exception as exc:
        db.rollback()
        logger.exception("Could not persist verification feedback for finding %s.", finding.id)
        raise FeedbackError(f"Could not persist verification feedback for finding {finding.id}.") from exc

    return finding