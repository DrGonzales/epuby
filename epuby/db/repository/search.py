"""FTS5-Suche, Filter und Facetten-Zähler."""

from __future__ import annotations

import re
import sqlite3

from epuby.core.languages import canonical_language
from epuby.db.repository.base import RepositoryBase
from epuby.db.repository.codec import decode


class SearchMixin(RepositoryBase):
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
        where: list[str] = []
        params: list = []
        if query.strip():
            if use_fts:
                tokens = re.findall(r"\w+", query, re.UNICODE)
                if tokens:
                    match = " ".join(f'"{token}"*' for token in tokens)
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
        return [decode(row) for row in rows]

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
        return [(row["name"], row["n"]) for row in rows]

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
        return [(row["name"], row["n"]) for row in rows]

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
        return [(row["id"], row["name"], row["n"]) for row in rows]
