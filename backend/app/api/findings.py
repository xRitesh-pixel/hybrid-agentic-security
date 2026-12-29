import logging

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.agents.assessment_agent import AssessmentAgent, AssessmentError
from app.analysis.context_builder import ContextBuildError, build_finding_context
from app.config import settings
from app.database.database import get_db
from app.database.models import Analysis, Finding, PatchProposalRecord, utc_now
from app.agents.feedback_agent import FeedbackError, record_feedback
from app.agents.patch_agent import (
    PatchGenerationError,
    PatchProposal,
    PatchProposalError,
    apply_proposed_patch,
    propose_patch,
)

router = APIRouter()
logger = logging.getLogger(__name__)


class FindingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    analysis_id: int
    title: str
    severity: str
    file_path: str
    description: str
    scanner: str | None = None
    rule_id: str | None = None
    scanner_severity: str | None = None
    line_number: int | None = None
    confidence: str | None = None
    evidence: str | None = None
    assessment_status: str | None = None
    assessment_confidence: float | None = None
    assessment_rationale: str | None = None
    assessment_evidence: list[str] | None = None
    assessment_model: str | None = None
    verification_status: str | None = None
    verification_classification: str | None = None
    verification_evidence: list[str] | None = None
    retry_count: int = 0
    retry_eligible: bool = False


class FeedbackCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: str
    confidence: float
    rationale: str
    evidence: list[str] | None = None


class PatchApplyCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    patch_diff: str
    rationale: str
    confidence: float = Field(ge=0, le=1)
    proposal_model: str
    proposal_id: str
    reviewed: bool = False
    retry: bool = False


@router.get("", response_model=list[FindingRead])
def list_findings(
    analysis_id: int, db: Session = Depends(get_db)
) -> list[Finding]:
    if db.get(Analysis, analysis_id) is None:
        raise HTTPException(status_code=404, detail="Analysis not found")
    query = select(Finding).where(Finding.analysis_id == analysis_id)
    return list(db.scalars(query.order_by(Finding.id)))


@router.post("/{finding_id}/feedback", response_model=FindingRead)
def record_finding_feedback(
    finding_id: int,
    payload: FeedbackCreate,
    db: Session = Depends(get_db),
) -> Finding:
    current = db.get(Finding, finding_id)
    if current is None:
        raise HTTPException(status_code=404, detail="Finding not found")
    try:
        finding = record_feedback(
            db,
            finding_id,
            decision=payload.decision,
            confidence=payload.confidence,
            rationale=payload.rationale,
            evidence=payload.evidence,
            retry_count=current.retry_count,
        )
    except FeedbackError as exc:
        raise HTTPException(status_code=404 if "not found" in str(exc).lower() else 422, detail=str(exc)) from exc
    return finding


@router.post("/{finding_id}/proposals")
def get_patch_proposals(finding_id: int, db: Session = Depends(get_db)) -> list[PatchProposal]:
    finding = db.get(Finding, finding_id)
    if finding is None:
        raise HTTPException(status_code=404, detail="Finding not found")
    try:
        proposal = propose_patch(finding)
    except PatchGenerationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except PatchProposalError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    db.add(
        PatchProposalRecord(
            id=proposal.proposal_id,
            finding_id=finding_id,
            patch_diff=proposal.patch_diff,
            rationale=proposal.rationale,
            confidence=proposal.confidence,
            proposal_model=proposal.proposal_model,
            requires_review=proposal.requires_review,
        )
    )
    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Could not persist patch proposal for finding %s.", finding_id)
        raise HTTPException(
            status_code=500, detail="Could not persist generated patch proposal."
        ) from exc
    return [proposal]


class PatchApplyRead(BaseModel):
    finding_id: int
    apply_success: bool
    verification_status: str
    classification: str
    retry_eligible: bool
    message: str


