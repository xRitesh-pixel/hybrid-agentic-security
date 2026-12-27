from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.database.models import Analysis, Finding

router = APIRouter()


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


@router.get("", response_model=list[FindingRead])
def list_findings(
    analysis_id: int, db: Session = Depends(get_db)
) -> list[Finding]:
    if db.get(Analysis, analysis_id) is None:
        raise HTTPException(status_code=404, detail="Analysis not found")
    query = select(Finding).where(Finding.analysis_id == analysis_id)
    return list(db.scalars(query.order_by(Finding.id)))
