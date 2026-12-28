import logging
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import settings
from app.database.database import get_db
from app.database.models import Analysis, Finding, Project
from app.scanners.scanner import ScannerError
from app.services.static_analysis import scan_project

router = APIRouter()
logger = logging.getLogger(__name__)


class AnalysisCreate(BaseModel):
    project_id: int


class AnalysisRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    status: str
    error_message: str | None = None
    created_at: datetime


@router.get("", response_model=list[AnalysisRead])
def list_analyses(db: Session = Depends(get_db)) -> list[Analysis]:
    return list(db.scalars(select(Analysis).order_by(Analysis.id.desc())))


@router.post("", response_model=AnalysisRead, status_code=201)
def create_analysis(payload: AnalysisCreate, db: Session = Depends(get_db)) -> Analysis:
    project = db.get(Project, payload.project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    analysis = Analysis(project_id=project.id, status="queued")
    db.add(analysis)
    db.commit()
    db.refresh(analysis)
    return analysis


@router.post("/{analysis_id}/run", response_model=AnalysisRead)
def run_analysis(analysis_id: int, db: Session = Depends(get_db)) -> Analysis:
    analysis = db.get(Analysis, analysis_id)
    if analysis is None:
        raise HTTPException(status_code=404, detail="Analysis not found")
    if analysis.status != "queued":
        raise HTTPException(status_code=409, detail="Analysis is not queued")

    workspace = settings.storage_root / "workspaces" / str(analysis.project_id)
    if not workspace.is_dir():
        raise HTTPException(
            status_code=409, detail="Project has no prepared workspace to scan"
        )

    try:
        result = db.execute(
            update(Analysis)
            .where(Analysis.id == analysis_id, Analysis.status == "queued")
            .values(status="running", error_message=None)
        )
        if result.rowcount != 1:
            db.rollback()
            raise HTTPException(status_code=409, detail="Analysis is not queued")
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Could not start analysis %s.", analysis_id)
        raise HTTPException(status_code=500, detail="Could not start analysis.") from exc

    try:
        scan_findings = scan_project(workspace)
    except ScannerError as exc:
        db.rollback()
        failed_analysis = db.get(Analysis, analysis_id)
        if failed_analysis is not None:
            failed_analysis.status = "failed"
            failed_analysis.error_message = str(exc)
            try:
                db.commit()
            except SQLAlchemyError as save_error:
                db.rollback()
                logger.exception(
                    "Could not record scanner failure for analysis %s.", analysis_id
                )
                raise HTTPException(
                    status_code=500,
                    detail="Scanner failed and the analysis failure could not be saved.",
                ) from save_error
        logger.exception("Static scanners failed for analysis %s.", analysis_id)
        raise HTTPException(
            status_code=500,
            detail=f"Static analysis failed: {exc}",
        ) from exc

    analysis = db.get(Analysis, analysis_id)
    if analysis is None:
        raise HTTPException(status_code=404, detail="Analysis not found")
    db.add_all(
        [
            Finding(
                analysis_id=analysis_id,
                title=finding.title,
                severity=finding.severity,
                file_path=finding.file_path,
                description=finding.description,
                scanner=finding.scanner,
                rule_id=finding.rule_id,
                scanner_severity=finding.scanner_severity,
                line_number=finding.line_number,
                confidence=finding.confidence,
                evidence=finding.evidence,
            )
            for finding in scan_findings
        ]
    )
    analysis.status = "completed"
    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Could not persist results for analysis %s.", analysis_id)
        raise HTTPException(
            status_code=500, detail="Could not persist scanner results."
        ) from exc
    db.refresh(analysis)
    return analysis


@router.get("/{analysis_id}/verification")
def get_verification_results(analysis_id: int, db: Session = Depends(get_db)) -> list[dict[str, object]]:
    if db.get(Analysis, analysis_id) is None:
        raise HTTPException(status_code=404, detail="Analysis not found")
    findings = db.scalars(
        select(Finding)
        .where(Finding.analysis_id == analysis_id)
        .where(Finding.verification_status.is_not(None))
        .order_by(Finding.id)
    )
    return [
        {
            "finding_id": finding.id,
            "status": finding.verification_status,
            "classification": finding.verification_classification,
            "rationale": finding.assessment_rationale,
            "evidence": finding.verification_evidence or [],
            "retry_count": finding.retry_count,
            "retry_eligible": finding.retry_eligible,
        }
        for finding in findings
    ]


@router.get("/{analysis_id}/report")
def get_analysis_report(analysis_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    analysis = db.get(Analysis, analysis_id)
    if analysis is None:
        raise HTTPException(status_code=404, detail="Analysis not found")
    findings = list(
        db.scalars(
            select(Finding)
            .where(Finding.analysis_id == analysis_id)
            .order_by(Finding.id)
        )
    )
    return {
        "analysis": {
            "id": analysis.id,
            "project_id": analysis.project_id,
            "status": analysis.status,
            "error_message": analysis.error_message,
            "created_at": analysis.created_at.isoformat() if analysis.created_at else None,
        },
        "summary": {
            "findings": len(findings),
            "actionable": sum(f.assessment_status == "actionable" for f in findings),
            "uncertain": sum(f.assessment_status == "uncertain" for f in findings),
            "rejected": sum(f.assessment_status == "rejected" for f in findings),
            "verification_passed": sum(f.verification_status == "passed" for f in findings),
            "verification_failed": sum(f.verification_status == "failed" for f in findings),
            "verification_incomplete": sum(f.verification_status == "incomplete" for f in findings),
        },
        "findings": [
            {
                "id": finding.id,
                "title": finding.title,
                "severity": finding.severity,
                "file_path": finding.file_path,
                "line_number": finding.line_number,
                "scanner": finding.scanner,
                "rule_id": finding.rule_id,
                "assessment_status": finding.assessment_status,
                "assessment_confidence": finding.assessment_confidence,
                "assessment_rationale": finding.assessment_rationale,
                "verification_status": finding.verification_status,
                "verification_classification": finding.verification_classification,
                "verification_evidence": finding.verification_evidence or [],
                "retry_count": finding.retry_count,
                "retry_eligible": finding.retry_eligible,
            }
            for finding in findings
        ],
    }