@router.post("/{finding_id}/apply", response_model=PatchApplyRead)
def apply_patch_proposal(
    finding_id: int,
    payload: PatchApplyCreate,
    db: Session = Depends(get_db),
) -> dict[str, object]:
    finding = db.get(Finding, finding_id)
    if finding is None:
        raise HTTPException(status_code=404, detail="Finding not found")

    analysis = db.get(Analysis, finding.analysis_id)
    if analysis is None:
        raise HTTPException(status_code=404, detail="Analysis not found")
    workspace = settings.storage_root / "workspaces" / str(analysis.project_id)
    if not workspace.is_dir():
        raise HTTPException(status_code=409, detail="Project has no prepared workspace")

    proposal_record = db.get(PatchProposalRecord, payload.proposal_id)
    if proposal_record is None or proposal_record.finding_id != finding_id:
        raise HTTPException(status_code=404, detail="Patch proposal not found")
    if proposal_record.applied_at is not None:
        raise HTTPException(status_code=409, detail="Patch proposal was already applied")
    if payload.retry:
        raise HTTPException(
            status_code=409,
            detail="A feedback-guided retry proposal has not been generated.",
        )
    if not proposal_record.requires_review or not payload.reviewed:
        raise HTTPException(
            status_code=409,
            detail="Review the generated diff before applying the proposal.",
        )
    if (
        payload.patch_diff != proposal_record.patch_diff
        or payload.rationale != proposal_record.rationale
        or payload.confidence != proposal_record.confidence
        or payload.proposal_model != proposal_record.proposal_model
    ):
        raise HTTPException(
            status_code=409,
            detail="Patch proposal payload does not match the stored proposal.",
        )

    proposal_record.reviewed_at = utc_now()
    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Could not record review for proposal %s.", payload.proposal_id)
        raise HTTPException(
            status_code=500, detail="Could not record patch proposal review."
        ) from exc
    proposal = PatchProposal(
        finding_id=proposal_record.finding_id,
        patch_diff=proposal_record.patch_diff,
        rationale=proposal_record.rationale,
        confidence=proposal_record.confidence,
        proposal_model=proposal_record.proposal_model,
        requires_review=proposal_record.requires_review,
        proposal_id=proposal_record.id,
    )
    result = apply_proposed_patch(
        proposal,
        workspace,
        db_session=db,
        retry=payload.retry,
    )

    finding = db.get(Finding, finding_id)
    eligible = False
    if finding is not None:
        eligible = bool(finding.retry_eligible)

    status = "passed" if result.success else (
        "incomplete" if result.classification in ("environment_failure", "patch_invalid", "retry_ineligible")
        else "failed"
    )
    return {
        "finding_id": finding_id,
        "apply_success": result.success,
        "verification_status": status,
        "classification": result.classification,
        "retry_eligible": eligible,
        "message": result.message,
    }


@router.post("/{finding_id}/assess", response_model=FindingRead)
def assess_finding(finding_id: int, db: Session = Depends(get_db)) -> Finding:
    finding = db.get(Finding, finding_id)
    if finding is None:
        raise HTTPException(status_code=404, detail="Finding not found")
    if finding.line_number is None:
        raise HTTPException(
            status_code=409, detail="Finding has no source line to assess"
        )

    analysis = db.get(Analysis, finding.analysis_id)
    if analysis is None:
        raise HTTPException(status_code=404, detail="Analysis not found")
    workspace = settings.storage_root / "workspaces" / str(analysis.project_id)
    if not workspace.is_dir():
        raise HTTPException(
            status_code=409, detail="Project has no prepared workspace to assess"
        )

    try:
        context = build_finding_context(
            workspace,
            finding.file_path,
            finding.line_number,
        )
    except ContextBuildError as exc:
        logger.warning(
            "Could not build AST context for finding %s: %s", finding_id, exc
        )
        raise HTTPException(
            status_code=422,
            detail="Source context is unavailable or invalid for this finding.",
        ) from exc

    try:
        agent = AssessmentAgent()
    except ValueError as exc:
        raise HTTPException(
            status_code=503, detail=f"Local assessment configuration is invalid: {exc}"
        ) from exc
    try:
        result = agent.assess(finding, context)
    except AssessmentError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    finding.assessment_status = result.decision
    finding.assessment_confidence = result.confidence
    finding.assessment_rationale = result.rationale
    finding.assessment_evidence = result.evidence
    finding.assessment_model = agent.model
    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Could not persist assessment for finding %s.", finding_id)
        raise HTTPException(
            status_code=500, detail="Could not persist finding assessment."
        ) from exc
    db.refresh(finding)
    return finding
