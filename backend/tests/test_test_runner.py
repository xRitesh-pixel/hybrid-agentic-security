from pathlib import Path

import pytest

from app.verification.docker_runner import (
    DockerExecutionResult,
    DockerRunner,
    VerificationStatus,
)
from app.verification.test_runner import TestRunner as ProjectTestRunner


class FakeDockerRunner:
    def __init__(self, results: list[DockerExecutionResult]) -> None:
        self.allowed_image = "python:3.12-slim"
        self.working_dir: Path | None = None
        self.results = results
        self.calls: list[dict] = []

    def run_in_container(self, **kwargs) -> DockerExecutionResult:
        self.calls.append(kwargs)
        return self.results.pop(0)


def _docker_result(
    status: str, exit_code: int | None, output: str, classification: str
) -> DockerExecutionResult:
    return DockerExecutionResult(
        status=status,
        exit_code=exit_code,
        output=output,
        classification=classification,
    )


def test_missing_pytest_is_environment_failure_without_running_tests(
    tmp_path: Path,
) -> None:
    docker_runner = FakeDockerRunner(
        [
            _docker_result(
                VerificationStatus.FAILED,
                1,
                "No module named pytest",
                "security_test_failed",
            )
        ]
    )
    runner = ProjectTestRunner(docker_runner=docker_runner, local_fallback=True)
    command = ["python", "-m", "pytest", "-q"]

    result = runner.run_tests(
        project_workspace=tmp_path,
        test_commands=[command],
    )[0]

    assert len(docker_runner.calls) == 1
    assert docker_runner.calls[0]["command"] == [
        "python",
        "-I",
        "-m",
        "pytest",
        "--version",
    ]
    assert docker_runner.calls[0]["mount_workspace"] is False
    assert result["status"] == "incomplete"
    assert result["classification"] == "environment_failure"
    assert result["exit_code"] == 1
    assert "No module named pytest" in result["output"]


def test_available_pytest_runs_original_command_and_preserves_classification(
    tmp_path: Path,
) -> None:
    docker_runner = FakeDockerRunner(
        [
            _docker_result(
                VerificationStatus.INCOMPLETE,
                0,
                "pytest 8.3.0",
                "environment_inconclusive",
            ),
            _docker_result(
                VerificationStatus.FAILED,
                1,
                "1 failed",
                "security_test_failed",
            ),
        ]
    )
    runner = ProjectTestRunner(docker_runner=docker_runner, local_fallback=True)
    command = ["python", "-m", "pytest", "-q", "tests"]

    result = runner.run_tests(
        project_workspace=tmp_path,
        test_commands=[command],
    )[0]

    assert [call["command"] for call in docker_runner.calls] == [
        ["python", "-I", "-m", "pytest", "--version"],
        command,
    ]
    assert all(call["image"] == "python:3.12-slim" for call in docker_runner.calls)
    assert all(call["project_workspace"] == tmp_path for call in docker_runner.calls)
    assert [call["mount_workspace"] for call in docker_runner.calls] == [False, True]
    assert result["status"] == "failed"
    assert result["classification"] == "security_test_failed"


def test_non_pytest_docker_command_runs_without_preflight(tmp_path: Path) -> None:
    docker_runner = FakeDockerRunner(
        [
            _docker_result(
                VerificationStatus.PASSED,
                0,
                "checks passed",
                "security_test_pass",
            )
        ]
    )
    runner = ProjectTestRunner(docker_runner=docker_runner)
    command = ["python", "scripts/check.py"]

    result = runner.run_tests(
        project_workspace=tmp_path,
        test_commands=[command],
    )[0]

    assert [call["command"] for call in docker_runner.calls] == [command]
    assert result["status"] == "passed"
    assert result["classification"] == "security_test_pass"


def test_local_fallback_does_not_run_pytest_preflight(
    tmp_path: Path, monkeypatch
) -> None:
    calls: list[list[str]] = []

    class LocalResult:
        returncode = 0
        stdout = "ok"
        stderr = ""

    def fake_run(command, **kwargs):
        calls.append(command)
        return LocalResult()

    monkeypatch.setattr("app.verification.test_runner.subprocess.run", fake_run)
    runner = ProjectTestRunner(
        docker_runner=FakeDockerRunner([]), local_fallback=True
    )
    runner.docker_runner.allowed_image = None
    command = ["python", "-m", "pytest", "-q"]

    result = runner.run_tests(
        project_workspace=tmp_path,
        test_commands=[command],
    )[0]

    assert calls == [command]
    assert result["status"] == "passed"
    assert result["classification"] == "local_execution"


def test_docker_runner_rejects_unconfigured_image_before_execution(
    tmp_path: Path, monkeypatch
) -> None:
    runner = DockerRunner(allowed_image="hybrid-verifier:1")
    monkeypatch.setattr(
        DockerRunner,
        "_docker_available",
        staticmethod(lambda: pytest.fail("Docker must not run for an unlisted image")),
    )

    result = runner.run_in_container(
        image="other-image:latest",
        command=["python", "-m", "pytest"],
        project_workspace=tmp_path,
    )

    assert result.status == VerificationStatus.INCOMPLETE
    assert result.classification == "environment_failure"
    assert "not in the allowed list" in result.error


def test_docker_runner_requires_an_allowed_image(tmp_path: Path) -> None:
    result = DockerRunner().run_in_container(
        image="hybrid-verifier:1",
        command=["python", "-m", "pytest"],
        project_workspace=tmp_path,
    )

    assert result.status == VerificationStatus.INCOMPLETE
    assert result.classification == "environment_failure"
    assert "No allowed Docker image configured" in result.error
