"""High-level workflow composition entry point.

Assembles the complete end-to-end workflow:
Project intake → Scanners → AST context → Assessment → Patch proposal →
Patch application → Docker verification → Feedback/record → Eligible retry

This scaffold performs the deterministic workflow steps and records outcomes,
but defers model-dependent details (LLM prompts, Docker execution) to the
individual agents/services.
"""

from pathlib import Path

from sqlalchemy.orm import Session

from app.agents.assessment_agent import AssessmentAgent, AssessmentError
from app.agents.feedback_agent import record_feedback, is_retry_eligible
from app.agents.patch_agent import propose_patch, PatchProposal, PatchProposalError
from app.agents.patch_agent import apply_proposed_patch
from app.api.analyses import create_analysis, run_analysis as run_analysis_api
from app.api.findings import list_findings
from app.verification.docker_runner import DockerRunner, VerificationStatus
from app.verification.test_runner import TestRunner
from app.database.models import Finding, Analysis, Project
from app.database.database import get_db
from app.config import settings


# ──────────────────────────────────────────────────────────────────────
# Workflow step: run assessment on a finding
# ──────────────────────────────────────────────────────────────────────

def run_assessment_workflow(
    project_id: int,
    finding_id: int,
    *,
    assessment_model: str | None = None,
    assessment_timeout: int = 180,
) -> dict[str, object]:
    """Execute the assessment step of the workflow for a single finding.

    Steps:
    1. Retrieve the finding and its analysis/project context
    2. Build AST context (bounded Python source extraction)
    3. Send context + finding to loopback Ollama assessment agent
    4. Validate and persist the assessment result (actionable/uncertain/rejected)
    5. Return the assessment outcome and persistent state

    Returns
    -------
    dict with keys:
        - "finding_id": int
        - "assessment_status": "actionable" | "uncertain" | "rejected"
        - "assessment_confidence": float
        - "assessment_rationale": str
        - "assessment_evidence": list[str]
        - "assessment_model": str
        - "retry_eligible": bool
        - "message": str
    """
    from app.database.models import Finding, Analysis, Project

    db_gen = get_db()
    db_next = next(db_gen)

    try:
        # 1. Retrieve finding and its parent analysis/project
        finding = db_next.get(Finding, finding_id)
        if finding is None:
            return {
                "finding_id": finding_id,
                "error": f"Finding {finding_id} not found.",
                "retry_eligible": False,
            }

        analysis = db_next.get(Analysis, finding.analysis_id)
        if analysis is None:
            return {
                "finding_id": finding_id,
                "error": f"Analysis {finding.analysis_id} not found for finding {finding_id}.",
                "retry_eligible": False,
            }

        project = db_next.get(Project, analysis.project_id)
        if project is None:
            return {
                "finding_id": finding_id,
                "error": f"Project not found for analysis {analysis.id}.",
                "retry_eligible": False,
            }

        # 2. Build AST context
        from app.analysis.context_builder import build_finding_context

        try:
            context = build_finding_context(
                workspace=Path(f"./storage/workspaces/{project.id}"),
                file_path=finding.file_path,
                line_number=finding.line_number,
            )
        except Exception as exc:
            return {
                "finding_id": finding_id,
                "error": f"Could not build AST context: {exc}",
                "assessment_status": "rejected",
                "assessment_confidence": 0.0,
                "assessment_rationale": f"Context build failure: {exc}",
                "assessment_evidence": [],
                "assessment_model": "context-builder",
                "retry_eligible": False,
            }

        # 3. Run assessment via loopback Ollama
        try:
            agent = AssessmentAgent(model=assessment_model or "qwen2.5-coder:1.5b",
                                    timeout_seconds=assessment_timeout)
            result = agent.assess(finding, context)
        except AssessmentError as exc:
            # Assessment failed (timeout, model unavailable, etc.)
            return {
                "finding_id": finding_id,
                "error": f"Assessment agent failed: {exc}",
                "assessment_status": "rejected",
                "assessment_confidence": 0.0,
                "assessment_rationale": f"Assessment agent error: {exc}",
                "assessment_evidence": [],
                "assessment_model": agent.model if "agent" in dir() else "unknown",
                "retry_eligible": False,
            }

        # 4. Persist the assessment result
        try:
            finding.assessment_status = result.decision
            finding.assessment_confidence = result.confidence
            finding.assessment_rationale = result.rationale
            finding.assessment_evidence = result.evidence
            finding.assessment_model = result.model
            db_next.add(finding)
            db_next.commit()
            db_next.refresh(finding)
        except Exception as exc:
            db_next.rollback()
            return {
                "finding_id": finding_id,
                "error": f"Could not persist assessment: {exc}",
                "retry_eligible": False,
            }

        # 5. Determine retry eligibility
        eligible, reason = is_retry_eligible(finding)

        return {
            "finding_id": finding_id,
            "assessment_status": result.decision,
            "assessment_confidence": result.confidence,
            "assessment_rationale": result.rationale,
            "assessment_evidence": result.evidence,
            "assessment_model": result.model,
            "retry_eligible": eligible,
            "retry_reason": reason,
            "message": f"Assessment completed: {result.decision} "
                       f"(confidence={result.confidence:.2f}, rationale={result.rationale[:60]}...)",
        }

    finally:
        db_next.close()


