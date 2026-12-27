import hashlib
import re
import stat
import unicodedata
import zipfile
import zlib
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

MAX_ARCHIVE_BYTES = 100 * 1024 * 1024
MAX_ARCHIVE_ENTRIES = 15_000
MAX_TOTAL_UNCOMPRESSED_BYTES = 250 * 1024 * 1024
MAX_SINGLE_FILE_BYTES = 50 * 1024 * 1024
MAX_COMPRESSION_RATIO = 200
MAX_MEMBER_PATH_CHARS = 240
COPY_CHUNK_BYTES = 64 * 1024
SUPPORTED_COMPRESSION = {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}
WINDOWS_RESERVED_NAMES = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{index}" for index in range(1, 10)),
    *(f"LPT{index}" for index in range(1, 10)),
}


class ProjectArchiveError(ValueError):
    pass


class ProjectArchiveTooLarge(ProjectArchiveError):
    pass


@dataclass(frozen=True)
class StoredArchive:
    size_bytes: int
    sha256: str


@dataclass(frozen=True)
class ArchiveEntry:
    info: zipfile.ZipInfo
    path: tuple[str, ...]
    is_directory: bool


def store_uploaded_archive(source: BinaryIO, destination: Path) -> StoredArchive:
    digest = hashlib.sha256()
    size_bytes = 0
    source.seek(0)

    with destination.open("xb") as target:
        while chunk := source.read(COPY_CHUNK_BYTES):
            size_bytes += len(chunk)
            if size_bytes > MAX_ARCHIVE_BYTES:
                raise ProjectArchiveTooLarge(
                    "The ZIP archive exceeds the 100 MiB upload limit."
                )
            digest.update(chunk)
            target.write(chunk)

    if size_bytes == 0:
        raise ProjectArchiveError("The uploaded ZIP archive is empty.")

    return StoredArchive(size_bytes=size_bytes, sha256=digest.hexdigest())


def extract_project_archive(archive_path: Path, destination: Path) -> None:
    if not zipfile.is_zipfile(archive_path):
        raise ProjectArchiveError("The uploaded file is not a valid ZIP archive.")

    try:
        with zipfile.ZipFile(archive_path) as archive:
            entries = _validate_archive(archive.infolist())
            root_prefix = _single_root_prefix(entries)
            entries = [
                ArchiveEntry(
                    info=entry.info,
                    path=entry.path[1:] if root_prefix else entry.path,
                    is_directory=entry.is_directory,
                )
                for entry in entries
            ]
            entries = [entry for entry in entries if entry.path]
            _validate_path_collisions(entries)

            if not any(not entry.is_directory for entry in entries):
                raise ProjectArchiveError(
                    "The ZIP archive must contain at least one project file."
                )

            destination.mkdir(parents=True, exist_ok=True)
            resolved_root = destination.resolve()
            total_written = 0

            for entry in entries:
                target = destination.joinpath(*entry.path)
                if entry.is_directory:
                    target.mkdir(parents=True, exist_ok=True)
                    continue

                target.parent.mkdir(parents=True, exist_ok=True)
                resolved_target = target.resolve()
                try:
                    resolved_target.relative_to(resolved_root)
                except ValueError as exc:
                    raise ProjectArchiveError(
                        "A ZIP entry resolves outside the project workspace."
                    ) from exc

                file_written = 0
                with archive.open(entry.info, "r") as source:
                    with resolved_target.open("xb") as target_file:
                        while chunk := source.read(COPY_CHUNK_BYTES):
                            file_written += len(chunk)
                            total_written += len(chunk)
                            if file_written > MAX_SINGLE_FILE_BYTES:
                                raise ProjectArchiveTooLarge(
                                    "A ZIP entry exceeds the 50 MiB per-file limit."
                                )
                            if total_written > MAX_TOTAL_UNCOMPRESSED_BYTES:
                                raise ProjectArchiveTooLarge(
                                    "The expanded project exceeds the 250 MiB limit."
                                )
                            target_file.write(chunk)

                if file_written != entry.info.file_size:
                    raise ProjectArchiveError(
                        "A ZIP entry did not match its declared uncompressed size."
                    )
    except ProjectArchiveError:
        raise
    except (
        EOFError,
        NotImplementedError,
        RuntimeError,
        zipfile.BadZipFile,
        zlib.error,
    ) as exc:
        raise ProjectArchiveError(
            "The ZIP archive is corrupt or uses unsupported compression."
        ) from exc


