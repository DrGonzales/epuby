"""Framework-freie Wartung: Bestandsaufnahme und sichere Bereinigung.

Die Vorschau (``scan_maintenance``) liest ausschließlich Dateisystem und eine
übergebene DB-Momentaufnahme; sie verändert nichts. Aktionen und
``run_maintenance`` öffnen eine eigene ``Library``-Verbindung im aufrufenden
Worker-Thread und räumen nur innerhalb der konfigurierten Ordner auf. Symlinks
werden weder verfolgt noch gelesen oder gelöscht.
"""

from __future__ import annotations

import logging
import os
import shutil
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

from epuby.core.epub import extract_cover, image_extension, read_metadata
from epuby.core.library import Library, sha256_of
from epuby.core.storage import cover_rel_path, reader_cache_key, unique_path

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class MaintenanceFile:
    """Eine Datei oder ein Cache-Ordner mit Größe für die Vorschau."""

    rel: str
    path: Path
    size: int


@dataclass(frozen=True)
class MissingCover:
    book_id: int
    title: str
    file_path: str
    cover_path: str


@dataclass(frozen=True)
class MissingArchive:
    book_id: int
    title: str
    file_path: str


@dataclass(frozen=True)
class InvalidEpub:
    rel: str
    path: Path
    size: int
    reason: str


@dataclass
class MaintenanceScan:
    orphan_covers: list[MaintenanceFile] = field(default_factory=list)
    stale_reader_caches: list[MaintenanceFile] = field(default_factory=list)
    missing_covers: list[MissingCover] = field(default_factory=list)
    trash_files: list[MaintenanceFile] = field(default_factory=list)
    missing_archive: list[MissingArchive] = field(default_factory=list)
    unindexed_epubs: list[MaintenanceFile] = field(default_factory=list)
    invalid_epubs: list[InvalidEpub] = field(default_factory=list)

    @property
    def is_clean(self) -> bool:
        return not any(
            (
                self.orphan_covers,
                self.stale_reader_caches,
                self.missing_covers,
                self.trash_files,
                self.missing_archive,
                self.unindexed_epubs,
                self.invalid_epubs,
            )
        )


@dataclass
class MaintenanceOptions:
    """Auswahl der Aktionen; Standard räumt nur Cache-Reste und repariert Cover."""

    clean_covers: bool = True
    clean_reader_caches: bool = True
    repair_covers: bool = True
    sync: bool = True
    empty_trash: bool = False
    trash_invalid: bool = False


@dataclass
class MaintenanceResult:
    orphan_covers_removed: int = 0
    orphan_cover_bytes: int = 0
    stale_caches_removed: int = 0
    stale_cache_bytes: int = 0
    covers_repaired: int = 0
    invalid_epubs_moved: int = 0
    invalid_epub_bytes: int = 0
    trash_files_removed: int = 0
    trash_bytes_freed: int = 0
    sync: dict[str, int] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)
    library_changed: bool = False

    @property
    def freed_bytes(self) -> int:
        """Nur tatsächlich gelöschte Bytes (verschobene EPUBs zählen nicht)."""
        return self.orphan_cover_bytes + self.stale_cache_bytes + self.trash_bytes_freed


# ------------------------------------------------------------ Dateisystem-Helfer


def _walk_regular_files(root: Path) -> Iterator[tuple[Path, int]]:
    try:
        with os.scandir(root) as it:
            entries = sorted(it, key=lambda e: e.name)
    except OSError:
        return
    for entry in entries:
        try:
            if entry.is_symlink():
                continue
            path = Path(entry.path)
            if entry.is_dir(follow_symlinks=False):
                yield from _walk_regular_files(path)
            elif entry.is_file(follow_symlinks=False):
                yield path, entry.stat(follow_symlinks=False).st_size
        except OSError:
            continue


def _iter_regular_files(root: Path) -> Iterator[tuple[Path, int]]:
    """Reguläre Dateien unterhalb ``root``, ohne Symlinks zu folgen."""
    try:
        if root.is_symlink() or not root.is_dir():
            return
    except OSError:
        return
    yield from _walk_regular_files(root)


def _iter_child_dirs(root: Path) -> Iterator[Path]:
    try:
        if root.is_symlink() or not root.is_dir():
            return
        with os.scandir(root) as it:
            entries = sorted(it, key=lambda e: e.name)
    except OSError:
        return
    for entry in entries:
        try:
            if entry.is_symlink() or not entry.is_dir(follow_symlinks=False):
                continue
        except OSError:
            continue
        yield Path(entry.path)