# ──────────────────────────────────────────────────────────────────────
# Workflow step: propose patch for an actionable finding
# ──────────────────────────────────────────────────────────────────────

def propose_patch_workflow(
    finding_id: int,
    *,
    assessment_model: str | None = None,
) -> dict[str, object]:
    """Generate a patch proposal for an actionable finding.

    Steps:
    1. Retrieve the finding from the database
    2. Validate that the finding is actionable and has a source line
    3. Generate a PatchProposal (unified diff + rationale)
    4. Return the proposal; human review is required before application

    Returns
    -------
    dict with keys:
        - "finding_id": int
        - "proposal": PatchProposal (or error details)
        - "message": str
        - "requires_human_review": bool  # Always True
"""
    db_gen = get_db()
    db_next = next(db_gen)

    try:
        finding = db_next.get(Finding, finding_id)
        if finding is None:
            return {
                "finding_id": finding_id,
                "error": f"Finding {finding_id} not found.",
                "proposal": None,
                "requires_human_review": True,
            }

        if finding.assessment_status != "actionable":
            return {
                "finding_id": finding_id,
                "error": f"Finding {finding_id} is not actionable "
                         f"(status='{finding.assessment_status}'); "
                         f"only actionable findings have patch proposals.",
                "proposal": None,
                "requires_human_review": True,
            }

        if finding.line_number is None:
            return {
                "finding_id": finding_id,
                "error": f"Finding {finding_id} has no line_number; "
                         f"cannot generate patch without source location.",
                "proposal": None,
                "requires_human_review": True,
            }

        # 3. Generate the patch proposal
        try:
            proposal = propose_patch(finding, assessment_model=assessment_model)
        except PatchProposalError as e:
            return {
                "finding_id": finding_id,
                "error": str(e),
                "proposal": None,
                "requires_human_review": True,
            }
        except Exception as e:
            return {
                "finding_id": finding_id,
                "error": f"Unexpected error generating patch proposal: {e}",
                "proposal": None,
                "requires_human_review": True,
            }

        return {
            "finding_id": finding_id,
            "proposal": proposal,
            "message": f"Patch proposal generated (proposal_id={proposal.proposal_id}); "
                       f"human review required before application.",
            "requires_human_review": True,
        }

    finally:
        db_next.close()


# ──────────────────────────────────────────────────────────────────────
# Workflow step: apply patch and verify (with retry logic)
# ──────────────────────────────────────────────────────────────────────