def _validate_archive(infos: list[zipfile.ZipInfo]) -> list[ArchiveEntry]:
    if not infos:
        raise ProjectArchiveError("The ZIP archive contains no entries.")
    if len(infos) > MAX_ARCHIVE_ENTRIES:
        raise ProjectArchiveTooLarge(
            "The ZIP archive exceeds the 15,000-entry limit."
        )

    entries: list[ArchiveEntry] = []
    total_uncompressed = 0

    for info in infos:
        path, is_directory = _validate_member(info)
        if info.flag_bits & 0x1:
            raise ProjectArchiveError("Encrypted ZIP entries are not accepted.")
        if info.compress_type not in SUPPORTED_COMPRESSION:
            raise ProjectArchiveError(
                "Only stored and deflated ZIP entries are accepted."
            )
        if is_directory and info.file_size != 0:
            raise ProjectArchiveError("ZIP directory entries cannot contain data.")

        if not is_directory:
            if info.file_size > MAX_SINGLE_FILE_BYTES:
                raise ProjectArchiveTooLarge(
                    "A ZIP entry exceeds the 50 MiB per-file limit."
                )
            total_uncompressed += info.file_size
            if total_uncompressed > MAX_TOTAL_UNCOMPRESSED_BYTES:
                raise ProjectArchiveTooLarge(
                    "The expanded project exceeds the 250 MiB limit."
                )
            if info.file_size:
                if info.compress_size == 0:
                    raise ProjectArchiveError(
                        "A ZIP entry has an invalid compressed size."
                    )
                ratio = info.file_size / info.compress_size
                if ratio > MAX_COMPRESSION_RATIO:
                    raise ProjectArchiveTooLarge(
                        "A ZIP entry exceeds the maximum compression ratio."
                    )

        entries.append(
            ArchiveEntry(info=info, path=path, is_directory=is_directory)
        )

    return entries


def _validate_member(info: zipfile.ZipInfo) -> tuple[tuple[str, ...], bool]:
    raw_name = info.filename
    if not raw_name or "\x00" in raw_name:
        raise ProjectArchiveError("The ZIP archive contains an invalid entry name.")

    normalized_name = raw_name.replace("\\", "/")
    if normalized_name.startswith("/") or re.match(
        r"^[A-Za-z]:", normalized_name
    ):
        raise ProjectArchiveError("Absolute ZIP entry paths are not accepted.")

    mode = (info.external_attr >> 16) & 0xFFFF
    file_type = stat.S_IFMT(mode)
    if file_type == stat.S_IFLNK:
        raise ProjectArchiveError(
            "ZIP archives containing symbolic links are not accepted."
        )
    if file_type not in (0, stat.S_IFREG, stat.S_IFDIR):
        raise ProjectArchiveError("Special filesystem entries are not accepted.")

    is_directory = normalized_name.endswith("/") or file_type == stat.S_IFDIR
    if normalized_name.endswith("/"):
        normalized_name = normalized_name[:-1]
    if not normalized_name or len(normalized_name) > MAX_MEMBER_PATH_CHARS:
        raise ProjectArchiveError("A ZIP entry has an invalid or overly long path.")

    parts = tuple(normalized_name.split("/"))
    if any(part in ("", ".", "..") for part in parts):
        raise ProjectArchiveError("Unsafe ZIP entry paths are not accepted.")

    for part in parts:
        if (
            any(ord(character) < 32 or character in '<>:"|?*' for character in part)
            or part.endswith((" ", "."))
            or part.split(".", 1)[0].upper() in WINDOWS_RESERVED_NAMES
        ):
            raise ProjectArchiveError(
                "A ZIP entry uses a name that is unsafe on supported filesystems."
            )

    if file_type == stat.S_IFREG and is_directory:
        raise ProjectArchiveError("A ZIP entry has conflicting file metadata.")

    return parts, is_directory


def _single_root_prefix(entries: list[ArchiveEntry]) -> bool:
    roots = {entry.path[0] for entry in entries if entry.path}
    top_level_files = [
        entry
        for entry in entries
        if len(entry.path) == 1 and not entry.is_directory
    ]
    return len(roots) == 1 and not top_level_files


def _validate_path_collisions(entries: list[ArchiveEntry]) -> None:
    entry_types: dict[tuple[str, ...], bool] = {}
    file_paths: set[tuple[str, ...]] = set()

    for entry in entries:
        key = tuple(
            unicodedata.normalize("NFC", part).casefold() for part in entry.path
        )
        if key in entry_types:
            raise ProjectArchiveError(
                "The ZIP archive contains duplicate or case-colliding paths."
            )
        entry_types[key] = entry.is_directory
        if not entry.is_directory:
            file_paths.add(key)

    for key in entry_types:
        if any(key[:index] in file_paths for index in range(1, len(key))):
            raise ProjectArchiveError(
                "A ZIP file entry conflicts with a directory path."
            )
