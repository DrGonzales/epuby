"""Sammlungen: CRUD und Buchzuordnungen."""

from __future__ import annotations

import sqlite3

from epuby.db.repository.base import RepositoryBase


class CollectionsMixin(RepositoryBase):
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
        return [{"id": row["id"], "name": row["name"], "count": row["n"]} for row in rows]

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
        return {row["book_id"] for row in rows}

    def collections_for_book(self, book_id: int) -> list[str]:
        """Namen der Sammlungen eines Buchs alphabetisch."""
        rows = self.conn.execute(
            "SELECT c.name AS name FROM collections c "
            "JOIN book_collections bc ON bc.collection_id = c.id "
            "WHERE bc.book_id = ? ORDER BY c.name COLLATE NOCASE, c.name",
            (book_id,),
        ).fetchall()
        return [row["name"] for row in rows]
