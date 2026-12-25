"""Bibliotheks-Service: Archiv scannen/synchronisieren, Cover-Cache, Export.

Datenablage: laut Konfiguration (epuby/core/config.py), Default ~/epuby/db
bzw. ~/epuby/archive; portabel über epuby.toml im Projektordner.
Das Archiv bleibt die Quelle der Wahrheit für Dateien; die DB hält Metadaten,
manuelle Änderungen (Titel, Autoren, Serie, Tags) und den Cover-Cache.
"""

from __future__ import annotations

import logging
import shutil
from collections.abc import Callable
from pathlib import Path

from epuby.core.authors import append_authors, dedupe_authors, updated_author_sort
from epuby.core.config import Config, load_config
from epuby.core.library.book import Book
from epuby.core.library.cache import (
    cache_cover,
    cover_file_exists,
    remove_cover_if_unreferenced,
    remove_reader_cache_for,
)
from epuby.core.library.exporting import copy_books as _copy_books
from epuby.core.library.exporting import export_book, export_many
from epuby.core.library.importing import import_books as _import_books
from epuby.core.library.sync import sync_library
from epuby.core.storage import safe_cover_path, unique_path
from epuby.db.repository import Repository

log = logging.getLogger(__name__)


class Library:
    """Fassade für Archiv, DB und abgeleitete Dateien."""

    def __init__(
        self,
        archive_dir: Path | None = None,
        data_dir: Path | None = None,
        config: Config | None = None,
    ):
        if archive_dir is None or data_dir is None:
            cfg = config if config is not None else load_config()
            archive_dir = archive_dir if archive_dir is not None else cfg.archive_dir
            data_dir = data_dir if data_dir is not None else cfg.db_dir
        self.archive_dir = Path(archive_dir)
        self.archive_dir.mkdir(parents=True, exist_ok=True)
        self.data_dir = Path(data_dir)
        self.covers_dir = self.data_dir / "covers"
        self.covers_dir.mkdir(parents=True, exist_ok=True)
        self.repo = Repository(self.data_dir / "library.db")
        self.repo.set_setting("archive_dir", str(self.archive_dir))

    def close(self) -> None:
        self.repo.close()

    # ------------------------------------------------------------- Sync

    def sync(self) -> dict[str, int]:
        return sync_library(self)

    # ------------------------------------------------------- Cover/Caches

    def _cache_cover(self, epub_path: Path, file_hash: str) -> str:
        return cache_cover(self.data_dir, epub_path, file_hash)

    def _safe_cover_file(self, cover_rel: str) -> Path | None:
        """Liefert den sicheren Cover-Pfad innerhalb von ``covers/`` oder None."""
        return safe_cover_path(self.data_dir, cover_rel)

    def _cover_file_exists(self, cover_rel: str) -> bool:
        return cover_file_exists(self.data_dir, cover_rel)

    def _remove_cover_if_unreferenced(self, cover_rel: str) -> None:
        remove_cover_if_unreferenced(self.repo, self.data_dir, cover_rel)

    def _remove_reader_cache_for(
        self, rel_path: str, file_size: object, file_mtime: object
    ) -> None:
        remove_reader_cache_for(self.data_dir, rel_path, file_size, file_mtime)

    def _cleanup_derived(self, row: dict) -> None:
        """Räumt Reader-Cache und unreferenziertes Cover einer alten DB-Zeile auf."""
        try:
            self._remove_reader_cache_for(
                row.get("file_path") or "", row.get("file_size"), row.get("file_mtime")
            )
        except Exception:
            log.exception("Reader-Cache konnte nicht entfernt werden: %s", row.get("file_path"))
        try:
            self._remove_cover_if_unreferenced(row.get("cover_path") or "")
        except Exception:
            log.exception("Cover konnte nicht entfernt werden: %s", row.get("cover_path"))

    # ----------------------------------------------------------- Import

    def import_books(
        self,
        source_dir: Path,
        known_hashes: set[str] | None = None,
        on_progress: Callable[[int, int, dict], None] | None = None,
    ) -> dict:
        return _import_books(self, Path(source_dir), known_hashes, on_progress)

    # ------------------------------------------------------------ Lesen

    def _to_book(self, data: dict) -> Book:
        return Book(
            id=data["id"],
            path=self.archive_dir / data["file_path"],
            title=data["title"],
            authors=data["authors"],
            author_sort=data["author_sort"],
            series=data["series"],
            tags=data["tags"],
            language=data["language"],
            publisher=data["publisher"],
            pubdate=data["pubdate"],
            identifiers=data["identifiers"],
            description=data["description"],
            rating=data["rating"],
            file_hash=data["file_hash"] or "",
            file_size=data["file_size"] or 0,
            cover_src=data.get("cover_path") or "",
            last_exported=data.get("last_exported_at") or "",
        )

    def books(
        self,
        query: str = "",
        author: str = "",
        language: str = "",
        sort: str = "title",
        collection_id: int | None = None,
    ) -> list[Book]:
        return [
            self._to_book(row)
            for row in self.repo.list_books(query, author, language, sort, collection_id)
        ]

    def get(self, book_id: int) -> Book | None:
        data = self.repo.get_book(book_id)
        return self._to_book(data) if data else None

    # --------------------------------------------------------- Schreiben

    def save_edits(
        self, book_id: int, title: str, authors: list[str], series: str, tags: list[str]
    ) -> None:
        self.repo.update_book(
            book_id,
            title=title,
            authors=authors,
            author_sort=authors[0] if authors else "",
            series=series,
            tags=tags,
        )

    def rename_author(self, old: str, new: str) -> int:
        """Benennt einen exakten Autor:innennamen in allen Büchern der DB um."""
        count = self.repo.rename_author(old, new)
        if count:
            log.info("Autor:in umbenannt: %s -> %s (%d Bücher)", old, new, count)
        return count

    def save_edits_many(
        self,
        ids: list[int],
        series: str | None = None,
        tags: list[str] | None = None,
        authors: list[str] | None = None,
        replace_authors: bool = False,
    ) -> int:
        """Setzt Serie/Tags und Autor:innen für mehrere Bücher.

        Nur ausgefüllte Felder wirken; leere/None-Felder lassen bestehende Werte
        unverändert. Tags werden ersetzt, Autor:innen standardmäßig ohne Dubletten
        hinzugefügt oder mit ``replace_authors`` ersetzt. Liefert die Anzahl
        tatsächlich geänderter Bücher.
        """
        series_value = series.strip() if series is not None and series.strip() else None
        tags_value = _clean_tags(tags)
        authors_value = _clean_authors(authors)
        if series_value is None and tags_value is None and authors_value is None:
            return 0
        return _update_many(self, ids, series_value, tags_value, authors_value, replace_authors)

    # ----------------------------------------------------------- Export

    def export(self, book: Book, target: Path) -> Path:
        """Kopiert die EPUB an den Zielort (Original bleibt unverändert)."""
        return export_book(self, book, target)

    def export_many(self, books: list[Book], target_dir: Path) -> dict:
        """Kopiert mehrere Bücher; setzt Export-Zeitstempel nur bei Erfolg."""
        return export_many(self, books, target_dir)

    def copy_books(self, books: list[Book], target_dir: Path) -> dict:
        """Kopiert ohne DB-Zugriff (thread-tauglich für den UI-Worker)."""
        return _copy_books(books, target_dir)

    # ---------------------------------------------------------- Löschen

    def delete(self, book: Book) -> Path:
        """Entfernt das Buch aus der DB; die EPUB wandert in den Papierkorb.

        Papierkorb = ``.trash/`` im Archiv (vom Sync ignoriert); die Datei
        bleibt dort wiederherstellbar. Liefert den Papierkorb-Pfad zurück.
        Reader-Cache und nicht mehr referenziertes Cover werden mit entfernt.
        """
        row = self.repo.get_book(book.id)
        trash = self.archive_dir / ".trash"
        if trash.is_symlink():
            raise OSError("Papierkorb ist ein Symlink")
        if trash.exists() and not trash.is_dir():
            raise OSError("Papierkorb ist kein Ordner")
        trash.mkdir(parents=True, exist_ok=True)
        target = unique_path(trash / book.path.name)
        if book.path.exists():
            shutil.move(str(book.path), str(target))
        self.repo.delete_book(book.id)
        if row is not None:
            self._cleanup_derived(row)
        log.info("Gelöscht: %s -> %s", book.path.name, target)
        return target

    def delete_many(self, books: list[Book]) -> list[Path]:
        """Löscht mehrere Bücher (Papierkorb + DB); liefert die Papierkorb-Pfade."""
        return [self.delete(book) for book in books]


def _clean_tags(tags: list[str] | None) -> list[str] | None:
    if not tags:
        return None
    cleaned = [tag.strip() for tag in tags if tag.strip()]
    return cleaned or None


def _clean_authors(authors: list[str] | None) -> list[str] | None:
    if authors is None:
        return None
    cleaned = dedupe_authors(authors)
    return cleaned or None


def _update_many(
    lib: Library,
    ids: list[int],
    series: str | None,
    tags: list[str] | None,
    authors: list[str] | None,
    replace_authors: bool,
) -> int:
    changed = 0
    for book_id in ids:
        current = lib.repo.get_book(book_id)
        if not current:
            continue
        fields: dict = {}
        if series is not None and current["series"] != series:
            fields["series"] = series
        if tags is not None and current["tags"] != tags:
            fields["tags"] = tags
        if authors is not None:
            old_authors = current["authors"] or []
            new_authors = list(authors) if replace_authors else append_authors(old_authors, authors)
            if new_authors != old_authors:
                fields["authors"] = new_authors
                fields["author_sort"] = updated_author_sort(
                    old_authors, current["author_sort"] or "", new_authors
                )
        if fields:
            lib.repo.update_book(book_id, **fields)
            changed += 1
    return changed
