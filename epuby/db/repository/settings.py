"""Einstellungen und Lesepositionen."""

from __future__ import annotations

from epuby.db.repository.base import RepositoryBase


class SettingsMixin(RepositoryBase):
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
