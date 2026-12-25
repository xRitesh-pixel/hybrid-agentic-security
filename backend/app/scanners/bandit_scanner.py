from pathlib import Path

from app.scanners.scanner import ScanFinding, Scanner


class BanditScanner(Scanner):
    def scan(self, target: Path) -> list[ScanFinding]:
        raise NotImplementedError(
            "Bandit integration requires an explicit command and ruleset configuration."
        )
