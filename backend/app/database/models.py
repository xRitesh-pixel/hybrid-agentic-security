from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    archive_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    archive_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    analyses: Mapped[list["Analysis"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )


class Analysis(Base):
    __tablename__ = "analyses"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="queued", nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    project: Mapped[Project] = relationship(back_populates="analyses")
    findings: Mapped[list["Finding"]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan"
    )


class Finding(Base):
    __tablename__ = "findings"

    id: Mapped[int] = mapped_column(primary_key=True)
    analysis_id: Mapped[int] = mapped_column(ForeignKey("analyses.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    severity: Mapped[str] = mapped_column(String(30), nullable=False)
    file_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    scanner: Mapped[str | None] = mapped_column(String(30), nullable=True)
    rule_id: Mapped[str | None] = mapped_column(String(300), nullable=True)
    scanner_severity: Mapped[str | None] = mapped_column(String(30), nullable=True)
    line_number: Mapped[int | None] = mapped_column(nullable=True)
    confidence: Mapped[str | None] = mapped_column(String(30), nullable=True)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    evidence: Mapped[str | None] = mapped_column(Text, nullable=True)
    assessment_status: Mapped[str | None] = mapped_column(String(20), nullable=True)
    assessment_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    assessment_rationale: Mapped[str | None] = mapped_column(Text, nullable=True)
    assessment_evidence: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    assessment_model: Mapped[str | None] = mapped_column(String(100), nullable=True)
    verification_status: Mapped[str | None] = mapped_column(String(20), nullable=True)
    verification_classification: Mapped[str | None] = mapped_column(String(50), nullable=True)
    verification_evidence: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    retry_count: Mapped[int] = mapped_column(default=0, nullable=False)
    retry_eligible: Mapped[bool] = mapped_column(default=False, nullable=False)
    analysis: Mapped[Analysis] = relationship(back_populates="findings")


class PatchProposalRecord(Base):
    __tablename__ = "patch_proposals"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    finding_id: Mapped[int] = mapped_column(
        ForeignKey("findings.id"), nullable=False, index=True
    )
    patch_diff: Mapped[str] = mapped_column(Text, nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    proposal_model: Mapped[str] = mapped_column(String(100), nullable=False)
    requires_review: Mapped[bool] = mapped_column(default=True, nullable=False)
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    applied_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
