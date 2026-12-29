"""Project test runner interface; execution policy configured by the operator.

Runs targeted security and regression tests within a Docker verification
container (or locally as a fallback). Exposes a simple API so the backend
can record outcomes and persist them in the database.

Key behaviours:
- Accept a project workspace path and a list of test command(s)
- Run each test via the Docker runner (or as local fallback)
- Classify each test result as pass / fail / incomplete
- Record environment setup failures as incomplete (never success/failure)
- Return a summary suitable for API persistence
"""

import logging
import subprocess
from pathlib import Path
from typing import Any, List, Optional, Sequence

from .docker_runner import (
    DockerExecutionResult,
    DockerRunner,
    VerificationStatus,
)

logger = logging.getLogger(__name__)


class TestRunner:
    """Runs project-level tests and classifies their outcomes.

    This is the operator-facing interface: configure an allowed Docker image
    on the runner, then invoke ``run_tests`` for each analysis/project you
    want to verify.
    """

    def __init__(
        self,
        *,
        docker_runner: Optional[DockerRunner] = None,
        local_fallback: bool = True,
    ) -> None:
        self.docker_runner = docker_runner or DockerRunner()
        self.local_fallback = local_fallback

        # If the docker runner has no allowed image configured, prompt the
        # operator to set one before running verification.
        if self.docker_runner.allowed_image is None:
            logger.warning(
                "DockerRunner has no allowed_image configured. "
                "Call runner.set_allowed_image('image:tag') before running "
                "verification, or set DockerRunner.default_allowed_image class-wide."
            )

    # ------------------------------------------------------------------
    # Configuration
    # ------------------------------------------------------------------

    def set_allowed_docker_image(self, image: str) -> None:
        """Set the only Docker image allowed for verification runs."""
        self.docker_runner.set_allowed_image(image)

    @staticmethod
    def _pytest_preflight_command(command: Sequence[str]) -> list[str] | None:
        if len(command) < 3 or command[1:3] != ["-m", "pytest"]:
            return None
        interpreter = command[0].replace("\\", "/").rsplit("/", 1)[-1].lower()
        if interpreter not in {"python", "python3", "python.exe", "python3.exe"}:
            return None
        return [command[0], "-I", "-m", "pytest", "--version"]

    # ------------------------------------------------------------------
    # Test execution
    # ------------------------------------------------------------------

    def run_tests(
        self,
        *,
        project_workspace: Path,
        test_commands: Sequence[Sequence[str]],
        image: str | None = None,
    ) -> List[dict[str, Any]]:
        """Run a sequence of test commands and return classified results.

        Parameters
        ----------
        project_workspace : Path
            Path to the prepared project workspace (produced by intake).
        test_commands : sequence of sequence of str
            Each inner sequence is a command to execute, interpreted as
            either a docker command or a local command depending on
            ``self.local_fallback``.
            Example: ``["pytest", "tests/"]`` for local execution, or
            ``["python", "-m", "pytest", "--tb=short"]``.
        image : str | None
            Override the allowed Docker image for this call. If None, uses
            the runner's configured allowed image.

        Returns
        -------
        list[dict]
            One dict per test command with keys:
            - "command": the command that was run
            - "status": "passed" | "failed" | "incomplete"
            - "exit_code": int or None
            - "output": str (stdout + stderr truncated to 10_000 chars)
            - "classification": one of the DockerExecutionResult
              classifications (e.g. "security_test_pass",
              "environment_failure", etc.)
        """
        results: List[dict[str, Any]] = []

        for cmd in test_commands:
            result_entry: dict[str, Any] = {
                "command": cmd,
                "status": "incomplete",  # default safe value
                "exit_code": None,
                "output": "",
                "classification": "not_run",
            }

            # Decide how to execute: docker first, then local fallback
            executed = False

            # --- Try Docker path ---
            docker_image = image or self.docker_runner.allowed_image
            if docker_image and self.docker_runner.allowed_image:
                self.docker_runner.working_dir = project_workspace
                executed = True
                preflight_command = self._pytest_preflight_command(cmd)
                if preflight_command is not None:
                    preflight_result = self.docker_runner.run_in_container(
                        image=docker_image,
                        command=preflight_command,
                        project_workspace=project_workspace,
                        mount_workspace=False,
                    )
                    if preflight_result.exit_code != 0:
                        result_entry.update(
                            {
                                "exit_code": preflight_result.exit_code,
                                "output": (
                                    (preflight_result.output or "")
                                    + (preflight_result.error or "")
                                )[:10_000],
                                "classification": "environment_failure",
                                "status": "incomplete",
                            }
                        )
                        results.append(result_entry)
                        continue
                docker_result = self.docker_runner.run_in_container(
                    image=docker_image,
                    command=cmd,
                    project_workspace=project_workspace,
                    mount_workspace=True,
                )
                result_entry.update(
                    {
                        "exit_code": docker_result.exit_code,
                        "output": (docker_result.output or "")[:10_000],
                        "classification": docker_result.classification or "not_run",
                    }
                )
                # Map docker status to our status label
                status_map = {
                    "passed": "passed",
                    "failed": "failed",
                    "incomplete": "incomplete",
                }
                result_entry["status"] = status_map.get(
                    docker_result.status, "incomplete"
                )

            # --- Local fallback (if enabled and docker didn't succeed/allowed) ---
            if not executed and self.local_fallback:
                try:
                    result = subprocess.run(
                        cmd,
                        capture_output=True,
                        text=True,
                        timeout=120,
                    )
                    exit_code = result.returncode
                    output = (result.stdout or "") + (result.stderr or "")
                except subprocess.TimeoutExpired:
                    exit_code = None
                    output = "Local test timed out after 120s"
                except FileNotFoundError:
                    exit_code = None
                    output = f"Command not found: {cmd[0]}"
                except Exception as exc:  # pragma: no cover
                    exit_code = None
                    output = f"Local execution error: {exc}"

                executed = True
                result_entry.update(
                    {
                        "exit_code": exit_code,
                        "output": output[:10_000],
                        "classification": "local_execution",
                    }
                )
                if exit_code == 0:
                    result_entry["status"] = "passed"
                else:
                    result_entry["status"] = "failed"

            # If neither docker nor local was possible, keep the default "incomplete"
            if not executed:
                result_entry["status"] = "incomplete"
                result_entry["output"] = (
                    "Neither Docker nor local execution was possible. "
                    "Configure an allowed Docker image or enable local fallback."
                )
                result_entry["classification"] = "environment_failure"

            results.append(result_entry)

        return results

    # ------------------------------------------------------------------
    # Summary / persistence helpers
    # ------------------------------------------------------------------

    def summary_from_results(
        self, results: List[dict[str, Any]]
    ) -> dict[str, int | str | list[dict[str, Any]]]:
        """Produce a one-line summary dict from ``run_tests`` output.

        Useful for API responses or quick operator inspection.
        """
        counts: dict[str, int] = {
            "passed": 0,
            "failed": 0,
            "incomplete": 0,
        }
        failed_details: list[dict[str, Any]] = []

        for r in results:
            status = r.get("status", "incomplete")
            counts[status] = counts.get(status, 0) + 1
            if status == "failed":
                failed_details.append(
                    {
                        "command": r.get("command", ""),
                        "exit_code": r.get("exit_code"),
                        "classification": r.get("classification"),
                    }
                )

        return {
            "total": len(results),
            "passed": counts["passed"],
            "failed": counts["failed"],
            "incomplete": counts["incomplete"],
            "failed_details": failed_details,
        }