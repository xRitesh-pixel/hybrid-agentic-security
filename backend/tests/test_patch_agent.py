import json
from types import SimpleNamespace

import httpx
import pytest
from fastapi import HTTPException

from app.api import findings as findings_api
from app.agents import patch_agent
from app.agents.patch_agent import (
    PatchGenerationError,
    PatchProposal,
    PatchProposalAgent,
    PatchProposalError,
    apply_proposed_patch,
    propose_patch,
)
from app.api.findings import PatchApplyCreate
from app.config import settings as app_settings
from app.database.models import Analysis, Finding, PatchProposalRecord


def _finding(*, status: str = "actionable") -> Finding:
    return Finding(
        id=17,
        analysis=Analysis(project_id=23),
        title="Unsafe SQL",
        severity="HIGH",
        file_path="src/example.py",
        line_number=2,
        description="User input is interpolated into SQL.",
        scanner="bandit",
        rule_id="B608",
        assessment_status=status,
        assessment_confidence=0.93,
        assessment_model="assessment-model",
    )


def _configure_settings(monkeypatch, tmp_path, *, model=None, timeout=None) -> None:
    monkeypatch.setattr(
        patch_agent,
        "settings",
        SimpleNamespace(
            storage_root=tmp_path,
            assessment_model=model or app_settings.assessment_model,
            assessment_timeout_seconds=(
                app_settings.assessment_timeout_seconds if timeout is None else timeout
            ),
        ),
    )


def _diff(path: str = "src/example.py") -> str:
    return (
        f"--- a/{path}\n"
        f"+++ b/{path}\n"
        "@@ -2,1 +2,1 @@\n"
        '-    query = f"SELECT * FROM users WHERE id = {user_id}"\n'
        '+    query = "SELECT * FROM users WHERE id = ?"\n'
    )


def _transport_response(content: str):
    return httpx.MockTransport(
        lambda request: httpx.Response(
            200,
            json={"message": {"content": content}},
        )
    )


def test_patch_proposal_requires_actionable_finding_before_model_call(
    tmp_path, monkeypatch
) -> None:
    _configure_settings(monkeypatch, tmp_path)
    called = False

    def handle_request(request: httpx.Request) -> httpx.Response:
        nonlocal called
        called = True
        return httpx.Response(200, json={})

    with pytest.raises(PatchProposalError, match="not actionable"):
        propose_patch(
            _finding(status="uncertain"),
            transport=httpx.MockTransport(handle_request),
        )

    assert called is False


