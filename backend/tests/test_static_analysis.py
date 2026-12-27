from app.scanners.scanner import ScanFinding
from app.services.static_analysis import deduplicate_findings


def test_deduplicate_findings_removes_only_identical_scanner_results() -> None:
    finding = ScanFinding(
        scanner="bandit",
        rule_id="B101",
        title="assert_used",
        severity="LOW",
        scanner_severity="LOW",
        file_path="src/example.py",
        line_number=12,
        description="Use of assert detected.",
        confidence="HIGH",
        evidence="assert value",
    )
    different_line = ScanFinding(
        scanner="bandit",
        rule_id="B101",
        title="assert_used",
        severity="LOW",
        scanner_severity="LOW",
        file_path="src/example.py",
        line_number=13,
        description="Use of assert detected.",
        confidence="HIGH",
        evidence="assert another_value",
    )

    assert deduplicate_findings(
        [finding, finding, different_line]
    ) == [finding, different_line]
