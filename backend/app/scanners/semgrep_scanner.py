from pathlib import Path

from app.scanners.scanner import ScanFinding, Scanner


class SemgrepScanner(Scanner):
    def scan(self, target: Path) -> list[ScanFinding]:
        raise NotImplementedError(
            "Semgrep integration requires an explicit command and ruleset configuration."
        )
