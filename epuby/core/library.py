"""Bibliotheks-Service: Archiv scannen/synchronisieren, Cover-Cache, Export.

Datenablage: laut Konfiguration (epuby/core/config.py), Default ~/epuby/db
bzw. ~/epuby/archive; portabel über epuby.toml im Projektordner.
Das Archiv bleibt die Quelle der Wahrheit für Dateien; die DB hält Metadaten,
manuelle Änderungen (Titel, Autoren, Serie, Tags) und den Cover-Cache.
"""

import csv
import hashlib
import io
import logging
import re
import shutil
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from epuby.core.authors import append_authors, dedupe_authors, updated_author_sort
from epuby.core.config import Config, load_config
from epuby.core.epub import extract_cover, image_extension, read_metadata
from epuby.core.naming import build_filename
from epuby.core.storage import cover_rel_path, reader_cache_key, unique_path
from epuby.db.repository import Repository

log = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]

_unique_path = unique_path


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def import_csv(result: dict) -> str:
    """Import-Protokoll als CSV-Text (Semikolon; UTF-8-BOM setzt der Aufrufer).

    Spalten: Quelle, Status, Ziel, Grund. ``result`` stammt aus
    ``Library.import_books`` und enthält die ``entries``-Liste.
    """
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";", lineterminator="\r\n")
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
    return buf.getvalue()


@dataclass
class Book:
    id: int
    path: Path
    title: str
    authors: list[str] = field(default_factory=list)
    author_sort: str = ""
    series: str = ""
    tags: list[str] = field(default_factory=list)
    language: str = ""
    publisher: list[str] = field(default_factory=list)
    pubdate: str = ""
    identifiers: list[dict[str, str]] = field(default_factory=list)
    description: str = ""
    rating: int = 0
    file_hash: str = ""
    file_size: int = 0
    cover_src: str = ""  # Asset-Pfad relativ zum Daten-Ordner (covers/…)
    last_exported: str = ""  # letzter erfolgreicher Export (UTC, "" = nie)

    @property
    def has_cover(self) -> bool:
        return bool(self.cover_src)

    @property
    def authors_text(self) -> str:
        return ", ".join(self.authors) or "Unbekannt"

    @property
    def year(self) -> str:
        m = re.search(r"\d{4}", self.pubdate or "")
        return m.group(0) if m else ""

    @property
    def size_mb(self) -> float:
        return (self.file_size or 0) / 1_000_000

    def suggested_filename(self) -> str:
        return build_filename({"title": self.title, "authors": self.authors})


