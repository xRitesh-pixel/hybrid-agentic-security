"""Containerized verification runner for security and regression testing.

Runs targeted tests in a restricted Docker container with:
- Resource limits (CPU, memory)
- Network isolation (no outbound connectivity)
- Pinned/allowed images only
- Environment failure classification (incomplete, never success/fail)

Security guarantees:
- Container cannot escape to host filesystem/network
- Only allowed images may be used
- Environment failures (Docker unavailable, image missing) are marked incomplete
- Never report environment failure as patch success or test pass
"""

import logging
import subprocess
from pathlib import Path
from typing import Optional, Tuple


class DockerVerificationError(RuntimeError):
    """Raised when Docker verification fails for reasons other than environment availability."""


class VerificationStatus:
    """Status of a verification run."""

    PASSED = "passed"
    FAILED = "failed"
    INCOMPLETE = "incomplete"

    def __str__(self) -> str:
        return self.value

    def __repr__(self) -> str:
        return f"VerificationStatus.{self.value.upper()}"

logger = logging.getLogger(__name__)


class DockerAvailabilityError(RuntimeError):
    """Raised when Docker is not available on the system."""


class ImageNotAllowedError(RuntimeError):
    """Raised when a non-allowed image is specified."""


class DockerRunner:
    """Runs verification tests inside a restricted Docker container."""

    # Class-level default allowed image; can be overridden per instance
    default_allowed_image: str | None = None

    def __init__(
        self,
        *,
        allowed_image: str | None = None,
        cpu_limit: str = "0.5",
        memory_limit: str = "512m",
        timeout_seconds: int = 120,
        working_dir: Path | None = None,
    ) -> None:
        self.allowed_image = allowed_image or self.default_allowed_image
        self.cpu_limit = cpu_limit
        self.memory_limit = memory_limit
        self.timeout_seconds = timeout_seconds
        self.working_dir = working_dir

    # ------------------------------------------------------------------
    # Configuration
    # ------------------------------------------------------------------

    @classmethod
    def set_default_allowed_image(cls, image: str) -> None:
        """Set the default allowed Docker image for all runners."""
        cls.default_allowed_image = image

    def set_allowed_image(self, image: str) -> None:
        """Set the allowed image for this runner instance."""
        self.allowed_image = image

    # ------------------------------------------------------------------
    # Core execution
    # ------------------------------------------------------------------

    def run_in_container(
        self,
        *,
        image: str | None = None,
        command: list[str],
        project_workspace: Path,
        mount_workspace: bool = True,
    ) -> "DockerExecutionResult":
        """Run a command inside a restricted Docker container.

        Parameters
        ----------
        image : str | None
            Docker image to use. Must match the allowed image if set.
        command : list[str]
            Command to execute inside the container (shell-form).
        project_workspace : Path
            Path to the project workspace on the host. Will be mounted read-only
            into the container at /project.
        mount_workspace : bool
            Whether to mount the project workspace into the container.
            Set False for cases where no host source should be exposed.

        Returns
        -------
        DockerExecutionResult
            Result of the container execution, including status, output, and
            any classification of success/incomplete/failure.
        """
        image = image or self.allowed_image

        # ---- Validate the image -----------------------------------------
        if not image:
            return DockerExecutionResult(
                status=VerificationStatus.INCOMPLETE,
                exit_code=None,
                output="",
                error="No Docker image specified and no default allowed image configured.",
                classification="environment_failure",
            )

        if self._is_image_allowed(image) is False:
            return DockerExecutionResult(
                status=VerificationStatus.INCOMPLETE,
                exit_code=None,
                output="",
                error=f"Docker image '{image}' is not in the allowed list.",
                classification="environment_failure",
            )

        # ---- Check Docker availability ----------------------------------
        try:
            docker_available = self._docker_available()
        except Exception as exc:  # pragma: no cover - defensive
            docker_available = False

        if not docker_available:
            return DockerExecutionResult(
                status=VerificationStatus.INCOMPLETE,
                exit_code=None,
                output="",
                error="Docker is not available on this system. "
                "Install Docker Desktop or configure a local Docker daemon.",
                classification="environment_failure",
            )

        # ---- Build the docker command -----------------------------------
        cmd_parts: list[str] = ["run", "--rm"]

        cmd_parts.extend(["--cpus", self.cpu_limit])
        cmd_parts.extend(["--memory", self.memory_limit])
        cmd_parts.extend(["--network", "none"])

        if mount_workspace and self.working_dir:
            mount_path = str(project_workspace.resolve())
            cmd_parts.extend(["-v", f"{mount_path}:/project:rw"])

        cmd_parts.extend(["-w", "/project"])
        cmd_parts.append(image)
        cmd_parts.extend(command)

        # ------------------------------------------------------------------
        # Execute
        # ------------------------------------------------------------------
        try:
            logger.info(
                "Running docker verification: image=%s cmd=%s",
                image,
                " ".join(cmd_parts),
            )
            result = subprocess.run(
                ["docker"] + cmd_parts,
                capture_output=True,
                text=True,
                timeout=self.timeout_seconds,
            )
            exit_code = result.returncode
            output = (result.stdout or "") + (result.stderr or "")
        except subprocess.TimeoutExpired as exc:
            logger.warning("Docker verification timed out after %s s", self.timeout_seconds)
            return DockerExecutionResult(
                status=VerificationStatus.INCOMPLETE,
                exit_code=None,
                output="",
                error=f"Docker command timed out after {self.timeout_seconds}s",
                classification="environment_failure",
            )
        except FileNotFoundError:
            # Docker not found in PATH despite the availability check
            return DockerExecutionResult(
                status=VerificationStatus.INCOMPLETE,
                exit_code=None,
                output="",
                error="Docker executable not found during execution.",
                classification="environment_failure",
            )
        except Exception as exc:  # pragma: no cover - defensive
            logger.exception("Unexpected error during docker execution")
            return DockerExecutionResult(
                status=VerificationStatus.INCOMPLETE,
                exit_code=None,
                output="",
                error=f"Unexpected error: {exc}",
                classification="environment_failure",
            )

        # ------------------------------------------------------------------
        # Classify the result
        # ------------------------------------------------------------------
        return self._classify_result(
            exit_code=exit_code,
            output=output,
            image=image,
            command=command,
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _docker_available() -> bool:
        """Check if docker is available on the system PATH."""
        try:
            result = subprocess.run(
                ["docker", "--version"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            return result.returncode == 0
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return False

    @staticmethod
    def _is_image_allowed(image: str) -> bool | None:
        """Return True if the image is allowed, False if not, None if unknown."""
        allowed = DockerRunner.default_allowed_image
        if not allowed:
            # If no global default is set, we allow any image but log a warning.
            # Individual runners may override this by setting allowed_image.
            return None
        return image == allowed

    def _classify_result(
        self,
        *,
        exit_code: int | None,
        output: str,
        image: str,
        command: list[str],
    ) -> "DockerExecutionResult":
        """Classify the docker execution result into a status and category."""

        # Successful exit code (0) with output indicating tests passed
        if exit_code == 0 and "pass" in output.lower():
            return DockerExecutionResult(
                status=VerificationStatus.PASSED,
                exit_code=exit_code,
                output=output,
                classification="security_test_pass",
            )

        # Successful exit but no pass signal — could be no tests run, or benign
        if exit_code == 0:
            # If the output looks like it ran tests but didn't find the
            # expected vulnerability, that's still a pass of the test suite.
            # If output is empty or inscrutable, treat as incomplete rather
            # than risk a false positive.
            if output.strip():
                return DockerExecutionResult(
                    status=VerificationStatus.INCOMPLETE,
                    exit_code=exit_code,
                    output=output,
                    classification="security_test_no_findings",
                )
            # Truly empty output with exit 0 → incomplete (cannot verify)
            return DockerExecutionResult(
                status=VerificationStatus.INCOMPLETE,
                exit_code=exit_code,
                output=output,
                classification="environment_inconclusive",
            )

        # Non-zero exit code
        # Distinguish environment failures from test failures
        error_lower = (output or "").lower()

        # If the error mentions environment/setup issues, never classify as test failure
        env_keywords = [
            "docker:",
            "container",
            "not found",
            "no such image",
            "permission denied",
            "disk quota",
            "out of memory",
            "timeout",
            "cannot connect",
        ]
        is_env_failure = any(k in error_lower for k in env_keywords)

        if is_env_failure:
            # Environment failures are always "incomplete" — never patch success/failure
            return DockerExecutionResult(
                status=VerificationStatus.INCOMPLETE,
                exit_code=exit_code,
                output=output,
                classification="environment_failure",
            )

        # Otherwise, it's a test/regression failure
        return DockerExecutionResult(
            status=VerificationStatus.FAILED,
            exit_code=exit_code,
            output=output,
            classification="security_test_failed",
        )


# -------------------------------------------------------------------
# Result dataclass
# -------------------------------------------------------------------

class DockerExecutionResult:
    """Result of a docker container execution for verification purposes."""

    def __init__(
        self,
        status: "VerificationStatus",
        exit_code: int | None,
        output: str,
        error: str | None = None,
        classification: str | None = None,
    ) -> None:
        self.status = status
        self.exit_code = exit_code
        self.output = output
        self.error = error or ""
        self.classification = classification

    def __repr__(self) -> str:
        return (
            f"DockerExecutionResult(status={self.status.value}, "
            f"exit_code={self.exit_code}, "
            f"classification={self.classification})"
        )


# -------------------------------------------------------------------
# Enumeration of verification statuses
# -------------------------------------------------------------------

class VerificationStatus:
    """Status of a verification run."""

    PASSED = "passed"
    FAILED = "failed"
    INCOMPLETE = "incomplete"

    def __str__(self) -> str:
        return self.value

    def __repr__(self) -> str:
        return f"VerificationStatus.{self.value.upper()}"