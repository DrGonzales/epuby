"""Exportaktionen der Bibliothek: einzeln oder als Auswahl."""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path

from epuby.core.library import Book

log = logging.getLogger(__name__)


class LibraryExportMixin:
    """Exportiert einzelne Bücher per Dialog und Auswahlen in einen Ordner."""

    async def _export_selected(self, e) -> None:
        self.reset_modifiers()
        await self._export_books(self._selected_books())

    async def _export_books(self, books: list[Book]) -> None:
        """Exportiert die übergebenen Bücher (einzeln per Dialog, sonst Ordner)."""
        if not books:
            return
        if len(books) == 1:
            await self.ctx.export_book(books[0])
            return
        target = await self.ctx.file_picker.get_directory_path(
            dialog_title=f"Zielordner für {len(books)} Bücher wählen",
            initial_directory=str(self.ctx.cfg.export_dir),
        )
        if not target:
            return
        total = len(books)
        self._set_status(f"Exportiere {total} Bücher nach {target} …")
        try:
            result = await asyncio.to_thread(self.lib.copy_books, books, Path(target))
        except Exception as exc:  # Ordner nicht schreibbar o. Ä.
            log.error("Massen-Export fehlgeschlagen: %s", exc)
            self.refresh()
            self._set_status("Massen-Export fehlgeschlagen")
            self.ctx.snack(f"Export fehlgeschlagen: {exc}")
            return
        if result["ok_ids"]:  # DB bleibt im UI-Thread (SQLite ist thread-gebunden)
            self.lib.repo.mark_exported(result["ok_ids"])
        exported = len(result["exported"])
        failed = result["failed"]
        self.refresh()
        if failed:
            names = ", ".join(title for title, _ in failed[:3])
            suffix = f" (+{len(failed) - 3} weitere)" if len(failed) > 3 else ""
            msg = (
                f"{exported} von {total} exportiert, {len(failed)} fehlgeschlagen: {names}{suffix}"
            )
        else:
            msg = f"{exported} von {total} exportiert nach {target}"
        self._set_status(msg)
        self.ctx.snack(msg)
