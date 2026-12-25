"""Read-only-Wartungsscan: Bestandsaufnahme ohne Schreibzugriff."""

from __future__ import annotations

from pathlib import Path

from epuby.core.epub import read_metadata
from epuby.core.maintenance.fs import (
    archive_epub_files,
    current_reader_keys,
    dir_size,
    format_error,
    iter_child_dirs,
    iter_regular_files,
)
from epuby.core.maintenance.models import (
    InvalidEpub,
    MaintenanceFile,
    MaintenanceScan,
    MissingArchive,
    MissingCover,
)
from epuby.core.storage import safe_cover_path


def scan_maintenance(archive_dir: Path, data_dir: Path, books: list[dict]) -> MaintenanceScan:
    """Reine Bestandsaufnahme ohne Schreibzugriff auf Dateien oder DB."""
    archive_dir = Path(archive_dir)
    data_dir = Path(data_dir)
    scan = MaintenanceScan()

    scan.orphan_covers = _orphan_covers(data_dir, books)
    scan.stale_reader_caches = _stale_reader_caches(archive_dir, data_dir)
    scan.missing_covers = _missing_covers(data_dir, books)
    scan.trash_files = _trash_files(archive_dir)
    _scan_archive(scan, archive_dir, books)
    return scan


def _orphan_covers(data_dir: Path, books: list[dict]) -> list[MaintenanceFile]:
    referenced = {str(row.get("cover_path") or "") for row in books if row.get("cover_path")}
    orphans: list[MaintenanceFile] = []
    for path, size in iter_regular_files(data_dir / "covers"):
        try:
            rel = path.relative_to(data_dir).as_posix()
        except ValueError:
            continue
        if rel not in referenced:
            orphans.append(MaintenanceFile(rel, path, size))
    orphans.sort(key=lambda item: item.rel)
    return orphans


def _stale_reader_caches(archive_dir: Path, data_dir: Path) -> list[MaintenanceFile]:
    current_keys = current_reader_keys(archive_dir)
    stale: list[MaintenanceFile] = []
    for path in iter_child_dirs(data_dir / "reader"):
        if path.name in current_keys:
            continue
        stale.append(MaintenanceFile(f"reader/{path.name}", path, dir_size(path)))
    stale.sort(key=lambda item: item.rel)
    return stale


def _missing_covers(data_dir: Path, books: list[dict]) -> list[MissingCover]:
    missing: list[MissingCover] = []
    rows = sorted(books, key=lambda row: (str(row.get("title") or ""), int(row.get("id") or 0)))
    for row in rows:
        cover_rel = str(row.get("cover_path") or "")
        if not cover_rel:
            continue
        target = safe_cover_path(data_dir, cover_rel)
        exists = bool(target and target.is_file())
        if not exists:
            missing.append(
                MissingCover(
                    book_id=int(row.get("id") or 0),
                    title=str(row.get("title") or ""),
                    file_path=str(row.get("file_path") or ""),
                    cover_path=cover_rel,
                )
            )
    return missing


def _trash_files(archive_dir: Path) -> list[MaintenanceFile]:
    trash_root = archive_dir / ".trash"
    files: list[MaintenanceFile] = []
    for path, size in iter_regular_files(trash_root):
        try:
            rel = f".trash/{path.relative_to(trash_root).as_posix()}"
        except ValueError:
            rel = f".trash/{path.name}"
        files.append(MaintenanceFile(rel, path, size))
    files.sort(key=lambda item: item.rel)
    return files


def _scan_archive(scan: MaintenanceScan, archive_dir: Path, books: list[dict]) -> None:
    """Prüft Top-Level-EPUBs auf fehlende DB-Einträge und Defekte."""
    epub_files = list(archive_epub_files(archive_dir))
    archive_names = {path.name for path, _ in epub_files}
    db_paths = {str(row.get("file_path") or "") for row in books if row.get("file_path")}

    for row in sorted(
        books, key=lambda row: (str(row.get("file_path") or ""), int(row.get("id") or 0))
    ):
        file_path = str(row.get("file_path") or "")
        if file_path not in archive_names:
            scan.missing_archive.append(
                MissingArchive(
                    book_id=int(row.get("id") or 0),
                    title=str(row.get("title") or ""),
                    file_path=file_path,
                )
            )

    for path, size in epub_files:
        if path.name not in db_paths:
            scan.unindexed_epubs.append(MaintenanceFile(path.name, path, size))
        try:
            read_metadata(path)
        except Exception as exc:
            scan.invalid_epubs.append(
                InvalidEpub(rel=path.name, path=path, size=size, reason=format_error(exc))
            )

    scan.unindexed_epubs.sort(key=lambda item: item.rel)
    scan.invalid_epubs.sort(key=lambda item: item.rel)