def _dir_size(path: Path) -> int:
    return sum(size for _, size in _walk_regular_files(path))


def _archive_epub_files(archive_dir: Path) -> Iterator[tuple[Path, int]]:
    """Top-Level-EPUBs im Archiv (ohne Unterordner, Papierkorb und Symlinks)."""
    try:
        with os.scandir(archive_dir) as it:
            entries = sorted(it, key=lambda e: e.name)
    except OSError:
        return
    for entry in entries:
        if Path(entry.name).suffix.lower() != ".epub":
            continue
        try:
            if entry.is_symlink() or not entry.is_file(follow_symlinks=False):
                continue
            yield Path(entry.path), entry.stat(follow_symlinks=False).st_size
        except OSError:
            continue


def _safe_archive_file(archive_dir: Path, rel_path: str) -> Path | None:
    if not rel_path:
        return None
    rel = Path(rel_path)
    if rel.is_absolute() or len(rel.parts) != 1 or rel.name in (".", ".."):
        return None
    target = archive_dir / rel.name
    try:
        if target.is_symlink() or not target.is_file():
            return None
    except OSError:
        return None
    return target


def _safe_cover_target(data_dir: Path, cover_rel: str) -> Path | None:
    if not cover_rel:
        return None
    rel = Path(cover_rel)
    if rel.is_absolute() or ".." in rel.parts:
        return None
    covers_root = data_dir / "covers"
    target = data_dir / rel
    try:
        if covers_root.is_symlink() or target.is_symlink():
            return None
        root_resolved = covers_root.resolve()
        parent_resolved = target.parent.resolve()
        if parent_resolved != root_resolved and root_resolved not in parent_resolved.parents:
            return None
        if target.exists() and not target.is_file():
            return None
    except OSError:
        return None
    return target


def _current_reader_keys(archive_dir: Path) -> set[str]:
    keys: set[str] = set()
    for path, _ in _archive_epub_files(archive_dir):
        try:
            keys.add(reader_cache_key(path))
        except OSError:
            continue
    return keys


def _format_error(exc: BaseException) -> str:
    return str(exc) or type(exc).__name__


def _record_error(errors: list[str], action: str, target: object, exc: BaseException) -> None:
    message = f"{action} fehlgeschlagen: {target} ({_format_error(exc)})"
    errors.append(message)
    log.error(message)


def _ensure_trash_dir(archive_dir: Path) -> Path:
    trash = archive_dir / ".trash"
    if trash.is_symlink():
        raise OSError("Papierkorb ist ein Symlink")
    if trash.exists() and not trash.is_dir():
        raise OSError("Papierkorb ist kein Ordner")
    trash.mkdir(parents=True, exist_ok=True)
    return trash


# ----------------------------------------------------------------------- Scan


def scan_maintenance(archive_dir: Path, data_dir: Path, books: list[dict]) -> MaintenanceScan:
    """Reine Bestandsaufnahme ohne Schreibzugriff auf Dateien oder DB."""
    archive_dir = Path(archive_dir)
    data_dir = Path(data_dir)
    scan = MaintenanceScan()

    referenced = {str(row.get("cover_path") or "") for row in books if row.get("cover_path")}
    covers_root = data_dir / "covers"
    for path, size in _iter_regular_files(covers_root):
        try:
            rel = path.relative_to(data_dir).as_posix()
        except ValueError:
            continue
        if rel not in referenced:
            scan.orphan_covers.append(MaintenanceFile(rel, path, size))
    scan.orphan_covers.sort(key=lambda item: item.rel)

    current_keys = _current_reader_keys(archive_dir)
    for path in _iter_child_dirs(data_dir / "reader"):
        if path.name in current_keys:
            continue
        scan.stale_reader_caches.append(
            MaintenanceFile(f"reader/{path.name}", path, _dir_size(path))
        )
    scan.stale_reader_caches.sort(key=lambda item: item.rel)

    for row in sorted(books, key=lambda r: (str(r.get("title") or ""), int(r.get("id") or 0))):
        cover_rel = str(row.get("cover_path") or "")
        if not cover_rel:
            continue
        target = _safe_cover_target(data_dir, cover_rel)
        try:
            exists = bool(target and target.is_file())
        except OSError:
            exists = False
        if not exists:
            scan.missing_covers.append(
                MissingCover(
                    book_id=int(row.get("id") or 0),
                    title=str(row.get("title") or ""),
                    file_path=str(row.get("file_path") or ""),
                    cover_path=cover_rel,
                )
            )

    trash_root = archive_dir / ".trash"
    for path, size in _iter_regular_files(trash_root):
        try:
            rel = f".trash/{path.relative_to(trash_root).as_posix()}"
        except ValueError:
            rel = f".trash/{path.name}"
        scan.trash_files.append(MaintenanceFile(rel, path, size))
    scan.trash_files.sort(key=lambda item: item.rel)

    epub_files = list(_archive_epub_files(archive_dir))
    archive_names = {path.name for path, _ in epub_files}
    db_paths = {str(row.get("file_path") or "") for row in books if row.get("file_path")}

    for row in sorted(books, key=lambda r: (str(r.get("file_path") or ""), int(r.get("id") or 0))):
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
                InvalidEpub(
                    rel=path.name,
                    path=path,
                    size=size,
                    reason=_format_error(exc),
                )
            )

    scan.unindexed_epubs.sort(key=lambda item: item.rel)
    scan.invalid_epubs.sort(key=lambda item: item.rel)
    return scan


