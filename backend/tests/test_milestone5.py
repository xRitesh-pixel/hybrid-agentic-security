import shutil
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.agents.feedback_agent import (
    is_retry_eligible,
    record_verification_feedback,
)
from app.database.models import Base, Analysis, Finding, Project
from app.patching.patch_applier import apply_patch


def _session(tmp_path: Path) -> Session:
    engine = create_engine(
        f"sqlite:///{tmp_path / 'milestone5.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    return Session(engine)


def test_verification_failure_enables_one_eligible_retry(tmp_path: Path) -> None:
    db = _session(tmp_path)
    project = Project(name="demo")
    db.add(project)
    db.flush()
    analysis = Analysis(project_id=project.id, status="completed")
    db.add(analysis)
    db.flush()
    finding = Finding(
        analysis_id=analysis.id,
        title="Unsafe call",
        severity="HIGH",
        file_path="demo.py",
        line_number=1,
        description="Unsafe call",
        assessment_status="actionable",
        retry_count=0,
        retry_eligible=False,
    )
    db.add(finding)
    db.commit()

    record_verification_feedback(
        db,
        finding,
        verification_status="failed",
        classification="regression_test_failed",
        rationale="Regression test failed.",
        retry_attempt=False,
    )

    eligible, reason = is_retry_eligible(finding)
    assert eligible is True
    assert "eligible" in reason


def test_environment_failure_never_eligible_for_retry(tmp_path: Path) -> None:
    db = _session(tmp_path)
    project = Project(name="demo")
    db.add(project)
    db.flush()
    analysis = Analysis(project_id=project.id, status="completed")
    db.add(analysis)
    db.flush()
    finding = Finding(
        analysis_id=analysis.id,
        title="Unsafe call",
        severity="HIGH",
        file_path="demo.py",
        line_number=1,
        description="Unsafe call",
        assessment_status="actionable",
        retry_count=0,
        retry_eligible=False,
    )
    db.add(finding)
    db.commit()

    record_verification_feedback(
        db,
        finding,
        verification_status="incomplete",
        classification="environment_failure",
        rationale="Docker unavailable.",
    )

    eligible, reason = is_retry_eligible(finding)
    assert eligible is False
    assert "not actionable" in reason or "retry" in reason


def test_retry_attempt_is_limited_after_one_retry(tmp_path: Path) -> None:
    db = _session(tmp_path)
    project = Project(name="demo")
    db.add(project)
    db.flush()
    analysis = Analysis(project_id=project.id, status="completed")
    db.add(analysis)
    db.flush()
    finding = Finding(
        analysis_id=analysis.id,
        title="Unsafe call",
        severity="HIGH",
        file_path="demo.py",
        line_number=1,
        description="Unsafe call",
        assessment_status="actionable",
        retry_count=0,
        retry_eligible=True,
    )
    db.add(finding)
    db.commit()

    record_verification_feedback(
        db,
        finding,
        verification_status="failed",
        classification="regression_test_failed",
        rationale="Retry still fails.",
        retry_attempt=True,
    )

    assert finding.retry_count == 1
    assert finding.retry_eligible is False
    eligible, _ = is_retry_eligible(finding)
    assert eligible is False


def test_patch_application_preserves_original_workspace(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    source = workspace / "demo.py"
    source.write_text("value = 1\n", encoding="utf-8")
    diff_text = (
        "--- a/demo.py\n"
        "+++ b/demo.py\n"
        "@@ -1,1 +1,1 @@\n"
        "-value = 1\n"
        "+value = 2\n"
    )

    result = apply_patch(diff_text, workspace)

    assert result.success is True
    assert result.original_workspace_changed is False
    assert source.read_text(encoding="utf-8") == "value = 1\n"
    assert result.workspace_copy is not None
    assert (result.workspace_copy / "demo.py").read_text(encoding="utf-8") == "value = 2"
    shutil.rmtree(result.workspace_copy)


def test_patch_application_handles_multiple_hunks_without_line_shift(
    tmp_path: Path,
) -> None:
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    source = workspace / "demo.py"
    source.write_text("one\ntwo\nthree\nfour\nfive\n", encoding="utf-8")
    diff_text = (
        "--- a/demo.py\n"
        "+++ b/demo.py\n"
        "@@ -1,1 +1,2 @@\n"
        " one\n"
        "+top\n"
        "@@ -5,1 +6,2 @@\n"
        " five\n"
        "+bottom\n"
    )

    result = apply_patch(diff_text, workspace)

    assert result.success is True
    assert source.read_text(encoding="utf-8") == "one\ntwo\nthree\nfour\nfive\n"
    assert result.workspace_copy is not None
    assert (result.workspace_copy / "demo.py").read_text(encoding="utf-8") == (
        "one\ntop\ntwo\nthree\nfour\nfive\nbottom"
    )
    shutil.rmtree(result.workspace_copy)


def test_verification_feedback_persists_demo_state(tmp_path: Path) -> None:
    db = _session(tmp_path)
    project = Project(name="demo")
    db.add(project)
    db.flush()
    analysis = Analysis(project_id=project.id, status="completed")
    db.add(analysis)
    db.flush()
    finding = Finding(
        analysis_id=analysis.id,
        title="Unsafe call",
        severity="HIGH",
        file_path="demo.py",
        line_number=1,
        description="Unsafe call",
        assessment_status="actionable",
    )
    db.add(finding)
    db.commit()

    record_verification_feedback(
        db,
        finding,
        verification_status="failed",
        classification="regression_test_failed",
        rationale="Regression oracle failed.",
        evidence=["2 tests run", "1 test failed"],
    )

    assert finding.verification_status == "failed"
    assert finding.verification_classification == "regression_test_failed"
    assert finding.verification_evidence == ["2 tests run", "1 test failed"]
