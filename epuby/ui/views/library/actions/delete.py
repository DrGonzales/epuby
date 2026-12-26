"""Löschaktionen der Bibliothek mit Rückfrage und Papierkorb."""

from __future__ import annotations

import flet as ft

from epuby.core.library import Book


class LibraryDeleteMixin:
    """Entfernt Bücher nach gemeinsamer Rückfrage in den Archiv-Papierkorb."""

    def _delete_selected(self, e) -> None:
        self._delete_books(self._selected_books())

    def _delete_books(self, books: list[Book]) -> None:
        """Löscht die übergebenen Bücher nach einer gemeinsamen Rückfrage."""
        if not books:
            return
        self.reset_modifiers()
        n = len(books)
        page = self.ctx.page
        trash = self.lib.archive_dir / ".trash"

        def do_delete(e2) -> None:
            page.pop_dialog()
            self.lib.delete_many(books)
            deleted_ids = {b.id for b in books}
            self.state["selected"] -= deleted_ids
            for book_id in deleted_ids:
                self._card_cache.pop(book_id, None)
            self.refresh_filters()
            self.refresh()
            word = "Buch" if n == 1 else "Bücher"
            self.ctx.snack(f"{n} {word} gelöscht – wiederherstellbar in {trash}")

        subject = "Das ausgewählte Buch" if n == 1 else f"Die {n} ausgewählten Bücher"
        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text(f"{n} {'Buch' if n == 1 else 'Bücher'} löschen?"),
            content=ft.Text(
                f"{subject} werden aus der Bibliothek entfernt. Die EPUB-Dateien "
                f"wandern in den Papierkorb ({trash}) und können von dort "
                "wiederhergestellt werden."
            ),
            actions=[
                ft.TextButton("Abbrechen", on_click=lambda e2: page.pop_dialog()),
                ft.FilledButton(
                    "Löschen",
                    icon=ft.Icons.DELETE,
                    on_click=do_delete,
                    style=ft.ButtonStyle(bgcolor=ft.Colors.ERROR, color=ft.Colors.ON_ERROR),
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        page.show_dialog(dlg)
