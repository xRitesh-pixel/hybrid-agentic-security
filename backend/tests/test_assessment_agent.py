import json

import httpx
import pytest

from app.agents.assessment_agent import (
    AssessmentAgent,
    AssessmentError,
    AssessmentResult,
)
from app.analysis.context_builder import ASTContext
from app.database.models import Finding


def _finding() -> Finding:
    return Finding(
        scanner="bandit",
        rule_id="B101",
        title="assert_used",
        severity="LOW",
        file_path="src/example.py",
        line_number=4,
        description="Use of assert detected.",
        evidence="assert value",
    )


def _context() -> ASTContext:
    return ASTContext(
        file_path="src/example.py",
        line_number=4,
        excerpt_start_line=1,
        enclosing_symbols=["check"],
        imports=[],
        excerpt="def check(value):\n    assert value",
        truncated=False,
    )


def test_assessment_agent_uses_loopback_and_validates_structured_response() -> None:
    request_data: dict = {}

    def handle_request(request: httpx.Request) -> httpx.Response:
        request_data["url"] = str(request.url)
        request_data["body"] = json.loads(request.content)
        return httpx.Response(
            200,
            json={
                "message": {
                    "content": json.dumps(
                        {
                            "decision": "actionable",
                            "confidence": 0.91,
                            "rationale": "The assertion is used in production code.",
                            "evidence": ["The finding and source location match."],
                        }
                    )
                }
            },
        )

    agent = AssessmentAgent(
        model="qwen2.5-coder:1.5b",
        transport=httpx.MockTransport(handle_request),
    )

    result = agent.assess(_finding(), _context())

    assert result.decision == "actionable"
    assert result.confidence == 0.91
    assert request_data["url"] == "http://127.0.0.1:11434/api/chat"
    assert request_data["body"]["model"] == "qwen2.5-coder:1.5b"
    assert request_data["body"]["stream"] is False
    assert request_data["body"]["format"] == AssessmentResult.model_json_schema()
    assert "assert value" in request_data["body"]["messages"][1]["content"]
    assert '"excerpt_start_line": 1' in request_data["body"]["messages"][1]["content"]


@pytest.mark.parametrize(
    "content",
    [
        '{"decision":"unknown","confidence":0.5,"rationale":"x","evidence":["y"]}',
        '{"decision":"actionable","confidence":2,"rationale":"x","evidence":["y"]}',
        '{"decision":"rejected","confidence":0.5,"rationale":"","evidence":[]}',
    ],
)
def test_assessment_agent_rejects_invalid_structured_output(content: str) -> None:
    transport = httpx.MockTransport(
        lambda request: httpx.Response(
            200,
            json={"message": {"content": content}},
        )
    )
    agent = AssessmentAgent(transport=transport)

    with pytest.raises(AssessmentError, match="invalid structured assessment"):
        agent.assess(_finding(), _context())


def test_assessment_agent_reports_missing_local_model() -> None:
    transport = httpx.MockTransport(
        lambda request: httpx.Response(
            404,
            text="model not found",
        )
    )
    agent = AssessmentAgent(transport=transport)

    with pytest.raises(AssessmentError, match="HTTP 404"):
        agent.assess(_finding(), _context())


def test_assessment_agent_rejects_hosted_ollama_models() -> None:
    with pytest.raises(ValueError, match="cloud models are not allowed"):
        AssessmentAgent(model="qwen2.5-coder:1.5b:cloud")