def apply_patch_workflow(
    proposal: object,  # PatchProposal
    *,
    workspace: str | None = None,
    db_session: Session | None = None,
    allow_retry: bool = True,
) -> dict[str, object]:
    """Apply a patch proposal to a disposable copy and run verification.

    This is the core Milestone 4-5 step: patch → disposable copy → Docker tests
    → feedback recording → retry eligibility determination.

    Returns
    -------
    dict with keys:
        - "proposal_id": str (from PatchProposal)
        - "apply_success": bool
        - "verification_status": "passed" | "failed" | "incomplete"
        - "retry_eligible": bool
        - "message": str
        - "classification": str (security_test_pass / regression_test_failed etc.)
"""
    # If a PatchProposal object was passed, extract its fields; otherwise treat
    # as a dict-like with .finding_id, .patch_diff, .rationale, .confidence, etc.
    if hasattr(proposal, "finding_id"):
        finding_id = proposal.finding_id
        patch_diff = proposal.patch_diff
        rationale = proposal.rationale
        confidence = proposal.confidence
        proposal_id = proposal.proposal_id
    elif isinstance(proposal, dict):
        finding_id = proposal.get("finding_id")
        patch_diff = proposal.get("patch_diff", "")
        rationale = proposal.get("rationale", "")
        confidence = proposal.get("confidence", 0.5)
        proposal_id = proposal.get("proposal_id", "unknown")
    else:
        return {
            "finding_id": None,
            "apply_success": False,
            "verification_status": "incomplete",
            "retry_eligible": False,
            "message": "Invalid proposal object; must be PatchProposal or dict.",
            "classification": "error",
        }

    db = db_session or next(get_db())

    try:
        # 1. Retrieve the finding
        from app.database.models import Finding

        finding = db.get(Finding, finding_id)
        if finding is None:
            return {
                "finding_id": finding_id,
                "apply_success": False,
                "verification_status": "incomplete",
                "retry_eligible": False,
                "message": f"Finding {finding_id} not found in database.",
                "classification": "not_found",
            }

        # 2. Check retry eligibility before applying
        if allow_retry:
            eligible, reason = is_retry_eligible(finding)
            if not eligible:
                return {
                    "finding_id": finding_id,
                    "apply_success": False,
                    "verification_status": "incomplete",
                    "retry_eligible": False,
                    "message": f"Patch retry not eligible: {reason}",
                    "classification": "retry_ineligible",
                }

        # 3. Apply patch to disposable copy using the verification runner
        try:
            actual_proposal = PatchProposal(
                finding_id=finding_id,
                patch_diff=patch_diff,
                rationale=rationale,
                confidence=confidence,
                proposal_model="workflow",
                requires_review=True,
                proposal_id=proposal_id,
            )
            apply_result = apply_proposed_patch(
                proposal=actual_proposal,
                workspace=Path(workspace) if workspace else (
                    settings.storage_root / "workspaces" / str(finding.analysis.project_id)
                ),
                db_session=db,
                retry=False,
            )
        except Exception as exc:
            # Application infrastructure failure
            return {
                "finding_id": finding_id,
                "apply_success": False,
                "verification_status": "incomplete",
                "retry_eligible": False,
                "message": f"Patch application error: {exc}",
                "classification": "patch_application_error",
            }

        # 4. Determine verification outcome
        # apply_result is a PatchResult; extract its fields
        verification_status = "incomplete"
        classification = "environment_failure"
        message_parts = []

        if apply_result.success and apply_result.classification:
            vc = apply_result.classification
            if vc == "security_test_pass":
                verification_status = "passed"
                classification = "security_test_pass"
                message_parts.append("verification passed")
            elif vc == "regression_test_failed":
                verification_status = "failed"
                classification = "regression_test_failed"
                message_parts.append("verification failed")
            elif vc == "environment_failure":
                verification_status = "incomplete"
                classification = "environment_failure"
                message_parts.append("environment failure during verification")
            else:
                verification_status = "incomplete"
                classification = vc
                message_parts.append(f"verification {vc}")
        elif apply_result.success:
            # Applied but no classification - incomplete
            verification_status = "incomplete"
            classification = "unknown"
            message_parts.append("patch applied but verification status unknown")
        else:
            # Patch application failed
            verification_status = "incomplete"
            classification = "patch_application_failed"
            message_parts.append(f"patch application failed: {apply_result.message}")

        # 5. Record feedback based on outcome
        # Determine feedback decision
        if verification_status == "passed":
            feedback_decision = "actionable"
            feedback_confidence = 0.8
            feedback_rationale = (
                f"Patch applied and verification passed. "
                f"The finding is considered resolved."
            )
        elif verification_status == "failed":
            feedback_decision = "rejected"
            feedback_confidence = 0.9
            feedback_rationale = (
                f"Patch applied but verification failed. "
                f"The finding is considered not resolved by this patch. "
                f"Retry may be eligible if within attempt limit and the "
                f"failure was a diagnosable code issue, not an environment "
                f"setup failure."
            )
        else:
            # incomplete
            feedback_decision = "uncertain"
            feedback_confidence = 0.5
            feedback_rationale = (
                f"Verification inconclusive. Retry may be eligible if "
                f"within attempt limit and the failure was a diagnosable "
                f"code issue, not an environment/setup failure."
            )

        # Record the feedback
        try:
            # Retrieve the finding again to record feedback
            finding_for_feedback = db.get(Finding, finding_id)
            if finding_for_feedback:
                record_feedback(
                    db=db,
                    finding_id=finding_id,
                    decision=feedback_decision,
                    confidence=feedback_confidence,
                    rationale=feedback_rationale,
                    evidence=[],  # evidence collected during assessment; may be empty here
                    retry_count=0 if verification_status != "failed" else (
                        finding_for_feedback.retry_count or 0
                    ),
                )
        except Exception as exc:
            logger.warning(
                "Could not record feedback for finding %s after patch: %s",
                finding_id,
                exc,
            )

        # 6. Determine retry eligibility after this attempt
        # If verification passed, no retry needed
        # If verification failed/incomplete and we haven't used the retry limit,
        # and the finding is actionable, it's eligible
        retry_eligible = False
        if verification_status in ("failed", "incomplete"):
            # Check if retry is eligible
            # We need the finding object; retrieve it
            fb_finding = db.get(Finding, finding_id)
            if fb_finding:
                eligible, retry_reason = is_retry_eligible(fb_finding)
                retry_eligible = eligible
            else:
                retry_eligible = False
        elif verification_status == "passed":
            retry_eligible = False  # No retry needed; marking as complete

        return {
            "finding_id": finding_id,
            "proposal_id": proposal_id,
            "apply_success": apply_result.success,
            "verification_status": verification_status,
            "retry_eligible": retry_eligible,
            "message": "; ".join(message_parts)
            + f". {apply_result.message if apply_result.message else ''}",
            "classification": classification,
        }

    finally:
        db.close()