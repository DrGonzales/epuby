"""Archiv-Sync: DB mit dem EPUB-Bestand abgleichen."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from epuby.core.epub import read_metadata
from epuby.core.storage import sha256_of

if TYPE_CHECKING:
    from epuby.core.library.service import Library

log = logging.getLogger(__name__)


def sync_library(lib: Library) -> dict[str, int]:
    """Gleicht das Archiv mit der DB ab: neu/geändert/entfernt.

    Schnellprüfung über Größe + mtime; SHA-256 nur bei Verdacht auf Änderung.
    Manuelle Felder (series, tags, rating, sort_title) bleiben erhalten.
    """
    stats: dict[str, int] = {
        "added": 0,
        "updated": 0,
        "removed": 0,
        "unchanged": 0,
        "failed": 0,
        "covers_repaired": 0,
    }
    existing = {book["file_path"]: book for book in lib.repo.all_books()}
    seen: set[str] = set()

    for path in sorted(lib.archive_dir.iterdir()):
        if not path.is_file() or path.suffix.lower() != ".epub":
            continue
        rel = path.name
        seen.add(rel)
        stat = path.stat()
        old = existing.get(rel)
        if old and old["file_size"] == stat.st_size and old["file_mtime"] == stat.st_mtime:
            _repair_same_file(lib, path, old, stats)
            stats["unchanged"] += 1
            continue
        _sync_changed_file(lib, path, old, stat, stats)

    for rel, old in existing.items():
        if rel not in seen:
            lib.repo.delete_book(old["id"])
            lib._cleanup_derived(old)
            stats["removed"] += 1
    return stats


def _repair_same_file(lib: Library, path, old: dict, stats: dict[str, int]) -> None:
    """Repariert ein fehlendes Cover, ohne die EPUB erneut zu importieren."""
    old_cover = old.get("cover_path")
    if not old_cover or lib._cover_file_exists(old_cover):
        return
    try:
        cover_rel = lib._cache_cover(path, old.get("file_hash") or sha256_of(path))
        if cover_rel and cover_rel != old_cover:
            lib.repo.update_book(old["id"], cover_path=cover_rel)
        if cover_rel:
            stats["covers_repaired"] += 1
        else:
            log.warning("Fehlendes Cover nicht erzeugbar: %s", path.name)
    except Exception:
        log.exception("Cover-Reparatur fehlgeschlagen: %s", path.name)


def _sync_changed_file(lib: Library, path, old: dict | None, stat, stats: dict[str, int]) -> None:
    try:
        file_hash = sha256_of(path)
        if old and old["file_hash"] == file_hash:
            lib.repo.update_book(old["id"], file_size=stat.st_size, file_mtime=stat.st_mtime)
            stats["unchanged"] += 1
            return
        meta = read_metadata(path)
        cover_rel = lib._cache_cover(path, file_hash)
        data = _metadata_row(meta, path, file_hash, stat, cover_rel)
        lib.repo.upsert_book(data)
        if old:
            lib._cleanup_derived(old)
        stats["updated" if old else "added"] += 1
    except Exception as exc:
        log.error("Fehler beim Import von %s: %s", path.name, exc)
        stats["failed"] += 1


def _metadata_row(meta: dict, path, file_hash: str, stat, cover_rel: str) -> dict:
    authors = meta["authors"]
    return {
        "title": meta["title"] or path.stem,
        "authors": authors,
        "author_sort": meta["author_sort"] or (authors[0] if authors else ""),
        "language": (meta["language"] or [""])[0],
        "publisher": meta["publisher"],
        "pubdate": (meta["date"] or [""])[0],
        "identifiers": meta["identifiers"],
        "description": "\n".join(meta["description"]),
        "file_path": path.name,
        "file_hash": file_hash,
        "file_size": stat.st_size,
        "file_mtime": stat.st_mtime,
        "cover_path": cover_rel,
    }
