from pathlib import Path

from app.scanners.bandit_scanner import BanditScanner
from app.scanners.scanner import ScanFinding
from app.scanners.semgrep_scanner import SemgrepScanner


def scan_project(workspace: Path) -> list[ScanFinding]:
    findings = SemgrepScanner().scan(workspace)
    findings.extend(BanditScanner().scan(workspace))
    return deduplicate_findings(findings)


def deduplicate_findings(findings: list[ScanFinding]) -> list[ScanFinding]:
    unique_findings = list(dict.fromkeys(findings))
    return sorted(
        unique_findings,
        key=lambda finding: (
            finding.scanner,
            finding.file_path,
            finding.line_number,
            finding.rule_id,
            finding.title,
            finding.description,
        ),
    )
