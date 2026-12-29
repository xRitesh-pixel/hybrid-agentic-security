from pathlib import Path

import pytest

from app.analysis.context_builder import ContextBuildError, build_finding_context


def test_build_finding_context_includes_imports_and_enclosing_scopes(
    tmp_path: Path,
) -> None:
    workspace = tmp_path / "workspace"
    source_file = workspace / "src" / "example.py"
    source_file.parent.mkdir(parents=True)
    source_file.write_text(
        "import os\n"
        "\n"
        "class Example:\n"
        "    def check(self, value):\n"
        "        return os.path.basename(value)\n",
        encoding="utf-8",
    )

    context = build_finding_context(
        workspace,
        "src/example.py",
        5,
    )

    assert context.file_path == "src/example.py"
    assert context.excerpt_start_line == 4
    assert context.enclosing_symbols == ["Example", "check"]
    assert context.imports == ["import os"]
    assert "return os.path.basename(value)" in context.excerpt
    assert context.truncated is False


def test_build_finding_context_rejects_paths_outside_workspace(
    tmp_path: Path,
) -> None:
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    outside_file = tmp_path / "outside.py"
    outside_file.write_text("value = 1\n", encoding="utf-8")

    with pytest.raises(ContextBuildError, match="outside its workspace"):
        build_finding_context(workspace, "../outside.py", 1)


def test_build_finding_context_rejects_invalid_python_and_out_of_range_lines(
    tmp_path: Path,
) -> None:
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    (workspace / "invalid.py").write_text("def broken(:\n", encoding="utf-8")
    (workspace / "valid.py").write_text("value = 1\n", encoding="utf-8")

    with pytest.raises(ContextBuildError, match="syntax error"):
        build_finding_context(workspace, "invalid.py", 1)
    with pytest.raises(ContextBuildError, match="outside"):
        build_finding_context(workspace, "valid.py", 2)


def test_build_finding_context_bounds_large_source_excerpt(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    lines = ["def example():"]
    lines.extend(f"    value_{index} = {index}" for index in range(50))
    lines.append("    return value_49")
    (workspace / "large.py").write_text("\n".join(lines), encoding="utf-8")

    context = build_finding_context(
        workspace,
        "large.py",
        26,
        max_excerpt_lines=5,
        max_excerpt_bytes=200,
    )

    assert len(context.excerpt.splitlines()) <= 5
    assert len(context.excerpt.encode("utf-8")) <= 200
    assert context.excerpt_start_line == 24
    assert context.truncated is True
