"""Bibliotheks-Service: Archiv scannen/synchronisieren, Cover-Cache, Export.

Datenablage: laut Konfiguration (epuby/core/config.py), Default ~/epuby/db
bzw. ~/epuby/archive; portabel über epuby.toml im Projektordner.
Das Archiv bleibt die Quelle der Wahrheit für Dateien; die DB hält Metadaten,
manuelle Änderungen (Titel, Autoren, Serie, Tags) und den Cover-Cache.
"""

from __future__ import annotations

from pathlib import Path

from epuby.core.library.book import Book
from epuby.core.library.importing import import_csv
from epuby.core.library.service import Library
from epuby.core.storage import sha256_of, unique_path

PROJECT_ROOT = Path(__file__).resolve().parents[3]
_unique_path = unique_path

__all__ = [
    "Book",
    "Library",
    "PROJECT_ROOT",
    "import_csv",
    "sha256_of",
]
