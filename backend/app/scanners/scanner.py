from abc import ABC, abstractmethod
from dataclasses import dataclass
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from typing import Any


@dataclass(frozen=True)
class ScanFinding:
    scanner: str
    rule_id: str
    title: str
    severity: str
    scanner_severity: str
    file_path: str
    line_number: int
    description: str
    confidence: str | None = None
    evidence: str = ""


class ScannerError(RuntimeError):
    pass


class Scanner(ABC):
    @abstractmethod
    def scan(self, target: Path) -> list[ScanFinding]:
        """Inspect a local project directory and return structured findings."""


def validate_target(target: Path) -> Path:
    try:
        resolved = target.resolve(strict=True)
    except OSError as exc:
        raise ValueError(f"Scanner target does not exist: {target}") from exc
    if not resolved.is_dir():
        raise ValueError(f"Scanner target is not a directory: {resolved}")
    return resolved


def resolve_executable(name: str, configured: str | None) -> str:
    candidate_name = configured or name
    located = shutil.which(candidate_name)
    if located:
        return located

    if configured is None:
        suffix = ".exe" if os.name == "nt" else ""
        virtualenv_candidate = Path(sys.executable).resolve().parent / f"{name}{suffix}"
        if virtualenv_candidate.is_file():
            return str(virtualenv_candidate)

    raise ScannerError(
        f"{name} executable was not found. Install it or configure its executable path."
    )


def run_json_scanner(
    *,
    scanner_name: str,
    executable: str,
    arguments: list[str],
    target: Path,
    timeout_seconds: int,
    environment: dict[str, str] | None = None,
) -> Any:
    if timeout_seconds <= 0:
        raise ValueError("Scanner timeout must be positive.")

    child_environment = os.environ.copy()
    if environment:
        child_environment.update(environment)

    try:
        result = subprocess.run(
            [executable, *arguments],
            cwd=target,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_seconds,
            check=False,
            env=child_environment,
        )
    except subprocess.TimeoutExpired as exc:
        raise ScannerError(
            f"{scanner_name} exceeded its {timeout_seconds}-second timeout."
        ) from exc
    except OSError as exc:
        raise ScannerError(f"{scanner_name} could not be started: {exc}") from exc

    if result.returncode != 0:
        details = (result.stderr or result.stdout).strip()
        if len(details) > 2000:
            details = details[:2000] + "..."
        message = f": {details}" if details else ""
        raise ScannerError(
            f"{scanner_name} exited with status {result.returncode}{message}"
        )

    try:
        stdout = result.stdout.strip()
        json_start = stdout.find("{")
        json_end = stdout.rfind("}")
        if json_start >= 0 and json_end > json_start:
            stdout = stdout[json_start : json_end + 1]
        return json.loads(stdout)
    except json.JSONDecodeError as exc:
        raise ScannerError(f"{scanner_name} returned invalid JSON output.") from exc


def relative_finding_path(target: Path, reported_path: Any) -> str:
    if not isinstance(reported_path, str) or not reported_path.strip():
        raise ScannerError("Scanner finding is missing a source path.")

    path = Path(reported_path)
    candidate = path if path.is_absolute() else target / path
    try:
        relative = candidate.resolve(strict=False).relative_to(target)
    except (OSError, ValueError) as exc:
        raise ScannerError(
            f"Scanner finding path is outside the target directory: {reported_path}"
        ) from exc

    if not relative.parts:
        raise ScannerError("Scanner finding path does not identify a source file.")
    return relative.as_posix()


def required_text(value: Any, field: str, scanner_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ScannerError(f"{scanner_name} finding is missing {field}.")
    return value.strip()


def required_line(value: Any, scanner_name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ScannerError(f"{scanner_name} finding has an invalid source line.")
    return value


def canonical_severity(value: str) -> str:
    return {
        "CRITICAL": "HIGH",
        "ERROR": "HIGH",
        "HIGH": "HIGH",
        "WARNING": "MEDIUM",
        "MEDIUM": "MEDIUM",
        "INFO": "LOW",
        "LOW": "LOW",
    }.get(value.upper(), "UNKNOWN")


def bounded_text(value: Any, *, limit: int = 4000) -> str:
    if not isinstance(value, str):
        return ""
    if len(value) <= limit:
        return value
    return value[:limit] + "..."
