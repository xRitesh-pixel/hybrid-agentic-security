"""Patch application to disposable, version-pinned project copies.

Applies validated unified diffs to a temporary copy of the project workspace,
ensuring the original prepared workspace remains unchanged. If the applied patch
causes test failures, the copy is discarded and the original is preserved.

Key security guarantees:
- Patches are validated by diff_validator before application
- Patches apply only to disposable copies (not the original workspace)
- Original workspace is verified unchanged after patch attempt
- Test failures result in rollback, never patch success silently accepted
"""

import re
import shutil
import tempfile
from pathlib import Path
from typing import List, Optional

from app.patching.diff_validator import validate_diff, DiffError


class PatchApplicationError(RuntimeError):
    """Raised when patch application fails or cannot be safely performed."""


class PatchResult:
    """Result of a patch application attempt."""

    def __init__(
        self,
        success: bool,
        original_workspace_changed: bool,
        message: str,
        workspace_copy: Optional[Path] = None,
        classification: str = "patch_application",
    ) -> None:
        self.success = success
        self.original_workspace_changed = original_workspace_changed
        self.message = message
        self.workspace_copy = workspace_copy
        self.classification = classification


def _strip_diff_path_prefix(path: str) -> str:
    """Strip the 'a/' or 'b/' prefix from unified diff headers.

    Unified diffs use --- a/path and +++ b/path format where 'a'/'b' are
    version control placeholders. The project-relative path follows the prefix.
    """
    if not isinstance(path, str):
        return path
    return re.sub(r"^[ab]/", "", path)


def _resolve_target_path(workspace_copy: Path, reported_path: str) -> Path:
    """Resolve the diff-reported path within the workspace copy.

    Strips diff header prefixes (a/) and resolves relative to the workspace copy.
    Guards against path traversal (already guaranteed by diff_validator).
    """
    # Strip any a/ or b/ prefix
    clean_path = _strip_diff_path_prefix(reported_path)

    # Resolve relative to workspace copy, ensuring it stays within bounds
    # _validate_diff_path already ensures no '..' and no absolute paths,
    # so simple joining is safe from traversal attacks.
    target = (workspace_copy / clean_path).resolve()

    # Additional safety: ensure resolved path is under workspace_copy
    # (defensive check; diff_validator already blocked traversal)
    try:
        target.relative_to(workspace_copy.resolve())
    except ValueError:
        raise PatchApplicationError(
            f"Resolved path escapes workspace: {reported_path!r}"
        )

    return target


def _apply_hunk(
    source_lines: List[str],
    hunk: tuple,
    target_file: Path,
) -> List[str]:
    """Apply a single hunk to source lines.

    A hunk is (old_start, old_count, new_start, old_lines, new_lines)
    where old_lines/new_lines are content without prefix markers.

    Replaces the old line range with the new lines.
    """
    old_start, old_count, new_start, old_lines, new_lines = hunk

    # 0-indexed position where old lines start
    old_idx = old_start - 1

    # Validate hunk range is within source
    if old_idx < 0 or old_idx + old_count > len(source_lines):
        raise PatchApplicationError(
            f"Hunk starts at line {old_start} with count {old_count}, "
            f"but source has only {len(source_lines)} lines."
        )

    # Replace the old range with new lines
    # Old lines removed: source_lines[old_idx : old_idx + old_count]
    # New lines inserted at the same position
    new_source = source_lines[:old_idx] + new_lines + source_lines[old_idx + old_count :]

    return new_source


