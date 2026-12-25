"""Dateisystem-Helfer der Wartung: sicher scannen, keine Symlinks folgen."""

from __future__ import annotations

import logging
import os
from collections.abc import Iterator
from pathlib import Path

from epuby.core.storage import reader_cache_key

log = logging.getLogger(__name__)


def walk_regular_files(root: Path) -> Iterator[tuple[Path, int]]:
    """Reguläre Dateien unterhalb ``root``; Symlinks werden übersprungen."""
    try:
        with os.scandir(root) as it:
            entries = sorted(it, key=lambda entry: entry.name)
    except OSError:
        return
    for entry in entries:
        try:
            if entry.is_symlink():
                continue
            path = Path(entry.path)
            if entry.is_dir(follow_symlinks=False):
                yield from walk_regular_files(path)
            elif entry.is_file(follow_symlinks=False):
                yield path, entry.stat(follow_symlinks=False).st_size
        except OSError:
            continue


def iter_regular_files(root: Path) -> Iterator[tuple[Path, int]]:
    """Reguläre Dateien unterhalb ``root``, ohne Symlinks zu folgen."""
    try:
        if root.is_symlink() or not root.is_dir():
            return
    except OSError:
        return
    yield from walk_regular_files(root)


def iter_child_dirs(root: Path) -> Iterator[Path]:
    """Direkte Unterordner von ``root`` (ohne Symlinks)."""
    try:
        if root.is_symlink() or not root.is_dir():
            return
        with os.scandir(root) as it:
            entries = sorted(it, key=lambda entry: entry.name)
    except OSError:
        return
    for entry in entries:
        try:
            if entry.is_symlink() or not entry.is_dir(follow_symlinks=False):
                continue
        except OSError:
            continue
        yield Path(entry.path)


def dir_size(path: Path) -> int:
    return sum(size for _, size in walk_regular_files(path))


def archive_epub_files(archive_dir: Path) -> Iterator[tuple[Path, int]]:
    """Top-Level-EPUBs im Archiv (keine Unterordner, kein Papierkorb, keine Symlinks)."""
    try:
        with os.scandir(archive_dir) as it:
            entries = sorted(it, key=lambda entry: entry.name)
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


def safe_archive_file(archive_dir: Path, rel_path: str) -> Path | None:
    """Sicherer Top-Level-EPUB-Pfad im Archiv oder None."""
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


def current_reader_keys(archive_dir: Path) -> set[str]:
    """Reader-Cache-Schlüssel aller aktuell vorhandenen Archiv-EPUBs."""
    keys: set[str] = set()
    for path, _ in archive_epub_files(archive_dir):
        try:
            keys.add(reader_cache_key(path))
        except OSError:
            continue
    return keys


def format_error(exc: BaseException) -> str:
    return str(exc) or type(exc).__name__


def record_error(errors: list[str], action: str, target: object, exc: BaseException) -> None:
    """Sammelt einen Fehler für den Bericht und schreibt ihn ins Log."""
    message = f"{action} fehlgeschlagen: {target} ({format_error(exc)})"
    errors.append(message)
    log.error(message)


def ensure_trash_dir(archive_dir: Path) -> Path:
    """Gibt den Papierkorb zurück; verweigert Symlink- oder Datei-Papierkörbe."""
    trash = archive_dir / ".trash"
    if trash.is_symlink():
        raise OSError("Papierkorb ist ein Symlink")
    if trash.exists() and not trash.is_dir():
        raise OSError("Papierkorb ist kein Ordner")
    trash.mkdir(parents=True, exist_ok=True)
    return trash
