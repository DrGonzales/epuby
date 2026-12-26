"""Verwaltung von Autor:innen und Sammlungen aus der Bibliothek."""

from __future__ import annotations

from epuby.core.library import Book
from epuby.ui.components.author_rename import open_author_rename_dialog
from epuby.ui.components.collections import (
    open_assign_collections_dialog,
    open_manage_collections_dialog,
)
from epuby.ui.shortcuts import is_dialog_open


class LibraryManageMixin:
    """Öffnet Autor:innen-Umbenennung sowie Sammlungszuordnung und -verwaltung."""

    def _open_author_rename(self, e=None) -> None:
        """Öffnet den Dialog zum Vereinheitlichen von Autor:innen-Namen."""
        self.reset_modifiers()

        def on_renamed(old: str, new: str, count: int) -> None:
            if self.state["author"] == old:
                self.state["author"] = new
                self.author_dd.value = new
            self.refresh_filters()
            self.refresh()

        open_author_rename_dialog(self.ctx, on_renamed=on_renamed)

    def _collections_changed(self) -> None:
        """Aktualisiert Filter/Raster nach Sammlungsänderungen."""
        self.refresh_filters()
        self.refresh()
        if not is_dialog_open(self.ctx.page):
            self.focus_modifiers()

    def _assign_collections(self, books: list[Book]) -> None:
        """Öffnet den Zuordnungsdialog für Einzelbuch oder Auswahl."""
        if not books:
            return
        self.reset_modifiers()
        open_assign_collections_dialog(self.ctx, books, on_changed=self._collections_changed)

    def _open_collections_dialog(self, e=None) -> None:
        """Öffnet den Verwaltungsdialog für Sammlungen."""
        self.reset_modifiers()
        open_manage_collections_dialog(self.ctx, on_changed=self._collections_changed)