def test_patch_proposal_uses_loopback_structured_ollama_and_builds_single_file_diff(
    tmp_path, monkeypatch
) -> None:
    _configure_settings(
        monkeypatch, tmp_path, model="local-coder:latest", timeout=23
    )
    source = tmp_path / "workspaces" / "23" / "src" / "example.py"
    source.parent.mkdir(parents=True)
    source.write_text(
        'def lookup(user_id):\n'
        '    query = f"SELECT * FROM users WHERE id = {user_id}"\n'
        '    return db.execute(query)\n',
        encoding="utf-8",
    )
    request_data: dict = {}
    client_options: dict = {}
    original_client = httpx.Client

    def client_factory(*args, **kwargs):
        client_options.update(kwargs)
        return original_client(*args, **kwargs)

    monkeypatch.setattr(patch_agent.httpx, "Client", client_factory)

    def handle_request(request: httpx.Request) -> httpx.Response:
        request_data["url"] = str(request.url)
        request_data["body"] = json.loads(request.content)
        return httpx.Response(
            200,
            json={
                "message": {
                    "content": json.dumps(
                        {
                            "start_line": 2,
                            "end_line": 3,
                            "replacement": (
                                'query = "SELECT * FROM users WHERE id = ?"\n'
                                "return db.execute(query, (user_id,))\n"
                            ),
                            "rationale": "Bind user_id as a SQL parameter.",
                        }
                    )
                }
            },
        )

    finding = _finding()
    finding.assessment_rationale = "The interpolated user_id is unsafe."
    finding.assessment_evidence = ["user_id is inserted into the SQL string."]
    proposal = propose_patch(finding, transport=httpx.MockTransport(handle_request))

    assert request_data["url"] == "http://127.0.0.1:11434/api/chat"
    assert request_data["body"]["model"] == "local-coder:latest"
    assert request_data["body"]["stream"] is False
    assert request_data["body"]["format"]["type"] == "object"
    assert set(request_data["body"]["format"]["properties"]) == {
        "start_line",
        "end_line",
        "replacement",
        "rationale",
    }
    assert request_data["body"]["options"]["num_predict"] <= 2048
    assert client_options["timeout"] == 23
    assert client_options["trust_env"] is False
    assert "interpolated into SQL" in request_data["body"]["messages"][1]["content"]
    assert "2:     query = " in request_data["body"]["messages"][1]["content"]
    assert (
        "interpolated user_id is unsafe"
        in request_data["body"]["messages"][1]["content"]
    )
    assert (
        "sqlite3.Connection.execute"
        in request_data["body"]["messages"][0]["content"]
    )
    assert (
        "server constructs the unified diff"
        in request_data["body"]["messages"][0]["content"]
    )
    assert (
        "Do not return line-numbered code"
        in request_data["body"]["messages"][0]["content"]
    )
    assert proposal.patch_diff == (
        "--- a/src/example.py\n"
        "+++ b/src/example.py\n"
        "@@ -1,3 +1,3 @@\n"
        " def lookup(user_id):\n"
        '-    query = f"SELECT * FROM users WHERE id = {user_id}"\n'
        "-    return db.execute(query)\n"
        '+    query = "SELECT * FROM users WHERE id = ?"\n'
        "+    return db.execute(query, (user_id,))"
    )
    assert proposal.rationale == "Bind user_id as a SQL parameter."
    assert proposal.confidence == 0.93
    assert proposal.proposal_model == "local-coder:latest"
    assert proposal.requires_review is True


def test_patch_proposal_rejects_replacement_outside_source_excerpt(
    tmp_path, monkeypatch
) -> None:
    _configure_settings(monkeypatch, tmp_path)
    source = tmp_path / "workspaces" / "23" / "src" / "example.py"
    source.parent.mkdir(parents=True)
    source.write_text(
        "def lookup(user_id):\n"
        '    query = f"SELECT * FROM users WHERE id = {user_id}"\n'
        "    return db.execute(query)\n",
        encoding="utf-8",
    )
    transport = _transport_response(
        json.dumps(
            {
                "start_line": 2,
                "end_line": 4,
                "replacement": "    return None\n",
                "rationale": "A proposed change.",
            }
        )
    )

    with pytest.raises(PatchGenerationError, match="outside the source excerpt"):
        propose_patch(_finding(), transport=transport)


def test_patch_proposal_requires_replacement_to_include_finding_line(
    tmp_path, monkeypatch
) -> None:
    _configure_settings(monkeypatch, tmp_path)
    source = tmp_path / "workspaces" / "23" / "src" / "example.py"
    source.parent.mkdir(parents=True)
    source.write_text(
        "def lookup(user_id):\n"
        '    query = f"SELECT * FROM users WHERE id = {user_id}"\n'
        "    return db.execute(query)\n",
        encoding="utf-8",
    )
    transport = _transport_response(
        json.dumps(
            {
                "start_line": 1,
                "end_line": 1,
                "replacement": "def lookup(user_id):\n",
                "rationale": "A proposed change.",
            }
        )
    )

    with pytest.raises(PatchGenerationError, match="finding line"):
        propose_patch(_finding(), transport=transport)


