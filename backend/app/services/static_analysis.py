from pathlib import Path

from app.scanners.bandit_scanner import BanditScanner
from app.scanners.scanner import ScanFinding
from app.scanners.semgrep_scanner import SemgrepScanner


def scan_project(workspace: Path) -> list[ScanFinding]:
    findings = SemgrepScanner().scan(workspace)
    findings.extend(BanditScanner().scan(workspace))
    return sorted(
        findings,
        key=lambda finding: (
            finding.scanner,
            finding.file_path,
            finding.line_number,
            finding.rule_id,
        ),
    )
