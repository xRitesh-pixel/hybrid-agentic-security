from pathlib import PurePosixPath


def validate_relative_path(path: str) -> str:
    """Reject absolute and parent-traversing paths before patch processing."""
    normalized = path.replace("\\", "/")
    candidate = PurePosixPath(normalized)
    if candidate.is_absolute() or not normalized or ".." in candidate.parts:
        raise ValueError("Patch paths must be relative and cannot traverse parents")
    return normalized