def test_patch_proposal_replaces_return_superseded_by_replacement(
    tmp_path, monkeypatch
) -> None:
    _configure_settings(monkeypatch, tmp_path)
    source = tmp_path / "workspaces" / "23" / "src" / "example.py"
    source.parent.mkdir(parents=True)
    source.write_text(
        "def lookup(user_id):\n"
        '    query = f"SELECT * FROM users WHERE id = {user_id}"\n'
        "    return db.execute(query).fetchone()\n",
        encoding="utf-8",
    )
    transport = _transport_response(
        json.dumps(
            {
                "start_line": 2,
                "end_line": 2,
                "replacement": (
                    'query = "SELECT * FROM users WHERE id = ?"\n'
                    "return db.execute(query, (user_id,)).fetchone()"
                ),
                "rationale": "Bind user_id as a SQL parameter.",
            }
        )
    )

    proposal = propose_patch(_finding(), transport=transport)

    assert "-    return db.execute(query).fetchone()" in proposal.patch_diff
    assert "+    return db.execute(query, (user_id,)).fetchone()" in proposal.patch_diff


def test_patch_apply_rejects_source_changed_after_proposal(tmp_path) -> None:
    source = tmp_path / "src" / "example.py"
    source.parent.mkdir(parents=True)
    source.write_text("def lookup(user_id):\n    pass\n", encoding="utf-8")
    finding = _finding()

    class FindingSession:
        def get(self, model, finding_id):
            return finding if model is Finding and finding_id == finding.id else None

    result = apply_proposed_patch(
        PatchProposal(
            finding_id=finding.id,
            patch_diff=_diff(),
            rationale="Bind the SQL parameter.",
            confidence=0.93,
            proposal_model="local-coder",
            proposal_id="prop-stale",
        ),
        tmp_path,
        db_session=FindingSession(),
    )

    assert result.success is False
    assert result.classification == "patch_invalid"
    assert "current source context" in result.message
    assert source.read_text(encoding="utf-8") == "def lookup(user_id):\n    pass\n"


@pytest.mark.parametrize(
    ("start_line", "end_line", "replacement", "changed_prefix"),
    [
        (
            2,
            2,
            '    query = f"SELECT * FROM users WHERE id = {user_id}"\n'
            "    # parameter validation\n",
            "+    # parameter validation",
        ),
        (
            2,
            3,
            "    return db.execute(query)\n",
            "-    query =",
        ),
    ],
)
def test_patch_proposal_builds_addition_only_or_deletion_only_diffs(
    start_line: int,
    end_line: int,
    replacement: str,
    changed_prefix: str,
    tmp_path,
    monkeypatch,
) -> None:
    _configure_settings(monkeypatch, tmp_path)
    source = tmp_path / "workspaces" / "23" / "src" / "example.py"
    source.parent.mkdir(parents=True)
    source.write_text(
        "def lookup(user_id):\n"
        '    query = f"SELECT * FROM users WHERE id = {user_id}"\n'
        "    return db.execute(query)\n",
        encoding="utf-8",
    )
    transport = _transport_response(
        json.dumps(
            {
                "start_line": start_line,
                "end_line": end_line,
                "replacement": replacement,
                "rationale": "A source change.",
            }
        )
    )

    proposal = propose_patch(_finding(), transport=transport)

    assert changed_prefix in proposal.patch_diff


def test_patch_apply_confidence_must_be_in_range() -> None:
    with pytest.raises(ValueError):
        PatchApplyCreate(
            patch_diff=_diff(),
            rationale="Review this patch.",
            confidence=1.1,
            proposal_model="local-coder",
            proposal_id="prop-1234",
        )


def test_apply_endpoint_rejects_unissued_proposal(
    tmp_path, monkeypatch
) -> None:
    finding = _finding()
    analysis = Analysis(id=3, project_id=23)
    (tmp_path / "workspaces" / "23").mkdir(parents=True)
    monkeypatch.setattr(
        findings_api,
        "settings",
        SimpleNamespace(storage_root=tmp_path),
    )

    class FindingSession:
        def get(self, model, record_id):
            if model is Finding and record_id == finding.id:
                return finding
            if model is Analysis:
                return analysis
            return None

    def unexpected_apply(*args, **kwargs):
        raise AssertionError("an unissued proposal must not be applied")

    monkeypatch.setattr(findings_api, "apply_proposed_patch", unexpected_apply)

    with pytest.raises(HTTPException) as raised:
        findings_api.apply_patch_proposal(
            finding.id,
            PatchApplyCreate(
                patch_diff=_diff(),
                rationale="Unreviewed caller-supplied diff.",
                confidence=0.9,
                proposal_model="local-coder",
                proposal_id="not-issued",
            ),
            FindingSession(),
        )

    assert raised.value.status_code == 404


