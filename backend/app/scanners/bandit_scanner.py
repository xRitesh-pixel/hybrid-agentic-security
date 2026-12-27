from pathlib import Path

from pathlib import Path
from typing import Any

from app.scanners.scanner import ScanFinding, Scanner
from app.scanners.scanner import ScannerError
from app.scanners.scanner import bounded_text
from app.scanners.scanner import canonical_severity
from app.scanners.scanner import relative_finding_path
from app.scanners.scanner import required_line
from app.scanners.scanner import required_text
from app.scanners.scanner import resolve_executable
from app.scanners.scanner import run_json_scanner
from app.scanners.scanner import validate_target


class BanditScanner(Scanner):
    def __init__(
        self,
        *,
        executable: str | None = None,
        timeout_seconds: int = 300,
    ) -> None:
        if timeout_seconds <= 0:
            raise ValueError("Scanner timeout must be positive.")
        self.executable = executable
        self.timeout_seconds = timeout_seconds

    def scan(self, target: Path) -> list[ScanFinding]:
        target = validate_target(target)
        executable = resolve_executable("bandit", self.executable)
        report = run_json_scanner(
            scanner_name="Bandit",
            executable=executable,
            arguments=["-r", ".", "-f", "json", "--exit-zero"],
            target=target,
            timeout_seconds=self.timeout_seconds,
        )
        return _parse_report(report, target)


def _parse_report(report: Any, target: Path) -> list[ScanFinding]:
    if not isinstance(report, dict):
        raise ScannerError("Bandit returned an invalid report object.")

    errors = report.get("errors", [])
    if not isinstance(errors, list):
        raise ScannerError("Bandit report has an invalid errors field.")
    if errors:
        message = bounded_text(str(errors[0]))
        raise ScannerError(f"Bandit reported scan errors: {message}")

    results = report.get("results")
    if not isinstance(results, list):
        raise ScannerError("Bandit report is missing its results list.")

    findings: list[ScanFinding] = []
    for result in results:
        if not isinstance(result, dict):
            raise ScannerError("Bandit report contains an invalid finding.")

        rule_id = required_text(result.get("test_id"), "rule id", "Bandit")
        severity = required_text(
            result.get("issue_severity"), "severity", "Bandit"
        ).upper()
        confidence = result.get("issue_confidence")
        if not isinstance(confidence, str):
            confidence = None
        title = result.get("test_name")
        if not isinstance(title, str) or not title.strip():
            title = rule_id

        findings.append(
            ScanFinding(
                scanner="bandit",
                rule_id=rule_id,
                title=bounded_text(title),
                severity=canonical_severity(severity),
                scanner_severity=severity,
                file_path=relative_finding_path(target, result.get("filename")),
                line_number=required_line(result.get("line_number"), "Bandit"),
                description=bounded_text(
                    required_text(result.get("issue_text"), "issue text", "Bandit")
                ),
                confidence=confidence.upper() if confidence else None,
                evidence=bounded_text(result.get("code")),
            )
        )

    return findings
