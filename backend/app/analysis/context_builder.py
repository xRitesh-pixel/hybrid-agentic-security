from pathlib import Path


def build_file_context(path: Path, *, max_bytes: int = 100_000) -> str:
    """Read bounded UTF-8 source context from a caller-selected file."""
    if max_bytes <= 0:
        raise ValueError("max_bytes must be positive")
    with path.open("rb") as source_file:
        content = source_file.read(max_bytes + 1)
    if len(content) > max_bytes:
        raise ValueError(f"File exceeds the {max_bytes}-byte context limit")
    return content.decode("utf-8")
