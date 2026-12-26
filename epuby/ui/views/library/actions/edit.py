"""Gruppenbearbeitung von Serie, Tags und Autor:innen."""

from __future__ import annotations

import flet as ft

from epuby.core.authors import format_authors, parse_authors
from epuby.core.library import Book
from epuby.ui.views.library import common


class LibraryEditMixin:
    """Setzt Metadaten für mehrere ausgewählte Bücher in einem Dialog."""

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