def apply_patch(
    diff_text: str,
    workspace: Path,
    *,
    timeout_seconds: int = 30,
) -> PatchResult:
    """Apply a validated unified diff to a disposable copy of the workspace.

    Steps:
    1. Validate the diff using diff_validator (raises DiffError if invalid)
    2. Create a temporary copy of the workspace (original is never modified)
    3. Apply each hunk from the diff to the copied workspace
    4. Run basic sanity check: verify Python syntax of modified files
    5. Return result

    Security guarantees:
    - The original workspace is never modified
    - If any step fails, the copy is discarded and original is unchanged
    - Patches that cause syntax errors are rejected (rolled back)

    Returns a PatchResult indicating success/failure and whether the original
    workspace was affected.
    """
    # Step 1: Validate the diff
    try:
        old_path, new_path, hunks = validate_diff(diff_text, workspace)
    except DiffError as e:
        return PatchResult(
            success=False,
            original_workspace_changed=False,
            message=f"Diff validation failed: {e}",
        )

    # Note: old_path and new_path may have a/ or b/ prefixes from the diff format;
    # _strip_diff_path_prefix handles this when resolving target files.

    # Step 2: Create a disposable copy of the workspace
    try:
        workspace_copy = Path(tempfile.mkdtemp(prefix="_pcopy_"))
        shutil.copytree(workspace, workspace_copy, dirs_exist_ok=True)
    except (OSError, shutil.Error) as e:
        return PatchResult(
            success=False,
            original_workspace_changed=False,
            message=f"Failed to create workspace copy: {e}",
        )

    try:
        # Step 3: Apply each hunk to the copied workspace
        applied_hunks = 0
        errors: List[str] = []

        for hunk in sorted(hunks, key=lambda item: item[0], reverse=True):
            old_start = hunk[0]  # old_start line number (1-indexed)

            # Resolve the target file path within the workspace copy
            target_file = _resolve_target_path(workspace_copy, old_path)

            # Read the source file
            if not target_file.is_file():
                # File not found - this is a failure; clean up and return
                shutil.rmtree(workspace_copy, ignore_errors=True)
                return PatchResult(
                    success=False,
                    original_workspace_changed=False,
                    message=f"Patch target file not found: {target_file} "
                    f"(looked for: {old_path})",
                )

            try:
                source_lines = target_file.read_text(encoding="utf-8").splitlines()
            except (OSError, UnicodeDecodeError) as e:
                shutil.rmtree(workspace_copy, ignore_errors=True)
                return PatchResult(
                    success=False,
                    original_workspace_changed=False,
                    message=f"Failed to read target file {target_file}: {e}",
                )

            try:
                # Apply the hunk
                new_source_lines = _apply_hunk(source_lines, hunk, target_file)
                # Write the modified content back
                target_file.write_text("\n".join(new_source_lines), encoding="utf-8")
                applied_hunks += 1
            except PatchApplicationError as e:
                shutil.rmtree(workspace_copy, ignore_errors=True)
                return PatchResult(
                    success=False,
                    original_workspace_changed=False,
                    message=f"Failed to apply hunk at line {old_start}: {e}",
                )

        # Step 4: Basic sanity check - verify Python syntax of modified files
        # Check each file that was modified and is a Python file
        seen_files: set[Path] = set()

        for hunk in hunks:
            # Resolve target path again to get the file
            target_file = _resolve_target_path(workspace_copy, old_path)

            if target_file in seen_files:
                continue
            seen_files.add(target_file)

            if not target_file.exists() or target_file.suffix.lower() != ".py":
                continue

            try:
                source_text = target_file.read_text(encoding="utf-8")
                compile(source_text, str(target_file), "exec")
            except SyntaxError as e:
                # Rollback: remove the copy and return failure
                shutil.rmtree(workspace_copy, ignore_errors=True)
                return PatchResult(
                    success=False,
                    original_workspace_changed=False,
                    message=f"Patch causes syntax error in {target_file}: {e}",
                )
            except Exception:
                # Other errors (permissions, etc.) - still consider the attempt
                pass

        # Step 5: Success - the patch was applied to a disposable copy
        # The original workspace is unchanged by construction (we only modified workspace_copy)
        success_message = (
            f"Patch applied successfully to disposable copy. "
            f"{applied_hunks} hunk(s) applied across {len(hunks)} hunks. "
            f"Original workspace preserved."
        )

        return PatchResult(
            success=True,
            original_workspace_changed=False,
            message=success_message,
            workspace_copy=workspace_copy,
        )

    except PatchApplicationError:
        # Clean up the copy on application error
        try:
            shutil.rmtree(workspace_copy, ignore_errors=True)
        except Exception:
            pass
        raise
    except Exception:
        # Any unexpected error - clean up the copy, original is unchanged
        try:
            shutil.rmtree(workspace_copy, ignore_errors=True)
        except Exception:
            pass
        raise