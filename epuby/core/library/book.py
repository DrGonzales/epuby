"""Buchmodell für die Bibliotheksansicht und den Export."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from epuby.core.naming import build_filename


@dataclass
class Book:
    """Ein Buch mit DB-Metadaten und dem Pfad zur Archiv-EPUB."""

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
        match = re.search(r"\d{4}", self.pubdate or "")
        return match.group(0) if match else ""

    @property
    def size_mb(self) -> float:
        return (self.file_size or 0) / 1_000_000

    def suggested_filename(self) -> str:
        return build_filename({"title": self.title, "authors": self.authors})
