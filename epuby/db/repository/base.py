"""Verbindungsaufbau, Schema-Migration und gemeinsame Basis des Repository."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from epuby.core.languages import canonical_language

SCHEMA = Path(__file__).resolve().parents[1] / "schema.sql"


class RepositoryBase:
    """Öffnet die SQLite-DB und migriert das Schema idempotent."""

    conn: sqlite3.Connection

    def __init__(self, db_path: Path) -> None:
        db_path = Path(db_path)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA foreign_keys=ON")
        # Sprachvarianten (de, de-DE, deu, ger) für Filter und Zähler gruppieren.
        self.conn.create_function("language_code", 1, canonical_language, deterministic=True)
        self.conn.executescript(SCHEMA.read_text(encoding="utf-8"))
        self._migrate()

    def _migrate(self) -> None:
        """Idempotente Schema-Migrationen für bestehende DBs (additiv)."""
        cols = {row["name"] for row in self.conn.execute("PRAGMA table_info(books)")}
        if "last_exported_at" not in cols:
            self.conn.execute("ALTER TABLE books ADD COLUMN last_exported_at TEXT")
            self.conn.commit()
        cols = {row["name"] for row in self.conn.execute("PRAGMA table_info(reading_positions)")}
        if "page" not in cols:
            self.conn.execute(
                "ALTER TABLE reading_positions ADD COLUMN page INTEGER NOT NULL DEFAULT 0"
            )
            self.conn.commit()

    def close(self) -> None:
        self.conn.close()
