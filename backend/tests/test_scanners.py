import json
import subprocess
from pathlib import Path

import pytest

from app.scanners.bandit_scanner import BanditScanner
from app.scanners.scanner import ScannerError
from app.scanners.semgrep_scanner import SemgrepScanner


def test_semgrep_scan_normalizes_findings_and_disables_metrics(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "source"
    target.mkdir()
    (target / "app.py").write_text("print('hello')\n", encoding="utf-8")
    payload = {
        "errors": [],
        "results": [
            {
                "check_id": "python.security.test",
                "path": "app.py",
                "start": {"line": 1},
                "extra": {
                    "severity": "WARNING",
                    "message": "Review this call.",
                    "lines": "print('hello')",
                    "metadata": {"shortDescription": "Review call"},
                },
            }
        ],
    }
    _mock_executable(monkeypatch, "semgrep")

    def run(command, **kwargs):
        assert command == [
            "C:\\tools\\semgrep.exe",
            "scan",
            "--config",
            "p/python",
            "--metrics=off",
            "--json",
            ".",
        ]
        assert kwargs["cwd"] == target
        assert kwargs["env"]["SEMGREP_SEND_METRICS"] == "off"
        return subprocess.CompletedProcess(command, 0, json.dumps(payload), "")

    monkeypatch.setattr("app.scanners.scanner.subprocess.run", run)

    findings = SemgrepScanner().scan(target)

    assert len(findings) == 1
    assert findings[0].scanner == "semgrep"
    assert findings[0].rule_id == "python.security.test"
    assert findings[0].title == "Review call"
    assert findings[0].severity == "MEDIUM"
    assert findings[0].scanner_severity == "WARNING"
    assert findings[0].file_path == "app.py"
    assert findings[0].line_number == 1
    assert findings[0].evidence == "print('hello')"


def test_bandit_scan_normalizes_findings(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "source"
    target.mkdir()
    (target / "app.py").write_text("assert True\n", encoding="utf-8")
    payload = {
        "errors": [],
        "results": [
            {
                "test_id": "B101",
                "test_name": "assert_used",
                "filename": str(target / "app.py"),
                "line_number": 1,
                "issue_severity": "LOW",
                "issue_confidence": "HIGH",
                "issue_text": "Use of assert detected.",
                "code": "1 assert True",
            }
        ],
    }
    _mock_executable(monkeypatch, "bandit")

    def run(command, **kwargs):
        assert command == [
            "C:\\tools\\bandit.exe",
            "-r",
            ".",
            "-f",
            "json",
            "--exit-zero",
        ]
        assert kwargs["cwd"] == target
        return subprocess.CompletedProcess(
            command,
            0,
            "Working... 100%\n" + json.dumps(payload),
            "",
        )

    monkeypatch.setattr("app.scanners.scanner.subprocess.run", run)

    findings = BanditScanner().scan(target)

    assert len(findings) == 1
    assert findings[0].scanner == "bandit"
    assert findings[0].rule_id == "B101"
    assert findings[0].title == "assert_used"
    assert findings[0].severity == "LOW"
    assert findings[0].scanner_severity == "LOW"
    assert findings[0].file_path == "app.py"
    assert findings[0].line_number == 1
    assert findings[0].confidence == "HIGH"


@pytest.mark.parametrize("scanner_name", ["semgrep", "bandit"])
def test_scanner_rejects_paths_outside_target(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, scanner_name: str
) -> None:
    target = tmp_path / "source"
    target.mkdir()
    _mock_executable(monkeypatch, scanner_name)
    payload = _finding_payload(scanner_name, "../outside.py")
    monkeypatch.setattr(
        "app.scanners.scanner.subprocess.run",
        lambda command, **kwargs: subprocess.CompletedProcess(
            command, 0, json.dumps(payload), ""
        ),
    )
    scanner = SemgrepScanner() if scanner_name == "semgrep" else BanditScanner()

    with pytest.raises(ScannerError, match="outside the target directory"):
        scanner.scan(target)


@pytest.mark.parametrize("scanner_name", ["semgrep", "bandit"])
def test_scanner_surfaces_nonzero_process_exit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, scanner_name: str
) -> None:
    target = tmp_path / "source"
    target.mkdir()
    _mock_executable(monkeypatch, scanner_name)
    monkeypatch.setattr(
        "app.scanners.scanner.subprocess.run",
        lambda command, **kwargs: subprocess.CompletedProcess(
            command, 2, "", "invalid ruleset"
        ),
    )
    scanner = SemgrepScanner() if scanner_name == "semgrep" else BanditScanner()

    with pytest.raises(ScannerError, match="invalid ruleset"):
        scanner.scan(target)


def test_scanner_surfaces_timeout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "source"
    target.mkdir()
    _mock_executable(monkeypatch, "bandit")

    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired(args[0], kwargs["timeout"])

    monkeypatch.setattr("app.scanners.scanner.subprocess.run", timeout)

    with pytest.raises(ScannerError, match="exceeded its 300-second timeout"):
        BanditScanner().scan(target)


def _mock_executable(monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    monkeypatch.setattr(
        "app.scanners.scanner.shutil.which",
        lambda requested: f"C:\\tools\\{requested}.exe",
    )


def _finding_payload(scanner_name: str, path: str) -> dict:
    if scanner_name == "semgrep":
        return {
            "errors": [],
            "results": [
                {
                    "check_id": "test.rule",
                    "path": path,
                    "start": {"line": 1},
                    "extra": {
                        "severity": "ERROR",
                        "message": "test",
                        "lines": "pass",
                    },
                }
            ],
        }
    return {
        "errors": [],
        "results": [
            {
                "test_id": "B101",
                "test_name": "assert_used",
                "filename": path,
                "line_number": 1,
                "issue_severity": "LOW",
                "issue_text": "test",
            }
        ],
    }
