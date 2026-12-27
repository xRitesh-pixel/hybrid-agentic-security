import logging

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.agents.assessment_agent import AssessmentAgent, AssessmentError
from app.analysis.context_builder import ContextBuildError, build_finding_context
from app.config import settings
from app.database.database import get_db
from app.database.models import Analysis, Finding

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


@router.get("", response_model=list[FindingRead])
def list_findings(
    analysis_id: int, db: Session = Depends(get_db)
) -> list[Finding]:
    if db.get(Analysis, analysis_id) is None:
        raise HTTPException(status_code=404, detail="Analysis not found")
    query = select(Finding).where(Finding.analysis_id == analysis_id)
    return list(db.scalars(query.order_by(Finding.id)))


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
