"""Sichere Bereinigungsaktionen: Cover, Reader-Caches und Papierkorb."""

from __future__ import annotations

import shutil
from pathlib import Path

from epuby.core.epub import extract_cover, image_extension, read_metadata
from epuby.core.library import Library, sha256_of
from epuby.core.maintenance.fs import (
    archive_epub_files,
    current_reader_keys,
    dir_size,
    ensure_trash_dir,
    iter_child_dirs,
    iter_regular_files,
    record_error,
    safe_archive_file,
)
from epuby.core.storage import cover_rel_path, safe_cover_path, unique_path


def remove_orphan_covers(lib: Library, errors: list[str]) -> tuple[int, int]:
    """Entfernt Cover-Dateien, auf die kein aktueller DB-Eintrag verweist."""
    referenced = {
        str(row.get("cover_path") or "") for row in lib.repo.all_books() if row.get("cover_path")
    }
    count = 0
    freed = 0
    for path, size in list(iter_regular_files(lib.data_dir / "covers")):
        try:
            rel = path.relative_to(lib.data_dir).as_posix()
        except ValueError:
            continue
        if rel in referenced:
            continue
        target = safe_cover_path(lib.data_dir, rel)
        if target is None or not target.is_file():
            continue
        try:
            target.unlink()
        except Exception as exc:
            record_error(errors, "Cover entfernen", rel, exc)
            continue
        count += 1
        freed += size
    return count, freed


def remove_stale_reader_caches(lib: Library, errors: list[str]) -> tuple[int, int]:
    """Entfernt Reader-Cache-Ordner ohne passende Archiv-EPUB."""
    reader_root = lib.data_dir / "reader"
    current_keys = current_reader_keys(lib.archive_dir)
    count = 0
    freed = 0
    for path in list(iter_child_dirs(reader_root)):
        if path.name in current_keys:
            continue
        try:
            if path.is_symlink() or not path.is_dir():
                continue
            if path.parent.resolve() != reader_root.resolve():
                continue
            size = dir_size(path)
            shutil.rmtree(path)
        except Exception as exc:
            record_error(errors, "Reader-Cache entfernen", path.name, exc)
            continue
        count += 1
        freed += size
    return count, freed


def repair_missing_covers(lib: Library, errors: list[str]) -> int:
    """Erzeugt fehlende Cover betroffener Bücher neu aus der Archiv-EPUB."""
    repaired = 0
    rows = sorted(
        lib.repo.all_books(),
        key=lambda row: (str(row.get("title") or ""), int(row.get("id") or 0)),
    )
    for row in rows:
        if _repair_cover_row(lib, row, errors):
            repaired += 1
    return repaired


def _repair_cover_row(lib: Library, row: dict, errors: list[str]) -> bool:
    old_cover = str(row.get("cover_path") or "")
    if not old_cover:
        return False
    existing = safe_cover_path(lib.data_dir, old_cover)
    try:
        if existing is not None and existing.is_file():
            return False
    except OSError:
        pass
    title = str(row.get("title") or f"Buch {row.get('id')}")
    file_path = str(row.get("file_path") or "")
    try:
        _write_repaired_cover(lib, row, old_cover, file_path)
    except Exception as exc:
        record_error(errors, f"Cover für „{title}“ erzeugen", file_path, exc)
        return False
    return True


def _write_repaired_cover(lib: Library, row: dict, old_cover: str, file_path: str) -> None:
    epub = safe_archive_file(lib.archive_dir, file_path)
    if epub is None:
        raise FileNotFoundError("Archivdatei fehlt oder ist kein reguläres EPUB")
    cover = extract_cover(epub)
    if not cover:
        raise ValueError("kein Cover im EPUB gefunden")
    file_hash = str(row.get("file_hash") or "") or sha256_of(epub)
    new_rel = cover_rel_path(file_hash, image_extension(cover))
    target = safe_cover_path(lib.data_dir, new_rel)
    if target is None:
        raise ValueError(f"unsicherer Cover-Pfad: {new_rel}")
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(cover)
    elif not target.is_file():
        raise OSError(f"Cover-Ziel ist keine Datei: {new_rel}")
    if new_rel != old_cover:
        lib.repo.update_book(int(row["id"]), cover_path=new_rel)


def empty_trash(lib: Library, errors: list[str]) -> tuple[int, int]:
    """Löscht Dateien unter ``.trash/``; der Ordner selbst bleibt bestehen."""
    trash_root = lib.archive_dir / ".trash"
    if trash_root.is_symlink() or not trash_root.is_dir():
        return 0, 0
    count = 0
    freed = 0
    files = list(iter_regular_files(trash_root))
    files.sort(key=lambda item: item[0].as_posix())
    for path, size in files:
        try:
            if path.is_symlink():
                continue
            root_resolved = trash_root.resolve()
            parent_resolved = path.parent.resolve()
            if parent_resolved != root_resolved and root_resolved not in parent_resolved.parents:
                continue
            path.unlink()
        except Exception as exc:
            record_error(errors, "Papierkorb-Datei löschen", path.name, exc)
            continue
        count += 1
        freed += size
    return count, freed


def trash_invalid_epubs(lib: Library, errors: list[str]) -> tuple[int, int]:
    """Verschiebt nicht indexierbare Archiv-EPUBs kollisionssicher in ``.trash/``."""
    invalid: list[tuple[Path, int]] = []
    for path, size in archive_epub_files(lib.archive_dir):
        try:
            read_metadata(path)
        except Exception:
            invalid.append((path, size))
    if not invalid:
        return 0, 0
    try:
        trash = ensure_trash_dir(lib.archive_dir)
    except Exception as exc:
        record_error(errors, "Papierkorb vorbereiten", lib.archive_dir / ".trash", exc)
        return 0, 0

    moved = 0
    moved_bytes = 0
    for path, size in invalid:
        try:
            if _trash_invalid_epub(lib, path, trash):
                moved += 1
                moved_bytes += size
        except Exception as exc:
            record_error(errors, "Defektes EPUB verschieben", path.name, exc)
    return moved, moved_bytes


def _trash_invalid_epub(lib: Library, path: Path, trash: Path) -> bool:
    if path.is_symlink() or not path.is_file():
        return False
    rows = lib.repo.all_books()
    row = next((item for item in rows if str(item.get("file_path") or "") == path.name), None)
    if row is not None:
        book = lib.get(int(row["id"]))
        if book is None:
            return False
        lib.delete(book)
        return True
    target = unique_path(trash / path.name)
    shutil.move(str(path), str(target))
    return True
