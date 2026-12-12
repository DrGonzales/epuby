"""SQLite-Repository: CRUD, FTS5-Suche, Filter, Einstellungen.

JSON-Felder (authors, publisher, identifiers, tags) werden beim Lesen
automatisch dekodiert und beim Schreiben kodiert.
"""

import json
import re
import sqlite3
from pathlib import Path

SCHEMA = Path(__file__).with_name("schema.sql")

JSON_FIELDS = ("authors", "publisher", "identifiers", "tags")
WRITABLE = (
    "title",
    "sort_title",
    "authors",
    "author_sort",
    "series",
    "series_index",
    "language",
    "publisher",
    "pubdate",
    "identifiers",
    "tags",
    "description",
    "rating",
    "file_path",
    "file_hash",
    "file_size",
    "file_mtime",
    "cover_path",
    "last_exported_at",
)


def _decode(row: sqlite3.Row) -> dict:
    d = dict(row)
    for f in JSON_FIELDS:
        try:
            d[f] = json.loads(d.get(f) or "[]")
        except (TypeError, json.JSONDecodeError):
            d[f] = []
    return d


def _encode(fields: dict) -> dict:
    out = dict(fields)
    for f in JSON_FIELDS:
        if f in out and not isinstance(out[f], str):
            out[f] = json.dumps(out[f], ensure_ascii=False)
    return out


class Repository:
    def __init__(self, db_path: Path):
        db_path = Path(db_path)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.executescript(SCHEMA.read_text(encoding="utf-8"))
        self._migrate()

    def _migrate(self) -> None:
        """Idempotente Schema-Migrationen für bestehende DBs (additiv)."""
        cols = {r["name"] for r in self.conn.execute("PRAGMA table_info(books)")}
        if "last_exported_at" not in cols:
            self.conn.execute("ALTER TABLE books ADD COLUMN last_exported_at TEXT")
            self.conn.commit()

    def mark_exported(self, book_ids: list[int]) -> None:
        """Setzt den Export-Zeitstempel (UTC) für die angegebenen Bücher."""
        if not book_ids:
            return
        placeholders = ", ".join("?" for _ in book_ids)
        self.conn.execute(
            f"UPDATE books SET last_exported_at = datetime('now') WHERE id IN ({placeholders})",
            book_ids,
        )
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    # ------------------------------------------------------------ Bücher

    def upsert_book(self, data: dict) -> int:
        """Insert oder Update anhand von file_path; liefert die Buch-ID."""
        data = _encode(data)
        existing = self.conn.execute(
            "SELECT id FROM books WHERE file_path = ?", (data["file_path"],)
        ).fetchone()
        if existing:
            self.update_book(existing["id"], **{k: v for k, v in data.items() if k in WRITABLE})
            return existing["id"]
        cols = [k for k in data if k in WRITABLE]
        sql = f"INSERT INTO books ({', '.join(cols)}) VALUES ({', '.join('?' for _ in cols)})"
        cur = self.conn.execute(sql, [data[c] for c in cols])
        self.conn.commit()
        return cur.lastrowid or 0

    def update_book(self, book_id: int, **fields) -> None:
        fields = _encode({k: v for k, v in fields.items() if k in WRITABLE})
        if not fields:
            return
        sets = ", ".join(f"{k} = ?" for k in fields)
        sql = f"UPDATE books SET {sets}, updated_at = datetime('now') WHERE id = ?"
        self.conn.execute(sql, [*fields.values(), book_id])
        self.conn.commit()

    def get_book(self, book_id: int) -> dict | None:
        row = self.conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        return _decode(row) if row else None

    def delete_book(self, book_id: int) -> None:
        self.conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
        self.conn.commit()

    def list_books(
        self, query: str = "", author: str = "", language: str = "", sort: str = "title"
    ) -> list[dict]:
        where, params = [], []
        if query.strip():
            tokens = re.findall(r"\w+", query, re.UNICODE)
            if tokens:
                match = " ".join(f'"{t}"*' for t in tokens)
                where.append("b.id IN (SELECT rowid FROM books_fts WHERE books_fts MATCH ?)")
                params.append(match)
        if author:
            where.append("EXISTS (SELECT 1 FROM json_each(b.authors) WHERE value = ?)")
            params.append(author)
        if language:
            where.append("b.language = ?")
            params.append(language)
        order = {
            "author": "lower(COALESCE(NULLIF(b.author_sort, ''), b.authors))",
            "year": "b.pubdate DESC",
        }.get(sort, "lower(b.title)")
        sql = "SELECT b.* FROM books b"
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += f" ORDER BY {order}"
        try:
            rows = self.conn.execute(sql, params).fetchall()
        except sqlite3.OperationalError:
            # Fallback bei exotischer FTS-Eingabe: einfache LIKE-Suche
            like = f"%{query}%"
            sql = (
                "SELECT b.* FROM books b WHERE (b.title LIKE ? OR b.authors LIKE ? "
                "OR b.publisher LIKE ? OR b.series LIKE ?) ORDER BY " + order
            )
            rows = self.conn.execute(sql, [like] * 4).fetchall()
        return [_decode(r) for r in rows]

    def all_books(self) -> list[dict]:
        return [_decode(r) for r in self.conn.execute("SELECT * FROM books ORDER BY id").fetchall()]

    def count(self) -> int:
        return self.conn.execute("SELECT count(*) FROM books").fetchone()[0]

    def covers_count(self) -> int:
        return self.conn.execute(
            "SELECT count(*) FROM books WHERE cover_path IS NOT NULL AND cover_path != ''"
        ).fetchone()[0]

    def authors(self) -> list[str]:
        rows = self.conn.execute(
            "SELECT DISTINCT value FROM books, json_each(books.authors) "
            "ORDER BY value COLLATE NOCASE"
        ).fetchall()
        return [r["value"] for r in rows]

    def languages(self) -> list[str]:
        rows = self.conn.execute(
            "SELECT DISTINCT language FROM books WHERE language != '' ORDER BY language"
        ).fetchall()
        return [r["language"] for r in rows]

    # ------------------------------------------------------- Einstellungen

    def get_setting(self, key: str, default: str = "") -> str:
        row = self.conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else default

    def set_setting(self, key: str, value: str) -> None:
        self.conn.execute(
            "INSERT INTO settings(key, value) VALUES(?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )
        self.conn.commit()
