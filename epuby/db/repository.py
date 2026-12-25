"""SQLite-Repository: CRUD, FTS5-Suche, Filter, Einstellungen.

JSON-Felder (authors, publisher, identifiers, tags) werden beim Lesen
automatisch dekodiert und beim Schreiben kodiert.
"""

import json
import re
import sqlite3
from collections.abc import Iterable
from pathlib import Path

from epuby.core.authors import replace_author, updated_author_sort
from epuby.core.languages import canonical_language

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
        self.conn.execute("PRAGMA foreign_keys=ON")
        # Sprachvarianten (de, de-DE, deu, ger) für Filter und Zähler gruppieren.
        self.conn.create_function("language_code", 1, canonical_language, deterministic=True)
        self.conn.executescript(SCHEMA.read_text(encoding="utf-8"))
        self._migrate()

    def _migrate(self) -> None:
        """Idempotente Schema-Migrationen für bestehende DBs (additiv)."""
        cols = {r["name"] for r in self.conn.execute("PRAGMA table_info(books)")}
        if "last_exported_at" not in cols:
            self.conn.execute("ALTER TABLE books ADD COLUMN last_exported_at TEXT")
            self.conn.commit()
        cols = {r["name"] for r in self.conn.execute("PRAGMA table_info(reading_positions)")}
        if "page" not in cols:
            self.conn.execute(
                "ALTER TABLE reading_positions ADD COLUMN page INTEGER NOT NULL DEFAULT 0"
            )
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

    def rename_author(self, old: str, new: str) -> int:
        """Benennt einen exakten Autor:innennamen atomar in allen Büchern um.

        Dubletten in einer Autorenliste werden vermieden, ``author_sort`` wird
        über den ersten Namen mitgeführt, FTS per Trigger aktualisiert. Liefert
        die Anzahl geänderter Bücher.
        """
        if not old or not new or old == new:
            return 0
        rows = self.conn.execute(
            "SELECT * FROM books WHERE EXISTS "
            "(SELECT 1 FROM json_each(books.authors) WHERE value = ?)",
            (old,),
        ).fetchall()
        if not rows:
            return 0
        changed = 0
        with self.conn:
            for row in rows:
                old_authors = _decode(row)["authors"]
                if not isinstance(old_authors, list):
                    old_authors = []
                new_authors = replace_author(old_authors, old, new)
                if new_authors == old_authors:
                    continue
                author_sort = updated_author_sort(
                    old_authors, row["author_sort"] or "", new_authors
                )
                self.conn.execute(
                    "UPDATE books SET authors = ?, author_sort = ?, "
                    "updated_at = datetime('now') WHERE id = ?",
                    (
                        json.dumps(new_authors, ensure_ascii=False),
                        author_sort,
                        row["id"],
                    ),
                )
                changed += 1
        return changed

    def delete_book(self, book_id: int) -> None:
        self.conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
        self.conn.commit()

    # ------------------------------------------------------------ Sammlungen

    def _validate_collection_name(self, name: str, *, exclude_id: int | None = None) -> str:
        """Trimmt und prüft einen Sammlungsnamen (nicht leer, casefold-eindeutig)."""
        cleaned = (name or "").strip()
        if not cleaned:
            raise ValueError("Sammlungsname darf nicht leer sein")
        key = cleaned.casefold()
        for row in self.conn.execute("SELECT id, name FROM collections").fetchall():
            if row["id"] != exclude_id and row["name"].casefold() == key:
                raise ValueError(f"Sammlung „{row['name']}“ existiert bereits")
        return cleaned

    def list_collections(self) -> list[dict]:
        """Alle Sammlungen alphabetisch mit Bücheranzahl."""
        rows = self.conn.execute(
            "SELECT c.id AS id, c.name AS name, COUNT(bc.book_id) AS n "
            "FROM collections c "
            "LEFT JOIN book_collections bc ON bc.collection_id = c.id "
            "GROUP BY c.id, c.name ORDER BY c.name COLLATE NOCASE, c.name"
        ).fetchall()
        return [{"id": r["id"], "name": r["name"], "count": r["n"]} for r in rows]

    def create_collection(self, name: str) -> int:
        cleaned = self._validate_collection_name(name)
        try:
            cur = self.conn.execute("INSERT INTO collections(name) VALUES (?)", (cleaned,))
        except sqlite3.IntegrityError as exc:
            raise ValueError(f"Sammlung „{cleaned}“ existiert bereits") from exc
        self.conn.commit()
        return int(cur.lastrowid or 0)

    def rename_collection(self, collection_id: int, name: str) -> bool:
        row = self.conn.execute(
            "SELECT id, name FROM collections WHERE id = ?", (collection_id,)
        ).fetchone()
        if not row:
            raise ValueError("Sammlung nicht gefunden")
        cleaned = self._validate_collection_name(name, exclude_id=collection_id)
        if cleaned == row["name"]:
            return False
        try:
            self.conn.execute(
                "UPDATE collections SET name = ? WHERE id = ?", (cleaned, collection_id)
            )
        except sqlite3.IntegrityError as exc:
            raise ValueError(f"Sammlung „{cleaned}“ existiert bereits") from exc
        self.conn.commit()
        return True

    def delete_collection(self, collection_id: int) -> None:
        self.conn.execute("DELETE FROM collections WHERE id = ?", (collection_id,))
        self.conn.commit()

    @staticmethod
    def _unique_ids(book_ids: list[int]) -> list[int]:
        return list(dict.fromkeys(int(book_id) for book_id in book_ids))

    def add_books_to_collection(self, collection_id: int, book_ids: list[int]) -> int:
        """Ordnet Bücher einer Sammlung zu; liefert die Anzahl neuer Zuordnungen."""
        if not self.conn.execute(
            "SELECT 1 FROM collections WHERE id = ?", (collection_id,)
        ).fetchone():
            raise ValueError("Sammlung nicht gefunden")
        ids = self._unique_ids(book_ids)
        if not ids:
            return 0
        before = self.conn.total_changes
        self.conn.executemany(
            "INSERT OR IGNORE INTO book_collections(book_id, collection_id) VALUES (?, ?)",
            [(book_id, collection_id) for book_id in ids],
        )
        self.conn.commit()
        return self.conn.total_changes - before

    def remove_books_from_collection(self, collection_id: int, book_ids: list[int]) -> int:
        """Entfernt Zuordnungen; liefert die Anzahl tatsächlich entfernter Zeilen."""
        ids = self._unique_ids(book_ids)
        if not ids:
            return 0
        before = self.conn.total_changes
        self.conn.executemany(
            "DELETE FROM book_collections WHERE collection_id = ? AND book_id = ?",
            [(collection_id, book_id) for book_id in ids],
        )
        self.conn.commit()
        return self.conn.total_changes - before

    def collection_book_ids(self, collection_id: int) -> set[int]:
        rows = self.conn.execute(
            "SELECT book_id FROM book_collections WHERE collection_id = ?",
            (collection_id,),
        ).fetchall()
        return {r["book_id"] for r in rows}

    def collections_for_book(self, book_id: int) -> list[str]:
        """Namen der Sammlungen eines Buchs alphabetisch."""
        rows = self.conn.execute(
            "SELECT c.name AS name FROM collections c "
            "JOIN book_collections bc ON bc.collection_id = c.id "
            "WHERE bc.book_id = ? ORDER BY c.name COLLATE NOCASE, c.name",
            (book_id,),
        ).fetchall()
        return [r["name"] for r in rows]

    def _where(
        self,
        query: str,
        author: str = "",
        language: str = "",
        use_fts: bool = True,
        collection_id: int | None = None,
    ) -> tuple[list[str], list]:
        """Gemeinsamer WHERE-Aufbau für Liste und Filter-Zähler.

        ``use_fts=False`` nutzt die LIKE-Ersatzsuche für exotische FTS-Eingaben.
        """
        where, params = [], []
        if query.strip():
            if use_fts:
                tokens = re.findall(r"\w+", query, re.UNICODE)
                if tokens:
                    match = " ".join(f'"{t}"*' for t in tokens)
                    where.append("b.id IN (SELECT rowid FROM books_fts WHERE books_fts MATCH ?)")
                    params.append(match)
            else:
                like = f"%{query}%"
                where.append(
                    "(b.title LIKE ? OR b.authors LIKE ? OR b.publisher LIKE ? OR b.series LIKE ?)"
                )
                params.extend([like] * 4)
        if author:
            where.append("EXISTS (SELECT 1 FROM json_each(b.authors) WHERE value = ?)")
            params.append(author)
        if language:
            code = canonical_language(language)
            if code:
                where.append("language_code(b.language) = ?")
                params.append(code)
        if collection_id is not None:
            where.append("b.id IN (SELECT book_id FROM book_collections WHERE collection_id = ?)")
            params.append(collection_id)
        return where, params

    def _query_filtered(
        self,
        select: str,
        from_clause: str,
        extra_where: list[str],
        tail: str,
        query: str,
        author: str,
        language: str,
        collection_id: int | None = None,
    ) -> list[sqlite3.Row]:
        """Führt eine gefilterte Abfrage aus (FTS, mit LIKE-Fallback)."""

        def build(use_fts: bool) -> tuple[str, list]:
            where, params = self._where(
                query, author, language, use_fts=use_fts, collection_id=collection_id
            )
            where += extra_where
            sql = f"{select} FROM {from_clause}"
            if where:
                sql += " WHERE " + " AND ".join(where)
            return sql + tail, params

        sql, params = build(True)
        try:
            return self.conn.execute(sql, params).fetchall()
        except sqlite3.OperationalError:
            # Fallback bei exotischer FTS-Eingabe: einfache LIKE-Suche
            sql, params = build(False)
            return self.conn.execute(sql, params).fetchall()

    def list_books(
        self,
        query: str = "",
        author: str = "",
        language: str = "",
        sort: str = "title",
        collection_id: int | None = None,
    ) -> list[dict]:
        order = {
            "author": "lower(COALESCE(NULLIF(b.author_sort, ''), b.authors))",
            "year": "b.pubdate DESC",
        }.get(sort, "lower(b.title)")
        rows = self._query_filtered(
            "SELECT b.*",
            "books b",
            [],
            f" ORDER BY {order}",
            query,
            author,
            language,
            collection_id,
        )
        return [_decode(r) for r in rows]

    def author_counts(
        self, query: str = "", language: str = "", collection_id: int | None = None
    ) -> list[tuple[str, int]]:
        """Autoren mit Anzahl im Scope aus Suche, Sprach- und Sammlungsfilter."""
        rows = self._query_filtered(
            "SELECT j.value AS name, COUNT(DISTINCT b.id) AS n",
            "books b, json_each(b.authors) AS j",
            ["j.value != ''"],
            " GROUP BY j.value ORDER BY n DESC, j.value COLLATE NOCASE",
            query,
            "",
            language,
            collection_id,
        )
        return [(r["name"], r["n"]) for r in rows]

    def language_counts(
        self, query: str = "", author: str = "", collection_id: int | None = None
    ) -> list[tuple[str, int]]:
        """Sprachen (kanonisch gruppiert) im Scope aus Suche, Autor- und Sammlungsfilter."""
        rows = self._query_filtered(
            "SELECT language_code(b.language) AS name, COUNT(*) AS n",
            "books b",
            ["language_code(b.language) != ''"],
            " GROUP BY language_code(b.language) ORDER BY n DESC, name",
            query,
            author,
            "",
            collection_id,
        )
        return [(r["name"], r["n"]) for r in rows]

    def count_matching(
        self,
        query: str = "",
        author: str = "",
        language: str = "",
        collection_id: int | None = None,
    ) -> int:
        """Anzahl der Bücher, die Suche, Filter und ggf. Sammlung treffen."""
        rows = self._query_filtered(
            "SELECT COUNT(*) AS n",
            "books b",
            [],
            "",
            query,
            author,
            language,
            collection_id,
        )
        return rows[0]["n"]

    def collection_counts(
        self, query: str = "", author: str = "", language: str = ""
    ) -> list[tuple[int, str, int]]:
        """Sammlungen mit Bücheranzahl im Scope aus Suche, Autor- und Sprachfilter.

        Der Sammlungsfilter selbst zählt nicht mit; Sammlungen ohne Treffer
        erscheinen mit 0.
        """

        def build(use_fts: bool) -> tuple[str, list]:
            where, params = self._where(query, author, language, use_fts=use_fts)
            cond = " AND " + " AND ".join(where) if where else ""
            sql = (
                "SELECT c.id AS id, c.name AS name, "
                "(SELECT COUNT(*) FROM book_collections bc "
                "JOIN books b ON b.id = bc.book_id "
                f"WHERE bc.collection_id = c.id{cond}) AS n "
                "FROM collections c ORDER BY c.name COLLATE NOCASE, c.name"
            )
            return sql, params

        sql, params = build(True)
        try:
            rows = self.conn.execute(sql, params).fetchall()
        except sqlite3.OperationalError:
            sql, params = build(False)
            rows = self.conn.execute(sql, params).fetchall()
        return [(r["id"], r["name"], r["n"]) for r in rows]

    def all_books(self) -> list[dict]:
        return [_decode(r) for r in self.conn.execute("SELECT * FROM books ORDER BY id").fetchall()]

    def existing_book_ids(self, book_ids: Iterable[int]) -> set[int]:
        """Liefert die IDs aus ``book_ids``, die noch in der DB existieren."""
        ids = list(dict.fromkeys(int(book_id) for book_id in book_ids))
        if not ids:
            return set()
        placeholders = ", ".join("?" for _ in ids)
        rows = self.conn.execute(
            f"SELECT id FROM books WHERE id IN ({placeholders})", ids
        ).fetchall()
        return {r["id"] for r in rows}

    def count(self) -> int:
        return self.conn.execute("SELECT count(*) FROM books").fetchone()[0]

    def covers_count(self) -> int:
        return self.conn.execute(
            "SELECT count(*) FROM books WHERE cover_path IS NOT NULL AND cover_path != ''"
        ).fetchone()[0]

    def cover_referenced(self, cover_path: str) -> bool:
        """Gibt an, ob noch ein Buch auf den Cover-Pfad verweist."""
        row = self.conn.execute(
            "SELECT 1 FROM books WHERE cover_path = ? LIMIT 1", (cover_path,)
        ).fetchone()
        return row is not None

    def authors(self) -> list[str]:
        rows = self.conn.execute(
            "SELECT DISTINCT value FROM books, json_each(books.authors) "
            "ORDER BY value COLLATE NOCASE"
        ).fetchall()
        return [r["value"] for r in rows]

    def file_hashes(self) -> set[str]:
        """Alle bekannten SHA-256-Hashes (für die Dublettenprüfung beim Import)."""
        rows = self.conn.execute(
            "SELECT file_hash FROM books WHERE file_hash IS NOT NULL AND file_hash != ''"
        ).fetchall()
        return {r["file_hash"] for r in rows}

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

    # ------------------------------------------------------- Leseposition

    def get_reading_position(self, book_id: int) -> dict | None:
        row = self.conn.execute(
            "SELECT chapter, page FROM reading_positions WHERE book_id = ?",
            (book_id,),
        ).fetchone()
        return dict(row) if row else None

    def save_reading_position(self, book_id: int, chapter: int, page: int) -> None:
        self.conn.execute(
            "INSERT INTO reading_positions(book_id, chapter, page, updated_at) "
            "VALUES(?, ?, ?, datetime('now')) "
            "ON CONFLICT(book_id) DO UPDATE SET "
            "chapter = excluded.chapter, page = excluded.page, "
            "updated_at = datetime('now')",
            (book_id, chapter, max(0, int(page))),
        )
        self.conn.commit()
