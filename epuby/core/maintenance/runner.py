"""Orchestrierung eines Wartungslaufs mit frischer Worker-DB-Verbindung."""

from __future__ import annotations

from pathlib import Path

from epuby.core.library import Library
from epuby.core.maintenance.actions import (
    empty_trash,
    remove_orphan_covers,
    remove_stale_reader_caches,
    repair_missing_covers,
    trash_invalid_epubs,
)
from epuby.core.maintenance.fs import record_error
from epuby.core.maintenance.models import MaintenanceOptions, MaintenanceResult


def run_maintenance(
    archive_dir: Path,
    data_dir: Path,
    options: MaintenanceOptions | None = None,
) -> MaintenanceResult:
    """Führt die gewählten Aktionen mit frischer Worker-DB-Verbindung aus."""
    archive_dir = Path(archive_dir)
    data_dir = Path(data_dir)
    opts = options if options is not None else MaintenanceOptions()
    result = MaintenanceResult()
    errors = result.errors
    lib = Library(archive_dir, data_dir)
    try:
        _run_trash_invalid(lib, opts, result, errors)
        _run_sync(lib, opts, result, errors)
        _run_repair_covers(lib, opts, result, errors, archive_dir, data_dir)
        _run_clean_covers(lib, opts, result, errors, data_dir)
        _run_clean_caches(lib, opts, result, errors, data_dir)
        _run_empty_trash(lib, opts, result, errors, archive_dir)
    finally:
        lib.close()
    return result


def _run_trash_invalid(
    lib: Library,
    opts: MaintenanceOptions,
    result: MaintenanceResult,
    errors: list[str],
) -> None:
    if not opts.trash_invalid:
        return
    operation = "Defekte EPUBs verschieben"
    try:
        moved, moved_bytes = trash_invalid_epubs(lib, errors)
        result.invalid_epubs_moved += moved
        result.invalid_epub_bytes += moved_bytes
        if moved:
            result.library_changed = True
    except Exception as exc:
        record_error(errors, operation, lib.archive_dir, exc)


def _run_sync(
    lib: Library,
    opts: MaintenanceOptions,
    result: MaintenanceResult,
    errors: list[str],
) -> None:
    if not opts.sync:
        return
    operation = "Abgleich"
    try:
        sync_stats = lib.sync()
        result.sync = sync_stats
        repaired_in_sync = int(sync_stats.get("covers_repaired", 0))
        result.covers_repaired += repaired_in_sync
        if any(
            (
                sync_stats.get("added", 0),
                sync_stats.get("updated", 0),
                sync_stats.get("removed", 0),
                repaired_in_sync,
            )
        ):
            result.library_changed = True
    except Exception as exc:
        record_error(errors, operation, lib.archive_dir, exc)


def _run_repair_covers(
    lib: Library,
    opts: MaintenanceOptions,
    result: MaintenanceResult,
    errors: list[str],
    archive_dir: Path,
    data_dir: Path,
) -> None:
    if not opts.repair_covers:
        return
    operation = "Fehlende Cover reparieren"
    try:
        result.covers_repaired += repair_missing_covers(lib, errors)
        if result.covers_repaired:
            result.library_changed = True
    except Exception as exc:
        record_error(errors, operation, data_dir, exc)


def _run_clean_covers(
    lib: Library,
    opts: MaintenanceOptions,
    result: MaintenanceResult,
    errors: list[str],
    data_dir: Path,
) -> None:
    if not opts.clean_covers:
        return
    operation = "Verwaiste Cover entfernen"
    try:
        count, freed = remove_orphan_covers(lib, errors)
        result.orphan_covers_removed += count
        result.orphan_cover_bytes += freed
    except Exception as exc:
        record_error(errors, operation, data_dir, exc)


def _run_clean_caches(
    lib: Library,
    opts: MaintenanceOptions,
    result: MaintenanceResult,
    errors: list[str],
    data_dir: Path,
) -> None:
    if not opts.clean_reader_caches:
        return
    operation = "Veraltete Reader-Caches entfernen"
    try:
        count, freed = remove_stale_reader_caches(lib, errors)
        result.stale_caches_removed += count
        result.stale_cache_bytes += freed
    except Exception as exc:
        record_error(errors, operation, data_dir, exc)


def _run_empty_trash(
    lib: Library,
    opts: MaintenanceOptions,
    result: MaintenanceResult,
    errors: list[str],
    archive_dir: Path,
) -> None:
    if not opts.empty_trash:
        return
    operation = "Papierkorb leeren"
    try:
        count, freed = empty_trash(lib, errors)
        result.trash_files_removed += count
        result.trash_bytes_freed += freed
    except Exception as exc:
        record_error(errors, operation, archive_dir, exc)