# -------------------------------------------------------------------- Aktionen


def remove_orphan_covers(lib: Library, errors: list[str]) -> tuple[int, int]:
    """Entfernt Cover-Dateien, auf die kein aktueller DB-Eintrag verweist."""
    referenced = {
        str(row.get("cover_path") or "") for row in lib.repo.all_books() if row.get("cover_path")
    }
    count = 0
    freed = 0
    files = list(_iter_regular_files(lib.data_dir / "covers"))
    for path, size in files:
        try:
            rel = path.relative_to(lib.data_dir).as_posix()
        except ValueError:
            continue
        if rel in referenced:
            continue
        target = _safe_cover_target(lib.data_dir, rel)
        if target is None or not target.is_file():
            continue
        try:
            target.unlink()
        except Exception as exc:
            _record_error(errors, "Cover entfernen", rel, exc)
            continue
        count += 1
        freed += size
    return count, freed


def remove_stale_reader_caches(lib: Library, errors: list[str]) -> tuple[int, int]:
    """Entfernt Reader-Cache-Ordner ohne passende Archiv-EPUB."""
    reader_root = lib.data_dir / "reader"
    current_keys = _current_reader_keys(lib.archive_dir)
    count = 0
    freed = 0
    for path in list(_iter_child_dirs(reader_root)):
        if path.name in current_keys:
            continue
        try:
            if path.is_symlink() or not path.is_dir():
                continue
            if path.parent.resolve() != reader_root.resolve():
                continue
            size = _dir_size(path)
            shutil.rmtree(path)
        except Exception as exc:
            _record_error(errors, "Reader-Cache entfernen", path.name, exc)
            continue
        count += 1
        freed += size
    return count, freed


def repair_missing_covers(lib: Library, errors: list[str]) -> int:
    """Erzeugt fehlende Cover betroffener Bücher neu aus der Archiv-EPUB."""
    repaired = 0
    rows = sorted(
        lib.repo.all_books(),
        key=lambda r: (str(r.get("title") or ""), int(r.get("id") or 0)),
    )
    for row in rows:
        old_cover = str(row.get("cover_path") or "")
        if not old_cover:
            continue
        existing = _safe_cover_target(lib.data_dir, old_cover)
        try:
            if existing is not None and existing.is_file():
                continue
        except OSError:
            pass
        title = str(row.get("title") or f"Buch {row.get('id')}")
        file_path = str(row.get("file_path") or "")
        try:
            epub = _safe_archive_file(lib.archive_dir, file_path)
            if epub is None:
                raise FileNotFoundError("Archivdatei fehlt oder ist kein reguläres EPUB")
            cover = extract_cover(epub)
            if not cover:
                raise ValueError("kein Cover im EPUB gefunden")
            file_hash = str(row.get("file_hash") or "") or sha256_of(epub)
            new_rel = cover_rel_path(file_hash, image_extension(cover))
            target = _safe_cover_target(lib.data_dir, new_rel)
            if target is None:
                raise ValueError(f"unsicherer Cover-Pfad: {new_rel}")
            if not target.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(cover)
            elif not target.is_file():
                raise OSError(f"Cover-Ziel ist keine Datei: {new_rel}")
            if new_rel != old_cover:
                lib.repo.update_book(int(row["id"]), cover_path=new_rel)
        except Exception as exc:
            _record_error(errors, f"Cover für „{title}“ erzeugen", file_path, exc)
            continue
        repaired += 1
    return repaired


