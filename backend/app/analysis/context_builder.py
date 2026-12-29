import ast
from pathlib import Path

from pydantic import BaseModel

from app.analysis.ast_parser import parse_python


def build_file_context(path: Path, *, max_bytes: int = 100_000) -> str:
    """Read bounded UTF-8 source context from a caller-selected file."""
    if max_bytes <= 0:
        raise ValueError("max_bytes must be positive")
    with path.open("rb") as source_file:
        content = source_file.read(max_bytes + 1)
    if len(content) > max_bytes:
        raise ValueError(f"File exceeds the {max_bytes}-byte context limit")
    return content.decode("utf-8")


class ContextBuildError(ValueError):
    pass


class ASTContext(BaseModel):
    file_path: str
    line_number: int
    excerpt_start_line: int
    enclosing_symbols: list[str]
    imports: list[str]
    excerpt: str
    truncated: bool


def build_finding_context(
    workspace: Path,
    file_path: str,
    line_number: int,
    *,
    max_source_bytes: int = 100_000,
    max_excerpt_bytes: int = 16_000,
    max_excerpt_lines: int = 120,
    max_import_count: int = 20,
    max_import_bytes: int = 4_000,
) -> ASTContext:
    if (
        isinstance(line_number, bool)
        or not isinstance(line_number, int)
        or line_number < 1
    ):
        raise ContextBuildError("Finding line number must be a positive integer.")
    if min(
        max_source_bytes,
        max_excerpt_bytes,
        max_excerpt_lines,
        max_import_count,
        max_import_bytes,
    ) <= 0:
        raise ContextBuildError("Context limits must be positive.")

    root = _resolve_workspace(workspace)
    target = _resolve_source_file(root, file_path)
    try:
        source = build_file_context(target, max_bytes=max_source_bytes)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise ContextBuildError(
            f"Could not read Python source file {file_path!r}: {exc}"
        ) from exc

    try:
        module = parse_python(source)
    except SyntaxError as exc:
        raise ContextBuildError(
            f"Python source {file_path!r} has a syntax error at line {exc.lineno}."
        ) from exc
    except RecursionError as exc:
        raise ContextBuildError(
            f"Python source {file_path!r} is too deeply nested to parse."
        ) from exc

    lines = source.splitlines()
    if line_number > len(lines):
        raise ContextBuildError(
            f"Finding line {line_number} is outside {file_path!r}."
        )

    scopes = [
        node
        for node in ast.walk(module)
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
        and _node_start(node) <= line_number <= _node_end(node)
    ]
    scopes.sort(key=lambda node: (_node_start(node), -_node_end(node)))
    enclosing_symbols = [node.name for node in scopes]
    scope = min(scopes, key=lambda node: _node_end(node) - _node_start(node)) if scopes else None
    start_line = _node_start(scope) if scope is not None else 1
    end_line = _node_end(scope) if scope is not None else len(lines)
    excerpt, excerpt_truncated, excerpt_start_line = _bounded_excerpt(
        lines,
        start_line=start_line,
        end_line=end_line,
        line_number=line_number,
        max_lines=max_excerpt_lines,
        max_bytes=max_excerpt_bytes,
    )
    imports, imports_truncated = _module_imports(
        module,
        lines,
        max_count=max_import_count,
        max_bytes=max_import_bytes,
    )

    return ASTContext(
        file_path=target.relative_to(root).as_posix(),
        line_number=line_number,
        excerpt_start_line=excerpt_start_line,
        enclosing_symbols=enclosing_symbols,
        imports=imports,
        excerpt=excerpt,
        truncated=excerpt_truncated or imports_truncated,
    )


def _resolve_workspace(workspace: Path) -> Path:
    try:
        root = workspace.resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise ContextBuildError("Project workspace is unavailable.") from exc
    if not root.is_dir():
        raise ContextBuildError("Project workspace is not a directory.")
    return root


def _resolve_source_file(root: Path, file_path: str) -> Path:
    if not isinstance(file_path, str) or not file_path.strip():
        raise ContextBuildError("Finding source path must be a non-empty relative path.")
    relative_path = Path(file_path)
    if relative_path.is_absolute():
        raise ContextBuildError("Finding source path must be relative to its workspace.")
    try:
        target = (root / relative_path).resolve(strict=True)
        target.relative_to(root)
    except (OSError, RuntimeError, ValueError) as exc:
        raise ContextBuildError(
            "Finding source path is unavailable or outside its workspace."
        ) from exc
    if not target.is_file() or target.suffix.lower() != ".py":
        raise ContextBuildError("Finding source must be a Python file.")
    return target


def _node_start(node: ast.AST) -> int:
    decorator_lines = [
        decorator.lineno
        for decorator in getattr(node, "decorator_list", [])
        if hasattr(decorator, "lineno")
    ]
    return min([node.lineno, *decorator_lines])


def _node_end(node: ast.AST) -> int:
    return getattr(node, "end_lineno", None) or node.lineno


def _bounded_excerpt(
    lines: list[str],
    *,
    start_line: int,
    end_line: int,
    line_number: int,
    max_lines: int,
    max_bytes: int,
) -> tuple[str, bool, int]:
    first = max(start_line, line_number - max_lines // 2)
    last = min(end_line, first + max_lines - 1)
    first = max(start_line, last - max_lines + 1)
    selected = lines[first - 1 : last]
    truncated = first > start_line or last < end_line

    while len("\n".join(selected).encode("utf-8")) > max_bytes and len(selected) > 1:
        if line_number - first > last - line_number:
            selected.pop(0)
            first += 1
        else:
            selected.pop()
            last -= 1
        truncated = True

    excerpt = "\n".join(selected)
    encoded_excerpt = excerpt.encode("utf-8")
    if len(encoded_excerpt) > max_bytes:
        excerpt = encoded_excerpt[:max_bytes].decode("utf-8", errors="ignore")
        truncated = True
    return excerpt, truncated, first


def _module_imports(
    module: ast.Module,
    lines: list[str],
    *,
    max_count: int,
    max_bytes: int,
) -> tuple[list[str], bool]:
    imports: list[str] = []
    byte_count = 0
    truncated = False
    for node in module.body:
        if not isinstance(node, (ast.Import, ast.ImportFrom)):
            continue
        start = node.lineno
        end = _node_end(node)
        statement = "\n".join(lines[start - 1 : end])
        statement_bytes = len(statement.encode("utf-8"))
        if len(imports) >= max_count or byte_count + statement_bytes > max_bytes:
            truncated = True
            continue
        imports.append(statement)
        byte_count += statement_bytes
    return imports, truncated
