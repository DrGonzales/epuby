"""Dialog „Autor:innen-Namen vereinheitlichen“ (Todo 29).

Zeigt vorhandene Namen, schlägt erkannte Varianten und Namensumwandlungen vor,
listet die betroffenen Bücher als Vorschau und benennt erst nach Bestätigung in
der Datenbank um (EPUB-Dateien bleiben unverändert).
"""

from __future__ import annotations

import logging
from collections.abc import Callable

import flet as ft

from epuby.core.authors import author_name_options, format_authors
from epuby.ui.context import AppContext

log = logging.getLogger(__name__)


def _update(control: ft.Control) -> None:
    """Update nur, wenn der Control am Page-Baum hängt (headless-tolerant)."""
    if getattr(control, "parent", None) is not None:
        control.update()


def open_author_rename_dialog(
    ctx: AppContext,
    on_renamed: Callable[[str, str, int], None] | None = None,
) -> None:
    """Öffnet den Umbenennen-Dialog; meldet Erfolg über ``on_renamed``."""
    page, lib = ctx.page, ctx.lib
    names = sorted(lib.repo.authors(), key=lambda s: (s.casefold(), s))
    if not names:
        ctx.snack("Keine Autor:innen in der Bibliothek")
        return

    source_dd = ft.Dropdown(
        label="Bisheriger Name",
        width=460,
        dense=True,
        border=ft.OutlineInputBorder(border_radius=12),
        value="",
        options=[ft.dropdown.Option(name, name) for name in names],
        on_select=lambda e: select_source(e),
    )
    target_dd = ft.Dropdown(
        label="Zielname / Variante",
        width=460,
        dense=True,
        border=ft.OutlineInputBorder(border_radius=12),
        value="",
        options=[],
        disabled=True,
        on_select=lambda e: sync_action(),
    )
    hint = ft.Text(
        "Bitte einen vorhandenen Namen wählen; Varianten und Umformungen werden vorgeschlagen.",
        size=12,
        color=ft.Colors.ON_SURFACE_VARIANT,
    )
    preview_title = ft.Text("Vorschau", size=12, weight=ft.FontWeight.W_600)
    preview_list = ft.Column(spacing=8, scroll=ft.ScrollMode.AUTO, height=180)
    rename_btn = ft.FilledButton(
        "Umbenennen",
        icon=ft.Icons.DRIVE_FILE_RENAME_OUTLINE,
        disabled=True,
        on_click=lambda e: confirm(),
    )

    def sync_action() -> None:
        old = source_dd.value or ""
        new = target_dd.value or ""
        rename_btn.disabled = not (old and new and new != old)
        _update(rename_btn)

    def render_preview(old: str) -> None:
        books = lib.books(author=old) if old else []
        if not old:
            preview_title.value = "Vorschau"
            preview_list.controls = []
        elif books:
            preview_title.value = f"Betroffene Bücher ({len(books)}):"
            preview_list.controls = [
                ft.Column(
                    [
                        ft.Text(book.title, size=13),
                        ft.Text(
                            format_authors(book.authors),
                            size=11,
                            color=ft.Colors.ON_SURFACE_VARIANT,
                        ),
                    ],
                    spacing=1,
                    tight=True,
                )
                for book in books
            ]
        else:
            preview_title.value = "Betroffene Bücher (0):"
            preview_list.controls = [
                ft.Text(
                    "Keine betroffenen Bücher gefunden.",
                    size=12,
                    color=ft.Colors.ON_SURFACE_VARIANT,
                )
            ]
        _update(preview_title)
        _update(preview_list)

    def select_source(e=None) -> None:
        old = source_dd.value or ""
        options = author_name_options(old, names) if old else []
        target_dd.options = [ft.dropdown.Option(option, option) for option in options]
        target_dd.value = ""
        target_dd.disabled = not options
        if not old:
            hint.value = (
                "Bitte einen vorhandenen Namen wählen; Varianten und Umformungen "
                "werden vorgeschlagen."
            )
        elif options:
            hint.value = "Vorschläge aus Bestandsvarianten und Namensumwandlung."
        else:
            hint.value = "Keine Variante oder eindeutige Zielform im Bestand gefunden."
        _update(target_dd)
        _update(hint)
        render_preview(old)
        sync_action()

    def confirm(e=None) -> None:
        old = source_dd.value or ""
        new = target_dd.value or ""
        if not old or not new or old == new:
            return
        books = lib.books(author=old)
        count = len(books)
        word = "Buch" if count == 1 else "Bücher"

        def do_rename(e2=None) -> None:
            try:
                changed = lib.rename_author(old, new)
            except Exception as exc:  # DB-Fehler: Transaktion ist zurückgerollt
                log.error("Umbenennen fehlgeschlagen: %s", exc)
                page.pop_dialog()  # Bestätigung schließen, Dialog bleibt offen
                ctx.snack(f"Umbenennen fehlgeschlagen: {exc}")
                return
            page.pop_dialog()  # Bestätigung schließen
            page.pop_dialog()  # Umbenennen-Dialog schließen
            changed_word = "Buch" if changed == 1 else "Bücher"
            ctx.snack(f"{changed} {changed_word} umbenannt: „{old}“ → „{new}“")
            if on_renamed is not None:
                on_renamed(old, new, changed)

        confirm_dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text(f"{count} {word} umbenennen?"),
            content=ft.Column(
                [
                    ft.Text(f"„{old}“ → „{new}“", weight=ft.FontWeight.BOLD),
                    ft.Text(
                        "Es wird nur die Datenbank geändert; die EPUB-Dateien bleiben "
                        "unverändert. Die Umbenennung betrifft alle Bücher mit dem "
                        "exakten bisherigen Namen.",
                        size=12,
                    ),
                ],
                spacing=8,
                tight=True,
            ),
            actions=[
                ft.TextButton("Abbrechen", on_click=lambda e2: page.pop_dialog()),
                ft.FilledButton(
                    "Umbenennen",
                    icon=ft.Icons.DRIVE_FILE_RENAME_OUTLINE,
                    on_click=do_rename,
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        page.show_dialog(confirm_dlg)

    dlg = ft.AlertDialog(
        modal=True,
        title=ft.Text("Autor:innen-Namen vereinheitlichen"),
        content=ft.Container(
            width=560,
            content=ft.Column(
                [
                    source_dd,
                    target_dd,
                    hint,
                    ft.Divider(height=12),
                    preview_title,
                    preview_list,
                ],
                spacing=12,
                tight=True,
            ),
        ),
        actions=[
            ft.TextButton("Abbrechen", on_click=lambda e: page.pop_dialog()),
            rename_btn,
        ],
        actions_alignment=ft.MainAxisAlignment.END,
    )
    page.show_dialog(dlg)
