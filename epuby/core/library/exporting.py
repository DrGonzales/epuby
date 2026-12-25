"""Export-Helfer: EPUBs als Kopie in Zielordner schreiben."""

from __future__ import annotations

import logging
import shutil
from pathlib import Path
from typing import TYPE_CHECKING

from epuby.core.library.book import Book
from epuby.core.storage import unique_path

if TYPE_CHECKING:
    from epuby.core.library.service import Library

log = logging.getLogger(__name__)


def export_book(lib: Library, book: Book, target: Path) -> Path:
    """Kopiert die EPUB an den Zielort (Original bleibt unverändert)."""
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    target = unique_path(target)
    shutil.copy2(book.path, target)
    lib.repo.mark_exported([book.id])
    return target


def export_many(lib: Library, books: list[Book], target_dir: Path) -> dict:
    """Kopiert mehrere Bücher in einen Zielordner (Originale bleiben im Archiv).

    Je Buch „Titel - Autor.epub“ mit Kollisionsnummerierung; Fehler pro Buch
    werden abgefangen. Export-Zeitstempel nur für erfolgreiche Exporte.
    """
    result = copy_books(books, target_dir)
    if result["ok_ids"]:
        lib.repo.mark_exported(result["ok_ids"])
    return result


def copy_books(books: list[Book], target_dir: Path) -> dict:
    """Kopiert ohne DB-Zugriff (thread-tauglich für den UI-Worker).

    Liefert zusätzlich ``ok_ids``; der Aufrufer setzt den Export-Zeitstempel
    anschließend im UI-Thread (SQLite-Verbindung ist thread-gebunden).
    """
    target_dir = Path(target_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    exported: list[Path] = []
    failed: list[tuple[str, str]] = []
    ok_ids: list[int] = []
    for book in books:
        try:
            target = unique_path(target_dir / book.suggested_filename())
            shutil.copy2(book.path, target)
            exported.append(target)
            ok_ids.append(book.id)
        except Exception as exc:
            log.error("Export fehlgeschlagen: %s: %s", book.path.name, exc)
            failed.append((book.title, str(exc)))
    return {"exported": exported, "failed": failed, "ok_ids": ok_ids}