class Library:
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
        """Gleicht das Archiv mit der DB ab: neu/geändert/entfernt.

        Schnellprüfung über Größe + mtime; SHA-256 nur bei Verdacht auf Änderung.
        Manuelle Felder (series, tags, rating, sort_title) bleiben erhalten.
        """
        stats = {
            "added": 0,
            "updated": 0,
            "removed": 0,
            "unchanged": 0,
            "failed": 0,
            "covers_repaired": 0,
        }
        existing = {b["file_path"]: b for b in self.repo.all_books()}
        seen = set()

        for p in sorted(self.archive_dir.iterdir()):
            if not p.is_file() or p.suffix.lower() != ".epub":
                continue
            rel = p.name
            seen.add(rel)
            st = p.stat()
            old = existing.get(rel)
            if old and old["file_size"] == st.st_size and old["file_mtime"] == st.st_mtime:
                if old.get("cover_path") and not self._cover_file_exists(old["cover_path"]):
                    try:
                        cover_rel = self._cache_cover(p, old.get("file_hash") or sha256_of(p))
                        if cover_rel and cover_rel != old["cover_path"]:
                            self.repo.update_book(old["id"], cover_path=cover_rel)
                        if cover_rel:
                            stats["covers_repaired"] += 1
                        else:
                            log.warning("Fehlendes Cover nicht erzeugbar: %s", p.name)
                    except Exception:
                        log.exception("Cover-Reparatur fehlgeschlagen: %s", p.name)
                stats["unchanged"] += 1
                continue
            try:
                file_hash = sha256_of(p)
                if old and old["file_hash"] == file_hash:
                    self.repo.update_book(old["id"], file_size=st.st_size, file_mtime=st.st_mtime)
                    stats["unchanged"] += 1
                    continue
                meta = read_metadata(p)
                cover_rel = self._cache_cover(p, file_hash)
                data = {
                    "title": meta["title"] or p.stem,
                    "authors": meta["authors"],
                    "author_sort": meta["author_sort"]
                    or (meta["authors"][0] if meta["authors"] else ""),
                    "language": (meta["language"] or [""])[0],
                    "publisher": meta["publisher"],
                    "pubdate": (meta["date"] or [""])[0],
                    "identifiers": meta["identifiers"],
                    "description": "\n".join(meta["description"]),
                    "file_path": rel,
                    "file_hash": file_hash,
                    "file_size": st.st_size,
                    "file_mtime": st.st_mtime,
                    "cover_path": cover_rel,
                }
                self.repo.upsert_book(data)
                if old:
                    self._cleanup_derived(old)
                stats["updated" if old else "added"] += 1
            except Exception as exc:
                log.error("Fehler beim Import von %s: %s", p.name, exc)
                stats["failed"] += 1

        for rel, old in existing.items():
            if rel not in seen:
                self.repo.delete_book(old["id"])
                self._cleanup_derived(old)
                stats["removed"] += 1
        return stats

    def _cache_cover(self, epub_path: Path, file_hash: str) -> str:
        cover = extract_cover(epub_path)
        if not cover:
            return ""
        rel = cover_rel_path(file_hash, image_extension(cover))
        target = self.data_dir / rel
        if not target.exists() and not target.is_symlink():
            target.write_bytes(cover)
        return rel

    def _safe_cover_file(self, cover_rel: str) -> Path | None:
        """Liefert den sicheren Cover-Pfad innerhalb von ``covers/`` oder None."""
        if not cover_rel:
            return None
        rel = Path(cover_rel)
        if rel.is_absolute() or ".." in rel.parts:
            return None
        target = self.data_dir / rel
        try:
            if self.covers_dir.is_symlink():
                return None
            root = self.covers_dir.resolve()
            parent = target.parent.resolve()
            if parent != root and root not in parent.parents:
                return None
            if target.is_symlink():
                return None
            if target.exists() and not target.is_file():
                return None
        except OSError:
            return None
        return target

    def _cover_file_exists(self, cover_rel: str) -> bool:
        target = self._safe_cover_file(cover_rel)
        return bool(target and target.is_file())

    def _remove_cover_if_unreferenced(self, cover_rel: str) -> None:
        """Entfernt ein Cover nur, wenn kein DB-Eintrag mehr darauf verweist."""
        if not cover_rel or self.repo.cover_referenced(cover_rel):
            return
        target = self._safe_cover_file(cover_rel)
        if target is not None and target.is_file():
            target.unlink()

    def _remove_reader_cache_for(
        self, rel_path: str, file_size: object, file_mtime: object
    ) -> None:
        """Entfernt den Reader-Cache zu einer alten Datei (Schlüssel aus DB-Werten)."""
        if not rel_path or file_size is None or file_mtime is None:
            return
        key = reader_cache_key(Path(rel_path), size=int(file_size), mtime=float(file_mtime))
        reader_root = self.data_dir / "reader"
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

    def import_books(
        self,
        source_dir: Path,
        known_hashes: set[str] | None = None,
        on_progress: Callable[[int, int, dict], None] | None = None,
    ) -> dict:
        """Kopiert EPUBs aus ``source_dir`` ins Archiv (ohne DB-Zugriff).

        Nach dem Kopieren indiziert ``sync()`` die neuen Bücher. Inhaltlich
        identische Dateien (SHA-256) werden übersprungen – sowohl gegen den
        Bestand (``known_hashes``) als auch innerhalb des Laufs. Die Quelle
        bleibt unverändert; vorhandene Zieldateien werden nie überschrieben.

        Ergebnis: ``{"imported": [Pfade], "duplicates": [Namen],
        "failed": [(Name, Fehler)], "entries": [Protokollzeilen]}``.
        ``on_progress(done, total, entry)`` wird nach jeder Datei aufgerufen
        (läuft im Worker-Thread; UI-Updates müssen zurück auf den UI-Thread).
        """
        source_dir = Path(source_dir)
        known = set(known_hashes or ())
        batch: set[str] = set()
        archive = self.archive_dir.resolve()
        result: dict = {"imported": [], "duplicates": [], "failed": [], "entries": []}
        files = [
            p for p in sorted(source_dir.iterdir()) if p.is_file() and p.suffix.lower() == ".epub"
        ]
        total = len(files)

        for done, path in enumerate(files, start=1):
            entry = {"source": str(path), "status": "", "target": "", "reason": ""}
            try:
                # Quelle liegt bereits im Archiv: nichts kopieren (sonst auf sich selbst).
                if path.resolve().parent == archive:
                    entry.update(status="dublette", reason="liegt bereits im Archiv")
                    result["duplicates"].append(path.name)
                else:
                    file_hash = sha256_of(path)
                    if file_hash in known:
                        entry.update(
                            status="dublette",
                            reason="Inhalt bereits in der Bibliothek (SHA-256)",
                        )
                        result["duplicates"].append(path.name)
                    elif file_hash in batch:
                        entry.update(status="dublette", reason="inhaltsgleiche Dublette im Import")
                        result["duplicates"].append(path.name)
                    else:
                        meta = read_metadata(path)
                        title = meta["title"] or path.stem
                        filename = build_filename({"title": title, "authors": meta["authors"]})
                        target = unique_path(self.archive_dir / filename)
                        shutil.copy2(path, target)
                        batch.add(file_hash)
                        entry.update(status="importiert", target=str(target))
                        result["imported"].append(target)
            except Exception as exc:
                log.error("Import fehlgeschlagen: %s: %s", path.name, exc)
                entry.update(status="fehlgeschlagen", reason=str(exc))
                result["failed"].append((path.name, str(exc)))
            result["entries"].append(entry)
            if on_progress:
                try:
                    on_progress(done, total, entry)
                except Exception:
                    log.exception("Import-Fortschritt-Callback fehlgeschlagen")
        return result

    # ------------------------------------------------------------ Lesen

    def _to_book(self, d: dict) -> Book:
        return Book(
            id=d["id"],
            path=self.archive_dir / d["file_path"],
            title=d["title"],
            authors=d["authors"],
            author_sort=d["author_sort"],
            series=d["series"],
            tags=d["tags"],
            language=d["language"],
            publisher=d["publisher"],
            pubdate=d["pubdate"],
            identifiers=d["identifiers"],
            description=d["description"],
            rating=d["rating"],
            file_hash=d["file_hash"] or "",
            file_size=d["file_size"] or 0,
            cover_src=d.get("cover_path") or "",
            last_exported=d.get("last_exported_at") or "",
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
            self._to_book(d)
            for d in self.repo.list_books(query, author, language, sort, collection_id)
        ]

    def get(self, book_id: int) -> Book | None:
        d = self.repo.get_book(book_id)
        return self._to_book(d) if d else None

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
        tags_value = None
        if tags:
            cleaned = [t.strip() for t in tags if t.strip()]
            if cleaned:
                tags_value = cleaned
        authors_value = None
        if authors is not None:
            cleaned_authors = dedupe_authors(authors)
            if cleaned_authors:
                authors_value = cleaned_authors
        if series_value is None and tags_value is None and authors_value is None:
            return 0
        changed = 0
        for book_id in ids:
            current = self.repo.get_book(book_id)
            if not current:
                continue
            fields: dict = {}
            if series_value is not None and current["series"] != series_value:
                fields["series"] = series_value
            if tags_value is not None and current["tags"] != tags_value:
                fields["tags"] = tags_value
            if authors_value is not None:
                old_authors = current["authors"] or []
                if replace_authors:
                    new_authors = list(authors_value)
                else:
                    new_authors = append_authors(old_authors, authors_value)
                if new_authors != old_authors:
                    fields["authors"] = new_authors
                    fields["author_sort"] = updated_author_sort(
                        old_authors, current["author_sort"] or "", new_authors
                    )
            if fields:
                self.repo.update_book(book_id, **fields)
                changed += 1
        return changed

    # ----------------------------------------------------------- Export

    def export(self, book: Book, target: Path) -> Path:
        """Kopiert die EPUB an den Zielort (Original bleibt unverändert)."""
        target = Path(target)
        target.parent.mkdir(parents=True, exist_ok=True)
        target = unique_path(target)
        shutil.copy2(book.path, target)
        self.repo.mark_exported([book.id])
        return target

    def export_many(self, books: list[Book], target_dir: Path) -> dict:
        """Kopiert mehrere Bücher in einen Zielordner (Originale bleiben im Archiv).

        Je Buch „Titel - Autor.epub“ mit Kollisionsnummerierung; Fehler pro Buch
        werden abgefangen. Ergebnis: {"exported": [Pfade], "failed": [(Titel, Fehler)]}.
        Export-Zeitstempel nur für erfolgreich exportierte Bücher.
        """
        result = self.copy_books(books, target_dir)
        if result["ok_ids"]:
            self.repo.mark_exported(result["ok_ids"])
        return result

    def copy_books(self, books: list[Book], target_dir: Path) -> dict:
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
