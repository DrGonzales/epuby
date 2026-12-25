"""Export-, Bearbeitungs-, Lösch- und Verwaltungsaktionen der Bibliothek."""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path

import flet as ft

from epuby.core.authors import format_authors, parse_authors
from epuby.core.library import Book
from epuby.ui.components.author_rename import open_author_rename_dialog
from epuby.ui.components.collections import (
    open_assign_collections_dialog,
    open_manage_collections_dialog,
)
from epuby.ui.shortcuts import is_dialog_open
from epuby.ui.views.library import common

log = logging.getLogger(__name__)


class LibraryActionsMixin:
    """Export, Autor:innen-/Sammlungsverwaltung, Gruppenbearbeitung und Löschen."""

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

    def _edit_selected(self, e) -> None:
        self._edit_books(self._selected_books())

    def _edit_books(self, books: list[Book]) -> None:
        """Gruppen-Edit: Serie, Tags und Autor:innen für die Bücher setzen."""
        if not books:
            return
        self.reset_modifiers()
        ids = [b.id for b in books]
        # Vorbefüllung nur bei einheitlichem Wert über alle ausgewählten Bücher
        series_values = {b.series for b in books}
        tags_values = {tuple(b.tags) for b in books}
        author_values = {tuple(b.authors) for b in books}
        series_init = next(iter(series_values)) if len(series_values) == 1 else ""
        tags_init = ", ".join(next(iter(tags_values))) if len(tags_values) == 1 else ""
        authors_init = (
            format_authors(list(next(iter(author_values)))) if len(author_values) == 1 else ""
        )

        page = self.ctx.page
        series_f = ft.TextField(label="Serie (leer = unverändert)", value=series_init, dense=True)
        tags_f = ft.TextField(
            label="Tags, kommagetrennt (leer = unverändert)", value=tags_init, dense=True
        )
        authors_f = ft.TextField(
            label="Autor:innen, mit Semikolon getrennt (leer = unverändert)",
            value=authors_init,
            dense=True,
        )
        warning = ft.Text(
            "Achtung: Ersetzt die bisherigen Autor:innen aller ausgewählten Bücher.",
            size=12,
            color=ft.Colors.ERROR,
            visible=False,
        )

        def toggle_warning(e2=None) -> None:
            warning.visible = bool(replace_cb.value)
            common._update(warning)

        replace_cb = ft.Checkbox(
            label="Bestehende Autor:innen ersetzen",
            value=False,
            on_change=toggle_warning,
        )

        def commit(series: str, tags: list[str], authors: list[str], replace: bool) -> None:
            changed = self.lib.save_edits_many(
                ids,
                series=series,
                tags=tags,
                authors=authors,
                replace_authors=replace,
            )
            page.pop_dialog()
            self.refresh_filters()
            self.refresh()
            if changed:
                word = "Buch" if changed == 1 else "Bücher"
                self.ctx.snack(f"Metadaten für {changed} {word} aktualisiert")
            else:
                self.ctx.snack("Keine Änderung – leere Felder bleiben unberührt")

        def apply(e2=None) -> None:
            series = series_f.value.strip()
            tags = [t.strip() for t in tags_f.value.split(",") if t.strip()]
            authors = parse_authors(authors_f.value)
            replace = bool(replace_cb.value)
            if replace and authors:
                count = len(books)
                word = "Buch" if count == 1 else "Bücher"

                def do_replace(e3=None) -> None:
                    page.pop_dialog()  # Bestätigung schließen
                    commit(series, tags, authors, True)

                confirm = ft.AlertDialog(
                    modal=True,
                    title=ft.Text("Autor:innen ersetzen?"),
                    content=ft.Column(
                        [
                            ft.Text(
                                f"Die bisherigen Autor:innen von {count} {word} werden "
                                "ersetzt durch:"
                            ),
                            ft.Text(format_authors(authors), weight=ft.FontWeight.BOLD),
                            ft.Text(
                                "Die EPUB-Dateien bleiben unverändert.",
                                size=12,
                                color=ft.Colors.ON_SURFACE_VARIANT,
                            ),
                        ],
                        spacing=8,
                        tight=True,
                    ),
                    actions=[
                        ft.TextButton("Abbrechen", on_click=lambda e3: page.pop_dialog()),
                        ft.FilledButton(
                            "Ersetzen",
                            icon=ft.Icons.FIND_REPLACE,
                            style=ft.ButtonStyle(bgcolor=ft.Colors.ERROR, color=ft.Colors.ON_ERROR),
                            on_click=do_replace,
                        ),
                    ],
                    actions_alignment=ft.MainAxisAlignment.END,
                )
                page.show_dialog(confirm)
                return
            commit(series, tags, authors, replace)

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text(f"Metadaten bearbeiten ({len(books)} ausgewählt)"),
            content=ft.Column(
                [
                    series_f,
                    tags_f,
                    authors_f,
                    replace_cb,
                    warning,
                    ft.Text(
                        "Nur ausgefüllte Felder werden angewendet; Tags ersetzen "
                        "bisherige Tags der Auswahl. Autor:innen werden standardmäßig "
                        "ohne Dubletten hinzugefügt.",
                        size=11,
                        color=ft.Colors.ON_SURFACE_VARIANT,
                    ),
                ],
                spacing=12,
                tight=True,
                width=460,
            ),
            actions=[
                ft.TextButton("Abbrechen", on_click=lambda e2: page.pop_dialog()),
                ft.FilledButton("Übernehmen", icon=ft.Icons.SAVE, on_click=apply),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        page.show_dialog(dlg)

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

    def _set_status(self, text: str) -> None:
        self.status.value = text
        common._update(self.status)
