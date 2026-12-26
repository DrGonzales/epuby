"""Detail-Dialog: Metadaten bearbeiten (nur DB), Export, Lesen, Speichern, Löschen."""

from __future__ import annotations

from collections.abc import Callable

import flet as ft

from epuby.core.authors import parse_authors
from epuby.core.library import Book
from epuby.ui.context import AppContext
from epuby.ui.shortcuts import active_dialog, handle_dialog_escape, matches
from epuby.ui.views.detail.form import (
    DetailActions,
    build_button_row,
    build_cover,
    build_details,
    build_dialog,
    build_fields,
)
from epuby.ui.views.detail.formatting import format_exported
from epuby.ui.views.reader import open_reader


def open_detail(
    ctx: AppContext,
    b: Book,
    on_changed: Callable[[], None],
    on_read: Callable[[Book], None] | None = None,
    on_closed: Callable[[], None] | None = None,
) -> None:
    """Zeigt den Detail-Dialog; on_changed nach Speichern/Löschen, on_read beim Lesen."""
    page, lib = ctx.page, ctx.lib
    prev_keyboard = getattr(page, "on_keyboard_event", None)
    detail_keyboard = None
    restored = False
    closed_notified = False

    def restore_keyboard() -> None:
        nonlocal restored
        if restored:
            return
        restored = True
        if getattr(page, "on_keyboard_event", None) is detail_keyboard:
            page.on_keyboard_event = prev_keyboard

    def notify_closed() -> None:
        nonlocal closed_notified
        if closed_notified or on_closed is None:
            return
        closed_notified = True
        on_closed()

    # Metadaten nutzen die Fensterhöhe: Scrollleiste erst, wenn wirklich nötig
    win_h = getattr(getattr(page, "window", None), "height", None) or 860
    body_h = max(360, min(640, int(win_h) - 230))

    fields = build_fields(b)
    collections = lib.repo.collections_for_book(b.id)
    details = build_details(b, collections, fields, body_h)
    cover_col = build_cover(b)

    def save(e=None) -> None:
        title = fields.title.value.strip() or b.title
        authors = parse_authors(fields.authors.value)
        series = fields.series.value.strip()
        tags = [t.strip() for t in fields.tags.value.split(",") if t.strip()]
        lib.save_edits(b.id, title, authors, series, tags)
        restore_keyboard()
        page.pop_dialog()
        notify_closed()
        on_changed()
        ctx.snack(f"„{title}“ in der Datenbank gespeichert")

    def read(e=None) -> None:
        restore_keyboard()
        page.pop_dialog()
        if on_read is not None:
            on_read(b)
        else:
            open_reader(ctx, b)

    def close(e=None) -> None:
        restore_keyboard()
        page.pop_dialog()
        notify_closed()

    async def do_export(e) -> None:
        target = await ctx.export_book(b)
        if not target:
            return
        fresh = lib.get(b.id)
        fields.exported.value = format_exported(fresh.last_exported if fresh else b.last_exported)
        if fields.exported.parent is not None:
            fields.exported.update()

    def confirm_delete(e) -> None:
        def do_delete(e2=None) -> None:
            trash_path = lib.delete(b)
            restore_keyboard()
            page.pop_dialog()  # Rückfrage schließen
            page.pop_dialog()  # Detail-Dialog schließen
            notify_closed()
            on_changed()
            ctx.snack(f"„{b.title}“ gelöscht – wiederherstellbar in {trash_path.parent}")

        confirm = ft.AlertDialog(
            modal=True,
            title=ft.Text("Buch löschen?"),
            content=ft.Text(
                f"„{b.title}“ wird aus der Bibliothek entfernt. Die EPUB-Datei wandert "
                f"in den Papierkorb ({lib.archive_dir / '.trash'}) und kann von dort "
                "wiederhergestellt werden."
            ),
            actions=[
                ft.TextButton("Abbrechen", on_click=lambda e: page.pop_dialog()),
                ft.FilledButton(
                    "Löschen",
                    icon=ft.Icons.DELETE,
                    on_click=do_delete,
                    style=ft.ButtonStyle(bgcolor=ft.Colors.ERROR, color=ft.Colors.ON_ERROR),
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        page.show_dialog(confirm)

    button_row = build_button_row(
        DetailActions(
            delete=confirm_delete,
            close=close,
            export=do_export,
            read=read,
            save=save,
        )
    )
    dlg = build_dialog(
        b,
        cover_col,
        details,
        button_row,
        on_dismiss=lambda: (restore_keyboard(), notify_closed()),
        on_escape=close,
    )

    def on_keyboard(e) -> None:
        if handle_dialog_escape(page, e):
            return
        if active_dialog(page) is dlg and matches(e, "Strg+S"):
            save(None)

    detail_keyboard = on_keyboard
    page.show_dialog(dlg)
    page.on_keyboard_event = detail_keyboard
