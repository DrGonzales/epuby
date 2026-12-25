"""EPUB-Import ins Archiv samt CSV-Protokoll."""

from __future__ import annotations

import csv
import io
import logging
import shutil
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

from epuby.core.epub import read_metadata
from epuby.core.naming import build_filename
from epuby.core.storage import sha256_of, unique_path

if TYPE_CHECKING:
    from epuby.core.library.service import Library

log = logging.getLogger(__name__)


def import_csv(result: dict) -> str:
    """Import-Protokoll als CSV-Text (Semikolon; UTF-8-BOM setzt der Aufrufer).

    Spalten: Quelle, Status, Ziel, Grund. ``result`` stammt aus
    ``Library.import_books`` und enthält die ``entries``-Liste.
    """
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";", lineterminator="\r\n")
    writer.writerow(["Quelle", "Status", "Ziel", "Grund"])
    for entry in result.get("entries", []):
        writer.writerow(
            [
                entry.get("source", ""),
                entry.get("status", ""),
                entry.get("target", ""),
                entry.get("reason", ""),
            ]
        )
    return buffer.getvalue()


def import_books(
    lib: Library,
    source_dir: Path,
    known_hashes: set[str] | None = None,
    on_progress: Callable[[int, int, dict], None] | None = None,
) -> dict:
    """Kopiert EPUBs aus ``source_dir`` ins Archiv (ohne DB-Zugriff).

    Nach dem Kopieren indiziert ``sync()`` die neuen Bücher. Inhaltlich
    identische Dateien (SHA-256) werden übersprungen – sowohl gegen den
    Bestand (``known_hashes``) als auch innerhalb des Laufs. Die Quelle
    bleibt unverändert; vorhandene Zieldateien werden nie überschrieben.
    """
    source_dir = Path(source_dir)
    known = set(known_hashes or ())
    batch: set[str] = set()
    archive = lib.archive_dir.resolve()
    result: dict = {"imported": [], "duplicates": [], "failed": [], "entries": []}
    files = [
        path
        for path in sorted(source_dir.iterdir())
        if path.is_file() and path.suffix.lower() == ".epub"
    ]
    total = len(files)

    for done, path in enumerate(files, start=1):
        entry = {"source": str(path), "status": "", "target": "", "reason": ""}
        try:
            _copy_one(lib, path, archive, known, batch, entry, result)
        except Exception as exc:
            log.error("Import fehlgeschlagen: %s: %s", path.name, exc)
            entry.update(status="fehlgeschlagen", reason=str(exc))
            result["failed"].append((path.name, str(exc)))
        result["entries"].append(entry)
        _notify_progress(on_progress, done, total, entry)
    return result


def _copy_one(
    lib: Library,
    path: Path,
    archive: Path,
    known: set[str],
    batch: set[str],
    entry: dict,
    result: dict,
) -> None:
    """Kopiert ein einzelnes EPUB oder vermerkt es als Dublette."""
    # Quelle liegt bereits im Archiv: nichts kopieren (sonst auf sich selbst).
    if path.resolve().parent == archive:
        entry.update(status="dublette", reason="liegt bereits im Archiv")
        result["duplicates"].append(path.name)
        return
    file_hash = sha256_of(path)
    if file_hash in known:
        entry.update(status="dublette", reason="Inhalt bereits in der Bibliothek (SHA-256)")
        result["duplicates"].append(path.name)
        return
    if file_hash in batch:
        entry.update(status="dublette", reason="inhaltsgleiche Dublette im Import")
        result["duplicates"].append(path.name)
        return
    meta = read_metadata(path)
    title = meta["title"] or path.stem
    filename = build_filename({"title": title, "authors": meta["authors"]})
    target = unique_path(lib.archive_dir / filename)
    shutil.copy2(path, target)
    batch.add(file_hash)
    entry.update(status="importiert", target=str(target))
    result["imported"].append(target)


def _notify_progress(
    on_progress: Callable[[int, int, dict], None] | None,
    done: int,
    total: int,
    entry: dict,
) -> None:
    if on_progress is None:
        return
    try:
        on_progress(done, total, entry)
    except Exception:
        log.exception("Import-Fortschritt-Callback fehlgeschlagen")
