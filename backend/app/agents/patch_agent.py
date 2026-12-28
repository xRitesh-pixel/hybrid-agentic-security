import logging
import uuid
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from app.agents.feedback_agent import is_retry_eligible, record_verification_feedback
from app.config import settings
from app.database.models import Finding
from app.patching.diff_validator import DiffError, validate_diff
from app.patching.patch_applier import PatchResult, apply_patch
from app.verification.test_runner import TestRunner

logger = logging.getLogger(__name__)


class PatchProposal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    finding_id: int
    patch_diff: str
    rationale: str
    confidence: float = Field(ge=0, le=1)
    proposal_model: str
    requires_review: bool = True
    proposal_id: str = Field(default_factory=lambda: f"prop-{uuid.uuid4().hex[:8]}")


class PatchProposalError(RuntimeError):
    pass


def propose_patch(
    finding: Finding,
    *,
    assessment_model: str | None = None,
    assessment_confidence: float | None = None,
) -> PatchProposal:
    if finding.assessment_status != "actionable":
        raise PatchProposalError(
            f"Finding {finding.id} is not actionable "
            f"(status={finding.assessment_status!r})."
        )
    if finding.line_number is None:
        raise PatchProposalError(f"Finding {finding.id} has no source line.")

    workspace = settings.storage_root / "workspaces" / str(finding.analysis.project_id)
    source_file = (workspace / finding.file_path).resolve()
    try:
        source_file.relative_to(workspace.resolve())
    except ValueError as exc:
        raise PatchProposalError("Finding source path escapes its workspace.") from exc
    if not source_file.is_file():
        raise PatchProposalError(f"Finding source file is unavailable: {finding.file_path}")

    try:
        source_lines = source_file.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        raise PatchProposalError(f"Could not read finding source file: {exc}") from exc
    if finding.line_number < 1 or finding.line_number > len(source_lines):
        raise PatchProposalError(
            f"Finding line {finding.line_number} is outside {finding.file_path}."
        )

    source_line = source_lines[finding.line_number - 1]
    rule_id = finding.rule_id or "unknown"
    title = finding.title or "Unnamed finding"
    proposed_line = (
        f"# SECURITY REVIEW REQUIRED: {title} "
        f"[{rule_id}] - replace after human verification"
    )
    patch_diff = (
        f"--- a/{finding.file_path}\n"
        f"+++ b/{finding.file_path}\n"
        f"@@ -{finding.line_number},1 +{finding.line_number},1 @@\n"
        f"-{source_line}\n"
        f"+{proposed_line}\n"
    )

    try:
        validate_diff(patch_diff, workspace)
    except DiffError as exc:
        raise PatchProposalError(f"Generated patch failed validation: {exc}") from exc

    confidence = (
        assessment_confidence
        if assessment_confidence is not None
        else finding.assessment_confidence or 0.5
    )
    model = assessment_model or finding.assessment_model or "patch-agent"

    return PatchProposal(
        finding_id=finding.id,
        patch_diff=patch_diff,
        rationale=(
            f"Review-required patch for {title} (rule {rule_id}) at "
            f"{finding.file_path}:{finding.line_number}. This proposal preserves "
            f"the original source location but requires a human-approved fix."
        ),
        confidence=confidence,
        proposal_model=model,
        requires_review=True,
    )


def apply_proposed_patch(
    proposal: PatchProposal,
    workspace: Path,
    *,
    db_session,
    retry: bool = False,
) -> PatchResult:
    finding = db_session.get(Finding, proposal.finding_id)
    if finding is None:
        return PatchResult(
            success=False,
            original_workspace_changed=False,
            message=f"Finding {proposal.finding_id} not found.",
            classification="not_found",
        )
    if retry:
        eligible, reason = is_retry_eligible(finding)
        if not eligible:
            return PatchResult(
                success=False,
                original_workspace_changed=False,
                message=f"Retry not eligible: {reason}",
                classification="retry_ineligible",
            )

    apply_result = apply_patch(proposal.patch_diff, workspace)
    if not apply_result.success:
        finding = record_verification_feedback(
            db_session,
            finding,
            verification_status="failed",
            classification="patch_application_failed",
            rationale=f"Patch application failed: {apply_result.message}",
            evidence=[apply_result.message],
            retry_attempt=retry,
        )
        return PatchResult(
            success=False,
            original_workspace_changed=False,
            message=apply_result.message,
            classification="patch_application_failed",
        )

    try:
        runner = TestRunner(local_fallback=False)
        runner.set_allowed_docker_image("python:3.12-slim")
        results = runner.run_tests(
            project_workspace=apply_result.workspace_copy,
            test_commands=[["python", "-m", "pytest", "-q"]],
            image="python:3.12-slim",
        )
        summary = runner.summary_from_results(results)
        if summary["failed"] > 0:
            status = "failed"
            classification = "regression_test_failed"
        elif summary["incomplete"] > 0:
            status = "incomplete"
            classification = "environment_failure"
        else:
            status = "passed"
            classification = "security_test_pass"
    except Exception as exc:
        logger.exception("Verification infrastructure failed")
        status = "incomplete"
        classification = "environment_failure"
        summary = {
            "total": 0,
            "passed": 0,
            "failed": 0,
            "incomplete": 1,
            "failed_details": [],
        }
        evidence = [str(exc)]
    else:
        evidence = [
            f"{item.get('status')}: {item.get('classification')}: "
            f"{str(item.get('output', ''))[:500]}"
            for item in results
        ]

    if status == "passed":
        rationale = "Patch applied to a disposable copy and verification passed."
    elif status == "failed":
        rationale = "Patch applied to a disposable copy but verification failed."
    else:
        rationale = "Verification could not complete due to an environment or setup failure."

    record_verification_feedback(
        db_session,
        finding,
        verification_status=status,
        classification=classification,
        rationale=rationale,
        evidence=evidence,
        retry_attempt=retry,
    )

    return PatchResult(
        success=status == "passed",
        original_workspace_changed=False,
        message=rationale,
        workspace_copy=apply_result.workspace_copy,
        classification=classification,
    )
