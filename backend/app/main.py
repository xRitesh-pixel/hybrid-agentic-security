from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import analyses, findings, projects
from app.config import settings
from app.database.database import initialize_database
from app.database import models  # noqa: F401
from app.middleware import UploadBodySizeLimitMiddleware
from app.services.project_intake import MAX_ARCHIVE_BYTES

initialize_database()

app = FastAPI(title=settings.app_name)

app.add_middleware(
    UploadBodySizeLimitMiddleware,
    max_body_bytes=MAX_ARCHIVE_BYTES + 1024 * 1024,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(projects.router, prefix="/api/projects", tags=["projects"])
app.include_router(analyses.router, prefix="/api/analyses", tags=["analyses"])
app.include_router(findings.router, prefix="/api/findings", tags=["findings"])


@app.get("/api/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}
