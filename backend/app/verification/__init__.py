"""Verification subsystem: Docker runner and test runner for security/regression testing.

Public API:
- DockerRunner : configure allowed images and run verification in restricted containers
- TestRunner   : operator-facing wrapper; run_tests() → classified results
- VerificationStatus : PASSED / FAILED / INCOMPLETE
- DockerExecutionResult : result container from DockerRunner
- VerificationError / DockerAvailabilityError : exception types
"""

from .docker_runner import (
    DockerExecutionResult,
    DockerRunner,
    VerificationStatus,
    DockerAvailabilityError,
    ImageNotAllowedError,
    DockerVerificationError,
)
from .test_runner import TestRunner

__all__ = [
    "DockerRunner",
    "TestRunner",
    "VerificationStatus",
    "DockerExecutionResult",
    "DockerAvailabilityError",
    "ImageNotAllowedError",
    "DockerVerificationError",
]