def empty_trash(lib: Library, errors: list[str]) -> tuple[int, int]:
    """Löscht Dateien unter ``.trash/``; der Ordner selbst bleibt bestehen."""
    trash_root = lib.archive_dir / ".trash"
    if trash_root.is_symlink() or not trash_root.is_dir():
        return 0, 0
    count = 0
    freed = 0
    files = list(_iter_regular_files(trash_root))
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
            _record_error(errors, "Papierkorb-Datei löschen", path.name, exc)
            continue
        count += 1
        freed += size
    return count, freed


def trash_invalid_epubs(lib: Library, errors: list[str]) -> tuple[int, int]:
    """Verschiebt nicht indexierbare Archiv-EPUBs kollisionssicher in ``.trash/``."""
    invalid: list[tuple[Path, int]] = []
    for path, size in _archive_epub_files(lib.archive_dir):
        try:
            read_metadata(path)
        except Exception:
            invalid.append((path, size))
    if not invalid:
        return 0, 0
    try:
        trash = _ensure_trash_dir(lib.archive_dir)
    except Exception as exc:
        _record_error(errors, "Papierkorb vorbereiten", lib.archive_dir / ".trash", exc)
        return 0, 0

    moved = 0
    moved_bytes = 0
    for path, size in invalid:
        try:
            if path.is_symlink() or not path.is_file():
                continue
            rows = lib.repo.all_books()
            row = next(
                (r for r in rows if str(r.get("file_path") or "") == path.name),
                None,
            )
            if row is not None:
                book = lib.get(int(row["id"]))
                if book is None:
                    continue
                lib.delete(book)
            else:
                target = unique_path(trash / path.name)
                shutil.move(str(path), str(target))
        except Exception as exc:
            _record_error(errors, "Defektes EPUB verschieben", path.name, exc)
            continue
        moved += 1
        moved_bytes += size
    return moved, moved_bytes


# -------------------------------------------------------------- Orchestrierung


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
        if opts.trash_invalid:
            try:
                moved, moved_bytes = trash_invalid_epubs(lib, errors)
                result.invalid_epubs_moved += moved
                result.invalid_epub_bytes += moved_bytes
                if moved:
                    result.library_changed = True
            except Exception as exc:
                _record_error(errors, "Defekte EPUBs verschieben", archive_dir, exc)

        if opts.sync:
            try:
                sync_stats = lib.sync()
                result.sync = sync_stats
                repaired_in_sync = int(sync_stats.get("covers_repaired", 0))
                result.covers_repaired += repaired_in_sync
                if (
                    sync_stats.get("added", 0)
                    or sync_stats.get("updated", 0)
                    or sync_stats.get("removed", 0)
                    or repaired_in_sync
                ):
                    result.library_changed = True
            except Exception as exc:
                _record_error(errors, "Abgleich", archive_dir, exc)

        if opts.repair_covers:
            try:
                result.covers_repaired += repair_missing_covers(lib, errors)
                if result.covers_repaired:
                    result.library_changed = True
            except Exception as exc:
                _record_error(errors, "Fehlende Cover reparieren", data_dir, exc)

        if opts.clean_covers:
            try:
                count, freed = remove_orphan_covers(lib, errors)
                result.orphan_covers_removed += count
                result.orphan_cover_bytes += freed
            except Exception as exc:
                _record_error(errors, "Verwaiste Cover entfernen", data_dir, exc)

        if opts.clean_reader_caches:
            try:
                count, freed = remove_stale_reader_caches(lib, errors)
                result.stale_caches_removed += count
                result.stale_cache_bytes += freed
            except Exception as exc:
                _record_error(errors, "Veraltete Reader-Caches entfernen", data_dir, exc)

        if opts.empty_trash:
            try:
                count, freed = empty_trash(lib, errors)
                result.trash_files_removed += count
                result.trash_bytes_freed += freed
            except Exception as exc:
                _record_error(errors, "Papierkorb leeren", archive_dir, exc)
    finally:
        lib.close()
    return result
