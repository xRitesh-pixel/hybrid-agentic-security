from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.database.models import Analysis, Project

router = APIRouter()


class AnalysisCreate(BaseModel):
    project_id: int
    status: str = Field(default="queued", pattern="^(queued|running|completed|failed)$")


class AnalysisRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    status: str
    created_at: datetime


@router.get("", response_model=list[AnalysisRead])
def list_analyses(db: Session = Depends(get_db)) -> list[Analysis]:
    return list(db.scalars(select(Analysis).order_by(Analysis.id.desc())))


@router.post("", response_model=AnalysisRead, status_code=201)
def create_analysis(payload: AnalysisCreate, db: Session = Depends(get_db)) -> Analysis:
    project = db.get(Project, payload.project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    analysis = Analysis(project_id=project.id, status=payload.status)
    db.add(analysis)
    db.commit()
    db.refresh(analysis)
    return analysis
