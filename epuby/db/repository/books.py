"""Buch-CRUD, Autor:innen-Umbenennung und Bestandszähler."""

from __future__ import annotations

import json
from collections.abc import Iterable

from epuby.core.authors import replace_author, updated_author_sort
from epuby.db.repository.base import RepositoryBase
from epuby.db.repository.codec import WRITABLE, decode, encode


class BooksMixin(RepositoryBase):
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

    def upsert_book(self, data: dict) -> int:
        """Insert oder Update anhand von file_path; liefert die Buch-ID."""
        data = encode(data)
        existing = self.conn.execute(
            "SELECT id FROM books WHERE file_path = ?", (data["file_path"],)
        ).fetchone()
        if existing:
            self.update_book(existing["id"], **{k: v for k, v in data.items() if k in WRITABLE})
            return existing["id"]
        cols = [key for key in data if key in WRITABLE]
        sql = f"INSERT INTO books ({', '.join(cols)}) VALUES ({', '.join('?' for _ in cols)})"
        cur = self.conn.execute(sql, [data[col] for col in cols])
        self.conn.commit()
        return cur.lastrowid or 0

    def update_book(self, book_id: int, **fields) -> None:
        fields = encode({key: value for key, value in fields.items() if key in WRITABLE})
        if not fields:
            return
        sets = ", ".join(f"{key} = ?" for key in fields)
        sql = f"UPDATE books SET {sets}, updated_at = datetime('now') WHERE id = ?"
        self.conn.execute(sql, [*fields.values(), book_id])
        self.conn.commit()

    def get_book(self, book_id: int) -> dict | None:
        row = self.conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        return decode(row) if row else None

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
                old_authors = decode(row)["authors"]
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

    def all_books(self) -> list[dict]:
        rows = self.conn.execute("SELECT * FROM books ORDER BY id").fetchall()
        return [decode(row) for row in rows]

    def existing_book_ids(self, book_ids: Iterable[int]) -> set[int]:
        """Liefert die IDs aus ``book_ids``, die noch in der DB existieren."""
        ids = list(dict.fromkeys(int(book_id) for book_id in book_ids))
        if not ids:
            return set()
        placeholders = ", ".join("?" for _ in ids)
        rows = self.conn.execute(
            f"SELECT id FROM books WHERE id IN ({placeholders})", ids
        ).fetchall()
        return {row["id"] for row in rows}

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
        return [row["value"] for row in rows]

    def file_hashes(self) -> set[str]:
        """Alle bekannten SHA-256-Hashes (für die Dublettenprüfung beim Import)."""
        rows = self.conn.execute(
            "SELECT file_hash FROM books WHERE file_hash IS NOT NULL AND file_hash != ''"
        ).fetchall()
        return {row["file_hash"] for row in rows}

    def languages(self) -> list[str]:
        rows = self.conn.execute(
            "SELECT DISTINCT language FROM books WHERE language != '' ORDER BY language"
        ).fetchall()
        return [row["language"] for row in rows]
