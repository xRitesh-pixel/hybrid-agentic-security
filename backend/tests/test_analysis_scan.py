from dataclasses import replace
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api import analyses as analyses_api
from app.api import findings as findings_api
from app.api import projects as projects_api
from app.agents.assessment_agent import AssessmentError, AssessmentResult
from app.config import settings
from app.database.database import Base, get_db
from app.main import app
from app.scanners.scanner import ScanFinding, ScannerError


@pytest.fixture
def analysis_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    storage_root = tmp_path / "storage"
    test_settings = replace(settings, storage_root=storage_root)
    monkeypatch.setattr(analyses_api, "settings", test_settings)
    monkeypatch.setattr(findings_api, "settings", test_settings)
    monkeypatch.setattr(projects_api, "settings", test_settings)
    engine = create_engine(
        f"sqlite:///{tmp_path / 'analysis-test.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    test_session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_get_db():
        db = test_session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client, storage_root
    app.dependency_overrides.pop(get_db, None)
    engine.dispose()


def _create_queued_analysis(client: TestClient, storage_root: Path) -> int:
    project_response = client.post(
        "/api/projects",
        json={"name": "Scanner fixture"},
    )
    assert project_response.status_code == 201
    project_id = project_response.json()["id"]
    (storage_root / "workspaces" / str(project_id)).mkdir(parents=True)

    analysis_response = client.post(
        "/api/analyses",
        json={"project_id": project_id, "status": "completed"},
    )
    assert analysis_response.status_code == 201
    assert analysis_response.json()["status"] == "queued"
    return analysis_response.json()["id"]


def test_run_analysis_persists_normalized_findings(
    analysis_client, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, storage_root = analysis_client
    analysis_id = _create_queued_analysis(client, storage_root)
    finding = ScanFinding(
        scanner="bandit",
        rule_id="B101",
        title="assert_used",
        severity="LOW",
        scanner_severity="LOW",
        file_path="src/example.py",
        line_number=12,
        description="Use of assert detected.",
        confidence="HIGH",
        evidence="assert condition",
    )
    monkeypatch.setattr(analyses_api, "scan_project", lambda workspace: [finding])

    response = client.post(f"/api/analyses/{analysis_id}/run")

    assert response.status_code == 200
    assert response.json()["status"] == "completed"
    assert response.json()["error_message"] is None

    findings_response = client.get(
        "/api/findings",
        params={"analysis_id": analysis_id},
    )
    assert findings_response.status_code == 200
    assert findings_response.json() == [
        {
            "id": 1,
            "analysis_id": analysis_id,
            "title": "assert_used",
            "severity": "LOW",
            "file_path": "src/example.py",
            "description": "Use of assert detected.",
            "scanner": "bandit",
            "rule_id": "B101",
            "scanner_severity": "LOW",
            "line_number": 12,
            "confidence": "HIGH",
            "evidence": "assert condition",
            "assessment_status": None,
            "assessment_confidence": None,
            "assessment_rationale": None,
            "assessment_evidence": None,
            "assessment_model": None,
            "verification_status": None,
            "verification_classification": None,
            "verification_evidence": None,
            "retry_count": 0,
            "retry_eligible": False,
        }
    ]

    second_run = client.post(f"/api/analyses/{analysis_id}/run")
    assert second_run.status_code == 409


def test_scanner_failure_marks_analysis_failed_without_partial_findings(
    analysis_client, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, storage_root = analysis_client
    analysis_id = _create_queued_analysis(client, storage_root)

    def fail_scan(workspace: Path):
        raise ScannerError("Bandit executable was not found.")

    monkeypatch.setattr(analyses_api, "scan_project", fail_scan)

    response = client.post(f"/api/analyses/{analysis_id}/run")

    assert response.status_code == 500
    assert "Bandit executable was not found" in response.json()["detail"]
    analyses = client.get("/api/analyses").json()
    failed = next(item for item in analyses if item["id"] == analysis_id)
    assert failed["status"] == "failed"
    assert failed["error_message"] == "Bandit executable was not found."
    assert client.get(
        "/api/findings",
        params={"analysis_id": analysis_id},
    ).json() == []


def test_run_analysis_requires_a_prepared_workspace(analysis_client) -> None:
    client, _ = analysis_client
    project_response = client.post(
        "/api/projects",
        json={"name": "Unprepared project"},
    )
    analysis_response = client.post(
        "/api/analyses",
        json={"project_id": project_response.json()["id"]},
    )
    analysis_id = analysis_response.json()["id"]

    response = client.post(f"/api/analyses/{analysis_id}/run")

    assert response.status_code == 409
    assert client.get("/api/analyses").json()[0]["status"] == "queued"


def test_assess_finding_uses_ast_context_and_persists_result(
    analysis_client, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, storage_root = analysis_client
    analysis_id = _create_queued_analysis(client, storage_root)
    project_id = client.get("/api/analyses").json()[0]["project_id"]
    source_path = (
        storage_root
        / "workspaces"
        / str(project_id)
        / "src"
        / "example.py"
    )
    source_path.parent.mkdir(parents=True)
    source_path.write_text(
        "class Example:\n"
        "    def check(self, value):\n"
        "        assert value\n",
        encoding="utf-8",
    )
    finding = ScanFinding(
        scanner="bandit",
        rule_id="B101",
        title="assert_used",
        severity="LOW",
        scanner_severity="LOW",
        file_path="src/example.py",
        line_number=3,
        description="Use of assert detected.",
        confidence="HIGH",
        evidence="assert value",
    )
    monkeypatch.setattr(analyses_api, "scan_project", lambda workspace: [finding])
    assert client.post(f"/api/analyses/{analysis_id}/run").status_code == 200
    stored_finding = client.get(
        "/api/findings", params={"analysis_id": analysis_id}
    ).json()[0]

    class FakeAssessmentAgent:
        model = "qwen2.5-coder:1.5b"

        def assess(self, finding, context):
            assert context.enclosing_symbols == ["Example", "check"]
            assert "assert value" in context.excerpt
            return AssessmentResult(
                decision="actionable",
                confidence=0.9,
                rationale="The scanner finding matches the source.",
                evidence=["The assert statement is present at the reported line."],
            )

    monkeypatch.setattr(
        findings_api, "AssessmentAgent", lambda: FakeAssessmentAgent()
    )

    response = client.post(f"/api/findings/{stored_finding['id']}/assess")

    assert response.status_code == 200
    assert response.json()["assessment_status"] == "actionable"
    assert response.json()["assessment_confidence"] == 0.9
    assert response.json()["assessment_model"] == "qwen2.5-coder:1.5b"
    assert response.json()["assessment_evidence"] == [
        "The assert statement is present at the reported line."
    ]


def test_assessment_failure_does_not_persist_a_decision(
    analysis_client, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, storage_root = analysis_client
    analysis_id = _create_queued_analysis(client, storage_root)
    project_id = client.get("/api/analyses").json()[0]["project_id"]
    source_path = (
        storage_root
        / "workspaces"
        / str(project_id)
        / "src"
        / "example.py"
    )
    source_path.parent.mkdir(parents=True)
    source_path.write_text("assert value\n", encoding="utf-8")
    finding = ScanFinding(
        scanner="bandit",
        rule_id="B101",
        title="assert_used",
        severity="LOW",
        scanner_severity="LOW",
        file_path="src/example.py",
        line_number=1,
        description="Use of assert detected.",
        confidence="HIGH",
        evidence="assert value",
    )
    monkeypatch.setattr(analyses_api, "scan_project", lambda workspace: [finding])
    assert client.post(f"/api/analyses/{analysis_id}/run").status_code == 200
    finding_id = client.get(
        "/api/findings", params={"analysis_id": analysis_id}
    ).json()[0]["id"]

    class FailingAssessmentAgent:
        model = "qwen2.5-coder:1.5b"

        def assess(self, finding, context):
            raise AssessmentError("Local Ollama is unavailable.")

    monkeypatch.setattr(
        findings_api, "AssessmentAgent", lambda: FailingAssessmentAgent()
    )

    response = client.post(f"/api/findings/{finding_id}/assess")

    assert response.status_code == 503
    stored = client.get(
        "/api/findings", params={"analysis_id": analysis_id}
    ).json()[0]
    assert stored["assessment_status"] is None
