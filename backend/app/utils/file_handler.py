from pathlib import Path


def resolve_within(root: Path, relative_path: str) -> Path:
    """Resolve a relative path and ensure it stays inside the selected root."""
    base = root.resolve()
    candidate = (base / relative_path).resolve()
    if not candidate.is_relative_to(base):
        raise ValueError("Path must stay within the selected root")
    return candidate
