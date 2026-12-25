"""Cover- und Reader-Cache-Verwaltung für die Bibliothek.

Alle Helfer arbeiten ausschließlich innerhalb des konfigurierten Datenordners
und lehnen Symlinks ab. Fehler beim Aufräumen abgeleiteter Dateien werden von
den Aufrufern protokolliert, dürfen aber die eigentliche Operation nicht
verhindern.
"""

from __future__ import annotations

import logging
import shutil
from pathlib import Path

from epuby.core.epub import extract_cover, image_extension
from epuby.core.storage import cover_rel_path, reader_cache_key, safe_cover_path

log = logging.getLogger(__name__)


def cover_file_exists(data_dir: Path, cover_rel: str) -> bool:
    """True, wenn der sichere Cover-Pfad existiert und eine Datei ist."""
    target = safe_cover_path(data_dir, cover_rel)
    return bool(target and target.is_file())


def cache_cover(data_dir: Path, epub_path: Path, file_hash: str) -> str:
    """Extrahiert das Cover und legt es unter dem hashbasierten Cache-Pfad ab."""
    cover = extract_cover(epub_path)
    if not cover:
        return ""
    rel = cover_rel_path(file_hash, image_extension(cover))
    target = Path(data_dir) / rel
    if not target.exists() and not target.is_symlink():
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(cover)
    return rel


def remove_cover_if_unreferenced(repo: object, data_dir: Path, cover_rel: str) -> None:
    """Entfernt ein Cover nur, wenn kein DB-Eintrag mehr darauf verweist."""
    if not cover_rel or repo.cover_referenced(cover_rel):
        return
    target = safe_cover_path(data_dir, cover_rel)
    if target is not None and target.is_file():
        target.unlink()


def remove_reader_cache_for(
    data_dir: Path,
    rel_path: str,
    file_size: object,
    file_mtime: object,
) -> None:
    """Entfernt den Reader-Cache zu einer alten Datei (Schlüssel aus DB-Werten)."""
    if not rel_path or file_size is None or file_mtime is None:
        return
    key = reader_cache_key(Path(rel_path), size=int(file_size), mtime=float(file_mtime))
    reader_root = Path(data_dir) / "reader"
    if reader_root.is_symlink():
        return
    root = reader_root.resolve()
    target = root / key
    if not target.exists() and not target.is_symlink():
        return
    if target.is_symlink() or not target.is_dir():
        return
    if target.resolve().parent != root:
        return
    shutil.rmtree(target)