def test_proposal_endpoint_persists_generated_proposal(monkeypatch) -> None:
    finding = _finding()
    proposal = PatchProposal(
        finding_id=finding.id,
        patch_diff=_diff(),
        rationale="Bind the SQL parameter.",
        confidence=0.93,
        proposal_model="local-coder",
        proposal_id="prop-issued",
    )
    added_records = []
    committed = False

    class ProposalSession:
        def get(self, model, record_id):
            return finding if model is Finding and record_id == finding.id else None

        def add(self, record):
            added_records.append(record)

        def commit(self):
            nonlocal committed
            committed = True

    monkeypatch.setattr(findings_api, "propose_patch", lambda current: proposal)

    returned = findings_api.get_patch_proposals(finding.id, ProposalSession())

    assert returned == [proposal]
    assert committed is True
    assert len(added_records) == 1
    assert isinstance(added_records[0], PatchProposalRecord)
    assert added_records[0].id == proposal.proposal_id
    assert added_records[0].finding_id == finding.id
    assert added_records[0].patch_diff == proposal.patch_diff


def test_apply_endpoint_rejects_modified_issued_proposal(
    tmp_path, monkeypatch
) -> None:
    finding = _finding()
    analysis = Analysis(id=3, project_id=23)
    proposal_record = PatchProposalRecord(
        id="prop-issued",
        finding_id=finding.id,
        patch_diff=_diff(),
        rationale="Bind the SQL parameter.",
        confidence=0.93,
        proposal_model="local-coder",
        requires_review=True,
    )
    (tmp_path / "workspaces" / "23").mkdir(parents=True)
    monkeypatch.setattr(
        findings_api,
        "settings",
        SimpleNamespace(storage_root=tmp_path),
    )

    class ProposalSession:
        def get(self, model, record_id):
            if model is Finding:
                return finding
            if model is Analysis:
                return analysis
            if model is PatchProposalRecord:
                return proposal_record
            return None

        def commit(self):
            raise AssertionError("invalid proposal must not be approved")

    def unexpected_apply(*args, **kwargs):
        raise AssertionError("modified proposal must not be applied")

    monkeypatch.setattr(findings_api, "apply_proposed_patch", unexpected_apply)

    with pytest.raises(HTTPException) as raised:
        findings_api.apply_patch_proposal(
            finding.id,
            PatchApplyCreate(
                patch_diff=_diff("src/other.py"),
                rationale=proposal_record.rationale,
                confidence=proposal_record.confidence,
                proposal_model=proposal_record.proposal_model,
                proposal_id=proposal_record.id,
                reviewed=True,
            ),
            ProposalSession(),
        )

    assert raised.value.status_code == 409


def test_apply_endpoint_records_review_and_uses_issued_proposal(
    tmp_path, monkeypatch
) -> None:
    finding = _finding()
    analysis = Analysis(id=3, project_id=23)
    proposal_record = PatchProposalRecord(
        id="prop-issued",
        finding_id=finding.id,
        patch_diff=_diff(),
        rationale="Bind the SQL parameter.",
        confidence=0.93,
        proposal_model="local-coder",
        requires_review=True,
    )
    (tmp_path / "workspaces" / "23").mkdir(parents=True)
    monkeypatch.setattr(
        findings_api,
        "settings",
        SimpleNamespace(storage_root=tmp_path),
    )
    applied_proposals = []
    commit_count = 0

    class ProposalSession:
        def get(self, model, record_id):
            if model is Finding:
                return finding
            if model is Analysis:
                return analysis
            if model is PatchProposalRecord:
                return proposal_record
            return None

        def commit(self):
            nonlocal commit_count
            commit_count += 1

    def apply_issued(proposal, workspace, **kwargs):
        applied_proposals.append(proposal)
        return SimpleNamespace(
            success=True,
            classification="security_test_pass",
            message="Verification passed.",
        )

    monkeypatch.setattr(findings_api, "apply_proposed_patch", apply_issued)

    result = findings_api.apply_patch_proposal(
        finding.id,
        PatchApplyCreate(
            patch_diff=proposal_record.patch_diff,
            rationale=proposal_record.rationale,
            confidence=proposal_record.confidence,
            proposal_model=proposal_record.proposal_model,
            proposal_id=proposal_record.id,
            reviewed=True,
        ),
        ProposalSession(),
    )

    assert result["verification_status"] == "passed"
    assert commit_count == 1
    assert proposal_record.reviewed_at is not None
    assert applied_proposals[0].proposal_id == proposal_record.id
    assert applied_proposals[0].patch_diff == proposal_record.patch_diff


