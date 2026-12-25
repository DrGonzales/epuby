"""SQLite-Repository: CRUD, FTS5-Suche, Filter, Einstellungen.

JSON-Felder (authors, publisher, identifiers, tags) werden beim Lesen
automatisch dekodiert und beim Schreiben kodiert.
"""

from __future__ import annotations

from epuby.db.repository.service import Repository

__all__ = ["Repository"]
