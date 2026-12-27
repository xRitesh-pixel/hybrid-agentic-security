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


class SemgrepScanner(Scanner):
    def __init__(
        self,
        *,
        config: str = "p/python",
        executable: str | None = None,
        timeout_seconds: int = 300,
    ) -> None:
        if not config.strip():
            raise ValueError("Semgrep ruleset configuration cannot be blank.")
        if timeout_seconds <= 0:
            raise ValueError("Scanner timeout must be positive.")
        self.config = config
        self.executable = executable
        self.timeout_seconds = timeout_seconds

    def scan(self, target: Path) -> list[ScanFinding]:
        target = validate_target(target)
        executable = resolve_executable("semgrep", self.executable)
        report = run_json_scanner(
            scanner_name="Semgrep",
            executable=executable,
            arguments=[
                "scan",
                "--config",
                self.config,
                "--metrics=off",
                "--json",
                ".",
            ],
            target=target,
            timeout_seconds=self.timeout_seconds,
            environment={"SEMGREP_SEND_METRICS": "off"},
        )
        return _parse_report(report, target)


def _parse_report(report: Any, target: Path) -> list[ScanFinding]:
    if not isinstance(report, dict):
        raise ScannerError("Semgrep returned an invalid report object.")

    errors = report.get("errors", [])
    if not isinstance(errors, list):
        raise ScannerError("Semgrep report has an invalid errors field.")
    if errors:
        message = bounded_text(str(errors[0]))
        raise ScannerError(f"Semgrep reported scan errors: {message}")

    results = report.get("results")
    if not isinstance(results, list):
        raise ScannerError("Semgrep report is missing its results list.")

    findings: list[ScanFinding] = []
    for result in results:
        if not isinstance(result, dict):
            raise ScannerError("Semgrep report contains an invalid finding.")
        extra = result.get("extra")
        start = result.get("start")
        if not isinstance(extra, dict) or not isinstance(start, dict):
            raise ScannerError("Semgrep finding is missing source details.")

        rule_id = required_text(result.get("check_id"), "rule id", "Semgrep")
        severity = required_text(extra.get("severity"), "severity", "Semgrep").upper()
        metadata = extra.get("metadata")
        if not isinstance(metadata, dict):
            metadata = {}
        confidence = metadata.get("confidence")
        if not isinstance(confidence, str):
            confidence = None

        findings.append(
            ScanFinding(
                scanner="semgrep",
                rule_id=rule_id,
                title=bounded_text(metadata.get("shortDescription"))
                or rule_id,
                severity=canonical_severity(severity),
                scanner_severity=severity,
                file_path=relative_finding_path(target, result.get("path")),
                line_number=required_line(start.get("line"), "Semgrep"),
                description=bounded_text(
                    required_text(extra.get("message"), "message", "Semgrep")
                ),
                confidence=confidence.upper() if confidence else None,
                evidence=bounded_text(extra.get("lines")),
            )
        )

    return findings