def test_apply_endpoint_cannot_replay_initial_proposal_as_retry(
    tmp_path, monkeypatch
) -> None:
    finding = _finding()
    analysis = Analysis(id=3, project_id=23)
    proposal_record = PatchProposalRecord(
        id="prop-issued",
        finding_id=finding.id,
        patch_diff=_diff(),
        rationale="Bind the SQL parameter.",
        confidence=0.93,
        proposal_model="local-coder",
    )
    (tmp_path / "workspaces" / "23").mkdir(parents=True)
    monkeypatch.setattr(
        findings_api,
        "settings",
        SimpleNamespace(storage_root=tmp_path),
    )

    class ProposalSession:
        def get(self, model, record_id):
            if model is Finding:
                return finding
            if model is Analysis:
                return analysis
            if model is PatchProposalRecord:
                return proposal_record
            return None

    def unexpected_apply(*args, **kwargs):
        raise AssertionError("an initial proposal cannot be replayed as a retry")

    monkeypatch.setattr(findings_api, "apply_proposed_patch", unexpected_apply)

    with pytest.raises(HTTPException) as raised:
        findings_api.apply_patch_proposal(
            finding.id,
            PatchApplyCreate(
                patch_diff=proposal_record.patch_diff,
                rationale=proposal_record.rationale,
                confidence=proposal_record.confidence,
                proposal_model=proposal_record.proposal_model,
                proposal_id=proposal_record.id,
                reviewed=True,
                retry=True,
            ),
            ProposalSession(),
        )

    assert raised.value.status_code == 409


@pytest.mark.parametrize(
    ("transport", "message"),
    [
        (
            httpx.MockTransport(
                lambda request: httpx.Response(503, text="Ollama unavailable")
            ),
            "HTTP 503",
        ),
        (
            _transport_response('{"patch_diff": "not a diff"}'),
            "invalid structured",
        ),
        (
            _transport_response(
                json.dumps(
                    {
                        "start_line": 2,
                        "end_line": 2,
                        "replacement": "",
                        "rationale": "A safe fix cannot be inferred.",
                    }
                )
            ),
            "safe patch",
        ),
    ],
)
def test_patch_proposal_surfaces_model_errors(
    tmp_path, monkeypatch, transport, message: str
) -> None:
    _configure_settings(monkeypatch, tmp_path)
    source = tmp_path / "workspaces" / "23" / "src" / "example.py"
    source.parent.mkdir(parents=True)
    source.write_text("def lookup(user_id):\n    pass\n", encoding="utf-8")

    with pytest.raises(PatchGenerationError, match=message):
        propose_patch(_finding(), transport=transport)


def test_proposal_endpoint_maps_model_failures_to_service_unavailable(
    monkeypatch,
) -> None:
    class FindingSession:
        def get(self, model, finding_id):
            return _finding()

    def fail_proposal(finding):
        raise PatchGenerationError("Local Ollama is unavailable.")

    monkeypatch.setattr(findings_api, "propose_patch", fail_proposal)

    with pytest.raises(HTTPException) as raised:
        findings_api.get_patch_proposals(17, FindingSession())

    assert raised.value.status_code == 503


def test_patch_proposal_rejects_hosted_ollama_models() -> None:
    with pytest.raises(PatchGenerationError, match="cloud models are not allowed"):
        PatchProposalAgent(model="qwen2.5-coder:1.5b:cloud")
