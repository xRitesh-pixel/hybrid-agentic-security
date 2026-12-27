import logging
import os
import shutil
import tempfile
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import settings
from app.database.database import get_db
from app.database.models import Project
from app.services.project_intake import (
    ProjectArchiveError,
    ProjectArchiveTooLarge,
    extract_project_archive,
    store_uploaded_archive,
)

router = APIRouter()
logger = logging.getLogger(__name__)


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=2000)


class ProjectRead(ProjectCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    archive_name: str | None = None
    archive_sha256: str | None = None
    workspace_ready: bool = False


@router.get("", response_model=list[ProjectRead])
def list_projects(db: Session = Depends(get_db)) -> list[ProjectRead]:
    projects = db.scalars(select(Project).order_by(Project.id.desc()))
    return [_project_read(project) for project in projects]


@router.post("", response_model=ProjectRead, status_code=201)
def create_project(
    payload: ProjectCreate, db: Session = Depends(get_db)
) -> ProjectRead:
    project = Project(name=payload.name.strip(), description=payload.description)
    if not project.name:
        raise HTTPException(status_code=422, detail="Project name cannot be blank")
    db.add(project)
    db.commit()
    db.refresh(project)
    return _project_read(project)


@router.post("/upload", response_model=ProjectRead, status_code=201)
def upload_project(
    name: str = Form(min_length=1, max_length=200),
    description: str = Form(default="", max_length=2000),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> ProjectRead:
    project_name = name.strip()
    if not project_name:
        raise HTTPException(status_code=422, detail="Project name cannot be blank")

    raw_filename = file.filename or ""
    archive_name = raw_filename.replace("\\", "/").rsplit("/", 1)[-1]
    if (
        not archive_name
        or len(archive_name) > 255
        or any(ord(character) < 32 for character in archive_name)
        or not archive_name.lower().endswith(".zip")
    ):
        raise HTTPException(
            status_code=422, detail="Choose a ZIP archive with a valid filename."
        )

    upload_root = settings.storage_root / "uploads"
    workspace_root = settings.storage_root / "workspaces"
    upload_root.mkdir(parents=True, exist_ok=True)
    workspace_root.mkdir(parents=True, exist_ok=True)

    try:
        with tempfile.TemporaryDirectory(prefix="intake-", dir=upload_root) as upload_temp:
            archive_path = Path(upload_temp) / "source.zip"
            stored_archive = store_uploaded_archive(file.file, archive_path)

            with tempfile.TemporaryDirectory(
                prefix=".project-", dir=workspace_root
            ) as staging_temp:
                staging_workspace = Path(staging_temp) / "workspace"
                staging_workspace.mkdir()
                extract_project_archive(archive_path, staging_workspace)

                project = Project(
                    name=project_name,
                    description=description.strip(),
                    archive_name=archive_name,
                    archive_sha256=stored_archive.sha256,
                )
                db.add(project)
                try:
                    db.flush()
                except SQLAlchemyError as exc:
                    db.rollback()
                    logger.exception("Could not reserve a project record for upload.")
                    raise HTTPException(
                        status_code=500, detail="Could not register the uploaded project."
                    ) from exc

                final_workspace = workspace_root / str(project.id)
                if final_workspace.exists():
                    db.rollback()
                    raise HTTPException(
                        status_code=409, detail="The project workspace already exists."
                    )

                try:
                    os.replace(staging_workspace, final_workspace)
                except OSError as exc:
                    db.rollback()
                    logger.exception("Could not move the prepared project workspace.")
                    raise HTTPException(
                        status_code=500,
                        detail="Could not place the project in its workspace.",
                    ) from exc

                try:
                    db.commit()
                except SQLAlchemyError as exc:
                    db.rollback()
                    logger.exception("Could not save the uploaded project record.")
                    try:
                        shutil.rmtree(final_workspace)
                    except OSError as cleanup_error:
                        logger.exception(
                            "Could not remove the unregistered project workspace."
                        )
                        raise HTTPException(
                            status_code=500,
                            detail=(
                                "The project could not be saved and workspace cleanup "
                                "also failed."
                            ),
                        ) from cleanup_error
                    raise HTTPException(
                        status_code=500, detail="Could not save the uploaded project."
                    ) from exc

                db.refresh(project)
                return _project_read(project)
    except ProjectArchiveTooLarge as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    except ProjectArchiveError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


def _project_read(project: Project) -> ProjectRead:
    response = ProjectRead.model_validate(project)
    workspace = settings.storage_root / "workspaces" / str(project.id)
    return response.model_copy(update={"workspace_ready": workspace.is_dir()})
