from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ScanFinding:
    title: str
    severity: str
    file_path: str
    description: str


class Scanner(ABC):
    @abstractmethod
    def scan(self, target: Path) -> list[ScanFinding]:
        """Inspect a local project directory and return structured findings."""
